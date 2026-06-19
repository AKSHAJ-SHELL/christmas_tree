#!/usr/bin/env python3
"""Run Lane A: per-n loop or full-submission polish."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tree_opti.metric import score_submission
from tree_opti.runner import run_full_submission_polish, run_lane_a_parallel
from tree_opti.submit import prepare_submission
from tree_opti.io import load_submission


def main():
    p = argparse.ArgumentParser(description="Lane A medalist loop")
    p.add_argument("--baseline", default="data/baseline.csv")
    p.add_argument("--output", default="data/submission.csv")
    p.add_argument("--checkpoints", default="data/checkpoints")
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=200)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--tlim", type=float, default=30.0)
    p.add_argument("--mode", choices=["per-n", "full-polish"], default="full-polish")
    p.add_argument("--submit", action="store_true", help="Apply epsilon buffer on output")
    args = p.parse_args()

    baseline = Path(args.baseline)
    output = Path(args.output)
    checkpoints = Path(args.checkpoints)

    if not baseline.exists():
        print("Baseline missing — run scripts/fetch_baseline.py first")
        sys.exit(1)

    if args.mode == "per-n":
        ns = list(range(args.start, args.end + 1))
        run_lane_a_parallel(ns, baseline, checkpoints, output, workers=args.workers, tlim_each=args.tlim)
    else:
        run_full_submission_polish(baseline, output, tlim=args.tlim)

    layouts = load_submission(output)
    if args.submit:
        prepare_submission(layouts, output)

    df_score = __import__("pandas").read_csv(output)
    try:
        sc = score_submission(df_score)
        print(f"Score: {sc}")
    except Exception as e:
        print(f"Score failed: {e}")


if __name__ == "__main__":
    main()
