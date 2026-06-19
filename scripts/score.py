#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tree_opti.metric import score_submission, validate_submission
import pandas as pd


def main():
    p = argparse.ArgumentParser(description="Score a Santa 2025 submission CSV")
    p.add_argument("file", nargs="?", default="data/submission.csv")
    p.add_argument("-d", "--debug", action="store_true")
    p.add_argument("--validate-only", action="store_true")
    args = p.parse_args()

    df = pd.read_csv(args.file)
    if args.validate_only:
        validate_submission(df)
        print("VALID — no overlaps, format OK")
        return
    sc = score_submission(df, debug=args.debug)
    print(sc)


if __name__ == "__main__":
    main()
