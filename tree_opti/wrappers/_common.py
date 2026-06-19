"""Shared utilities for invoking vendored binaries on single-group layouts."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from tree_opti.io import Layout, load_submission, save_submission

VENDOR_DIR = Path(__file__).resolve().parents[2] / "vendor" / "kaggle-santa2025"


def vendor_path(*parts: str) -> Path:
    return VENDOR_DIR.joinpath(*parts)


def is_vendor_available() -> bool:
    return VENDOR_DIR.exists()


def write_single_group_csv(n: int, layout: Layout, path: Path) -> None:
    save_submission({n: layout}, path)


def read_single_group(n: int, path: Path) -> Layout:
    layouts = load_submission(path)
    if n not in layouts:
        raise KeyError(f"n={n} missing from {path}")
    return layouts[n]


def run_cmd(cmd: list[str], cwd: Path | None = None, env: dict | None = None) -> None:
    merged = os.environ.copy()
    if env:
        merged.update(env)
    subprocess.run(cmd, cwd=cwd or VENDOR_DIR, check=True, capture_output=True, text=True, env=merged)


def run_on_group(
    n: int,
    layout: Layout,
    pipeline: callable,
) -> Layout:
    """Run a pipeline function that maps input CSV path -> output CSV path for group n."""
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        inp = td_path / "in.csv"
        out = td_path / "out.csv"
        write_single_group_csv(n, layout, inp)
        pipeline(inp, out, n)
        return read_single_group(n, out)
