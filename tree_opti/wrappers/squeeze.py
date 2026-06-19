"""Beam-squeeze polish wrapper — squeeze_v3s + 1mile."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from tree_opti.io import Layout
from tree_opti.wrappers._common import VENDOR_DIR, is_vendor_available, read_single_group, run_cmd, write_single_group_csv


def run_squeeze(layout: Layout, n: int, tlim: float = 30.0) -> Layout:
    if not is_vendor_available():
        return layout

    squeeze_bin = VENDOR_DIR / "squeeze_v3s"
    mile_iter = max(1, int(tlim // 10))

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        base = td_path / "submission.csv"
        write_single_group_csv(n, layout, base)

        current = base
        if squeeze_bin.exists():
            squeezed = td_path / "squeezed.csv"
            run_cmd([str(squeeze_bin), "-i", str(current), "-o", str(squeezed), "-s", str(n), "-e", str(n), "-w", "1"], cwd=td_path)
            current = squeezed

        final = td_path / "final.csv"
        run_cmd(
            ["python3", str(VENDOR_DIR / "1mile.py"), "-i", str(current), "-o", str(final), "-n", str(mile_iter)],
            cwd=td_path,
        )
        if not final.exists():
            shutil.copy(current, final)
        return read_single_group(n, final)
