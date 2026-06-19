"""ALNS wrapper — solver2 + chaos_optimizer (do_sa subset)."""

from __future__ import annotations

import tempfile
from pathlib import Path

from tree_opti.io import Layout, merge_best, load_submission, save_submission
from tree_opti.wrappers._common import VENDOR_DIR, is_vendor_available, read_single_group, run_cmd, write_single_group_csv


def _scale_iters(tlim: float, base: int) -> int:
    return max(100, int(base * tlim / 60.0))


def run_alns(layout: Layout, n: int, tlim: float = 60.0) -> Layout:
    """chaos_opt then solver2, merge via merge_submission logic."""
    if not is_vendor_available():
        return layout

    chaos_bin = VENDOR_DIR / "chaos_opt"
    solver_bin = VENDOR_DIR / "solver2"
    merge_py = VENDOR_DIR / "merge_submission.py"

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        base = td_path / "submission.csv"
        write_single_group_csv(n, layout, base)

        if chaos_bin.exists():
            tmp = td_path / "t_chaos.csv"
            run_cmd(
                [
                    str(chaos_bin),
                    "-i", str(base),
                    "-o", str(tmp),
                    "-n", str(_scale_iters(tlim, 1000)),
                    "-r", "1",
                    "-t", "0.5",
                ],
                cwd=td_path,
            )
            merged = td_path / "merged_chaos.csv"
            run_cmd(["python3", str(merge_py), str(base), str(tmp), str(merged)], cwd=td_path)
            base = merged

        if solver_bin.exists():
            tmp = td_path / "t_solver.csv"
            run_cmd(
                [
                    str(solver_bin),
                    "-i", str(base),
                    "-o", str(tmp),
                    "-n", str(_scale_iters(tlim, 5000)),
                    "-t0", "-3.0",
                    "-r", "4",
                    "-s", str(n * 997 + 42),
                ],
                cwd=td_path,
            )
            merged = td_path / "merged_solver.csv"
            run_cmd(["python3", str(merge_py), str(base), str(tmp), str(merged)], cwd=td_path)
            base = merged

        return read_single_group(n, base)


def run_alns_full_submission(
    layouts: dict[int, Layout],
    tlim: float = 60.0,
    loops: int = 2,
) -> dict[int, Layout]:
    """Run do_sa-style loop on a full multi-group submission."""
    if not is_vendor_available():
        return layouts

    chaos_bin = VENDOR_DIR / "chaos_opt"
    solver_bin = VENDOR_DIR / "solver2"
    merge_py = VENDOR_DIR / "merge_submission.py"

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        base_path = td_path / "submission.csv"
        save_submission(layouts, base_path)
        current = load_submission(base_path)

        for _ in range(loops):
            if chaos_bin.exists():
                tmp = td_path / "t.csv"
                run_cmd([str(chaos_bin), "-i", str(base_path), "-o", str(tmp), "-n", str(_scale_iters(tlim, 1000)), "-r", "1", "-t", "0.5"], cwd=td_path)
                run_cmd(["python3", str(merge_py), str(base_path), str(tmp), str(base_path)], cwd=td_path)
            if solver_bin.exists():
                tmp = td_path / "t.csv"
                run_cmd([str(solver_bin), "-i", str(base_path), "-o", str(tmp), "-n", str(_scale_iters(tlim, 20000)), "-t0", "-3.0", "-r", "16"], cwd=td_path)
                run_cmd(["python3", str(merge_py), str(base_path), str(tmp), str(base_path)], cwd=td_path)

        improved = load_submission(base_path)
        return merge_best([current, improved])
