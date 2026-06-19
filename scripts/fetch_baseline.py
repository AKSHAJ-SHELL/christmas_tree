#!/usr/bin/env python3
"""Fetch public baseline submission CSV for warm-start."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

CANDIDATE_URLS = [
    "https://raw.githubusercontent.com/SmartManoj/Santa-Scoreboard/main/submission.csv",
    "https://raw.githubusercontent.com/aruaru0/kaggle-santa2025/main/submission.csv",
]

VENDOR_BASELINE = Path(__file__).resolve().parents[1] / "vendor" / "kaggle-santa2025" / "submission.csv"


def try_kaggle_dataset(out: Path) -> bool:
    try:
        subprocess.run(
            ["kaggle", "competitions", "download", "-c", "santa-2025", "-f", "sample_submission.csv", "-p", str(out.parent)],
            check=True,
            capture_output=True,
        )
        sample = out.parent / "sample_submission.csv"
        if sample.exists():
            shutil.move(sample, out)
            return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass
    return False


def try_urls(out: Path) -> bool:
    for url in CANDIDATE_URLS:
        try:
            urllib.request.urlretrieve(url, out)
            if out.stat().st_size > 1000:
                return True
        except Exception:
            continue
    return False


def synthesize_minimal_baseline(out: Path) -> None:
    """Generate valid placeholder from solver_n1 + simple grid seeds."""
    from tree_opti.io import layouts_to_dataframe, layout_to_poses
    from tree_opti.solver_n1 import solve_n1
    from tree_opti.motif_search import cluster_for_n
    from tree_opti.io import Pose

    layouts = {1: solve_n1()}
    for n in range(2, 201):
        c = cluster_for_n(n)
        if c and len(c) == n:
            layouts[n] = c
        else:
            layouts[n] = [Pose(i * 0.5, (i % 5) * 0.5, (i * 37) % 360) for i in range(n)]
    layouts_to_dataframe(layouts).to_csv(out, index=False)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-o", "--output", default="data/baseline.csv")
    args = p.parse_args()
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)

    if VENDOR_BASELINE.exists():
        shutil.copy(VENDOR_BASELINE, out)
        print(f"Copied vendor baseline → {out}")
        return

    if try_kaggle_dataset(out):
        print(f"Downloaded from Kaggle → {out}")
        return

    if try_urls(out):
        print(f"Downloaded from URL → {out}")
        return

    print("No public CSV found — synthesizing minimal baseline from seeds")
    synthesize_minimal_baseline(out)
    print(f"Wrote synthetic baseline → {out}")


if __name__ == "__main__":
    main()
