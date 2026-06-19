"""Seed generation: cluster-freeze, warm-start, baseline hints."""

from __future__ import annotations

from tree_opti.io import Layout, Pose, layout_to_poses, merge_best, validate_group
from tree_opti.metric import score_group


def warm_start_n_minus_one(n: int, checkpoint: dict[int, Layout]) -> Layout | None:
    if n <= 1 or (n - 1) not in checkpoint:
        return None
    prev = checkpoint[n - 1]
    if len(prev) != n - 1:
        return None
    return list(prev) + [Pose(0.0, 0.0, 0.0)]


def baseline_seed(n: int, baseline: dict[int, Layout]) -> Layout | None:
    if n not in baseline:
        return None
    layout = baseline[n]
    if len(layout) != n:
        return None
    try:
        validate_group(layout_to_poses(layout))
    except Exception:
        return None
    return list(layout)


def cluster_freeze(n: int, cluster_n: int, source: Layout) -> Layout | None:
    """Freeze a dense sub-cluster (e.g. n=80 block) and leave remainder for Sparrow."""
    if n <= cluster_n or len(source) < cluster_n:
        return None
    frozen = list(source[:cluster_n])
    remainder = n - cluster_n
    if remainder <= 0:
        return frozen
    seeds = frozen + [Pose(2.0 * (i + 1), 0.0, 180.0 if i % 2 else 0.0) for i in range(remainder)]
    if len(seeds) != n:
        return None
    try:
        validate_group(layout_to_poses(seeds))
    except Exception:
        return frozen + [Pose(3.0 + i * 0.5, 1.0, 90.0) for i in range(remainder)]
    return seeds


def pick_best_seed(candidates: list[Layout | None], n: int) -> Layout | None:
    valid: list[Layout] = []
    for c in candidates:
        if c is None or len(c) != n:
            continue
        try:
            validate_group(layout_to_poses(c))
            valid.append(c)
        except Exception:
            continue
    if not valid:
        return None
    return min(valid, key=lambda L: score_group(layout_to_poses(L)))
