"""Lane A per-n orchestrator — physics ↔ ALNS loop, then squeeze."""

from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from tree_opti.collision.sparrow_engine import seed_layout as sparrow_seed
from tree_opti.construction import baseline_seed, cluster_freeze, pick_best_seed, warm_start_n_minus_one
from tree_opti.geometry import bounding_square_side
from tree_opti.io import (
    Layout,
    layout_to_poses,
    load_checkpoints_dir,
    load_submission,
    merge_best,
    save_checkpoint,
    save_submission,
)
from tree_opti.metric import score_group, validate_group
from tree_opti.motif_search import cluster_for_n
from tree_opti.solver_n1 import solve_n1
from tree_opti.submit import prepare_submission
from tree_opti.wrappers.alns import run_alns, run_alns_full_submission
from tree_opti.wrappers.physics import run_physics
from tree_opti.wrappers.squeeze import run_squeeze


def initial_side_guess(n: int) -> float:
    return max(1.0, (n ** 0.5) * 0.85)


def collect_seeds(
    n: int,
    baseline: dict[int, Layout],
    checkpoints: dict[int, Layout],
    sparrow_tlim: float = 5.0,
) -> list[Layout]:
    if n == 1:
        return [solve_n1()]

    candidates: list[Layout | None] = [
        baseline_seed(n, baseline),
        warm_start_n_minus_one(n, checkpoints),
        cluster_for_n(n),
    ]

    if n > 30 and 80 in baseline:
        candidates.append(cluster_freeze(n, 80, baseline[80]))

    try:
        sp = sparrow_seed(n, initial_side_guess(n) * 1.5, tlim=sparrow_tlim)
        candidates.append(sp)
    except (FileNotFoundError, OSError):
        pass

    seeds: list[Layout] = []
    best = pick_best_seed(candidates, n)
    if best:
        seeds.append(best)
    for c in candidates:
        if c is not None and len(c) == n:
            try:
                validate_group(layout_to_poses(c))
                if c not in seeds:
                    seeds.append(c)
            except Exception:
                continue
    return seeds


def optimize_n(
    n: int,
    seeds: list[Layout],
    tlim_each: float = 30.0,
    use_vendor: bool = True,
) -> Layout:
    if not seeds:
        raise ValueError(f"No valid seeds for n={n}")

    best = min(seeds, key=lambda L: score_group(layout_to_poses(L)))
    if not use_vendor:
        return best

    improved = True
    passes = 0
    max_passes = max(1, int(tlim_each // 15))
    while improved and passes < max_passes:
        passes += 1
        c = run_physics(best, n, tlim=tlim_each)
        c = run_alns(c, n, tlim=tlim_each)
        try:
            validate_group(layout_to_poses(c))
            new_score = score_group(layout_to_poses(c))
            old_score = score_group(layout_to_poses(best))
            improved = new_score < old_score - 1e-9
            if improved:
                best = c
        except Exception:
            improved = False

    try:
        best = run_squeeze(best, n, tlim=tlim_each)
    except Exception:
        pass
    return best


def run_lane_a_for_n(
    n: int,
    baseline: dict[int, Layout],
    checkpoint_dir: Path,
    tlim_each: float = 30.0,
) -> Layout:
    checkpoints = load_checkpoints_dir(checkpoint_dir)
    seeds = collect_seeds(n, baseline, checkpoints)
    result = optimize_n(n, seeds, tlim_each=tlim_each)
    prev = checkpoints.get(n)
    if prev is None or score_group(layout_to_poses(result)) < score_group(layout_to_poses(prev)):
        save_checkpoint(n, result, checkpoint_dir)
    return result


def run_lane_a_parallel(
    ns: list[int],
    baseline_path: Path,
    checkpoint_dir: Path,
    output_path: Path,
    workers: int | None = None,
    tlim_each: float = 30.0,
) -> dict[int, Layout]:
    baseline = load_submission(baseline_path) if baseline_path.exists() else {}
    workers = workers or max(1, (os.cpu_count() or 4) // 2)

    if workers == 1:
        for n in ns:
            run_lane_a_for_n(n, baseline, checkpoint_dir, tlim_each)
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(run_lane_a_for_n, n, baseline, checkpoint_dir, tlim_each): n for n in ns
            }
            for fut in as_completed(futures):
                fut.result()

    checkpoints = load_checkpoints_dir(checkpoint_dir)
    merged = merge_best([baseline, checkpoints])
    save_submission(merged, output_path)
    return merged


def run_full_submission_polish(
    submission_path: Path,
    output_path: Path,
    tlim: float = 120.0,
) -> dict[int, Layout]:
    """Whole-file do_sa-style polish when per-n vendor path is too heavy."""
    layouts = load_submission(submission_path)
    improved = run_alns_full_submission(layouts, tlim=tlim, loops=2)
    save_submission(improved, output_path)
    return improved
