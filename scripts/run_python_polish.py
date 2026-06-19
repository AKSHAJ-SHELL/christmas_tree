#!/usr/bin/env python3
"""Python-only polish chain when Go/C++ binaries unavailable."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tree_opti.metric import score_submission
import pandas as pd

VENDOR = Path(__file__).resolve().parents[1] / "vendor" / "kaggle-santa2025"


def run(cmd: list[str], cwd: Path) -> None:
    subprocess.run(cmd, cwd=cwd, check=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-i", "--input", default="data/baseline.csv")
    p.add_argument("-o", "--output", default="data/submission.csv")
    p.add_argument("--mile-iter", type=int, default=3)
    args = p.parse_args()

    if not VENDOR.exists():
        print("Vendor repo missing")
        sys.exit(1)

    work = Path(args.input).resolve().parent
    inp = Path(args.input).resolve()
    out = Path(args.output).resolve()
    current = work / "_polish_current.csv"
    shutil.copy(inp, current)

    run(["python3", str(VENDOR / "1mile.py"), "-i", str(current), "-o", str(out), "-n", str(args.mile_iter)], cwd=work)
    current = out
    tmp_out = work / "_polish_reduce.csv"
    run(["python3", str(VENDOR / "last_reduce.py"), "-i", str(current), "-o", str(tmp_out), "-w", "4"], cwd=work)
    shutil.copy(tmp_out, out)

    sc = score_submission(pd.read_csv(out))
    print(f"Polished score: {sc}")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
