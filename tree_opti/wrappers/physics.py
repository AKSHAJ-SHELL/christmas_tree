"""Physics compaction wrapper — do_all stage chain for a single group."""

from __future__ import annotations

import shutil
from pathlib import Path

from tree_opti.io import Layout
from tree_opti.wrappers._common import VENDOR_DIR, is_vendor_available, read_single_group, run_cmd, write_single_group_csv


def _mile_iterations(tlim: float) -> int:
    return max(1, int(tlim // 6))


def run_physics(layout: Layout, n: int, tlim: float = 30.0) -> Layout:
    """
    Physics chain (do_all subset):
    sp_wave2 → tree_merge → polish_expand → squeeze_v3s → 1mile → last_reduce
    Operates on a single-group CSV extracted for n.
    """
    if not is_vendor_available():
        return layout

    import tempfile

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        (td_path / "tmp").mkdir(exist_ok=True)

        submission = td_path / "submission.csv"
        write_single_group_csv(n, layout, submission)

        wave_time = max(1, int(tlim / 3))
        physics_out = td_path / "submission_physics.csv"

        run_cmd(
            [
                "python3",
                str(VENDOR_DIR / "sp_wave2.py"),
                "-s", str(n),
                "-e", str(n),
                "-t", str(wave_time),
                "-w", "1",
                "-u", str(submission),
                "-o", str(physics_out),
            ],
            cwd=td_path,
        )

        tmp_files = list((td_path / "tmp").glob("tree*.csv"))
        if not tmp_files:
            tmp_vendor = VENDOR_DIR / "tmp"
            if tmp_vendor.exists():
                for f in tmp_vendor.glob("tree*.csv"):
                    shutil.copy(f, td_path / "tmp" / f.name)
            tmp_files = list((td_path / "tmp").glob("tree*.csv"))

        tree_csv = td_path / "tree.csv"
        if tmp_files:
            run_cmd(["python3", str(VENDOR_DIR / "tree_merge.py")], cwd=td_path)
            if (td_path / "tree.csv").exists():
                tree_csv = td_path / "tree.csv"
            else:
                shutil.copy(sorted(tmp_files)[0], tree_csv)
        else:
            shutil.copy(submission, tree_csv)

        polished = td_path / "tree_polished.csv"
        run_cmd(
            [
                "python3",
                str(VENDOR_DIR / "polish_expand.py"),
                "-i", str(tree_csv),
                "-o", str(polished),
                "-t", str(n),
                "-w", "1",
            ],
            cwd=td_path,
        )

        mile_in = td_path / "submission_1mile.csv"
        squeeze_bin = VENDOR_DIR / "squeeze_v3s"
        if squeeze_bin.exists():
            run_cmd([str(squeeze_bin), "-i", str(polished), "-o", str(mile_in), "-s", str(n), "-e", str(n), "-w", "1"], cwd=td_path)
        else:
            shutil.copy(polished, mile_in)

        mile_out = td_path / "submission_1mile_out.csv"
        run_cmd(
            [
                "python3",
                str(VENDOR_DIR / "1mile.py"),
                "-i", str(mile_in),
                "-o", str(mile_out),
                "-n", str(_mile_iterations(tlim)),
            ],
            cwd=td_path,
        )

        final = td_path / "final.csv"
        run_cmd(
            [
                "python3",
                str(VENDOR_DIR / "last_reduce.py"),
                "-i", str(mile_out),
                "-o", str(final),
                "-w", "1",
            ],
            cwd=td_path,
        )

        return read_single_group(n, final)
