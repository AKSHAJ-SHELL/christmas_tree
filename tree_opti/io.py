"""CSV I/O, Layout type, per-n extract/merge for binary wrappers."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd

from tree_opti.metric import score_group, validate_group


@dataclass
class Pose:
    x: float
    y: float
    deg: float

    def as_tuple(self) -> tuple[float, float, float]:
        return (self.x, self.y, self.deg)


Layout = list[Pose]


def parse_s_value(val: str | float) -> float:
    s = str(val)
    if s.startswith("s"):
        s = s[1:]
    return float(s)


def format_s_value(val: float) -> str:
    return f"s{val}"


def layout_to_poses(layout: Layout) -> list[tuple[float, float, float]]:
    return [p.as_tuple() for p in layout]


def poses_to_layout(poses: Iterable[tuple[float, float, float]]) -> Layout:
    return [Pose(x, y, deg) for x, y, deg in poses]


def load_submission(path: str | Path) -> dict[int, Layout]:
    return load_submission_df(pd.read_csv(path))


def load_submission_df(df: pd.DataFrame) -> dict[int, Layout]:
    out: dict[int, Layout] = {}
    for n_str, group in df.groupby(df["id"].str.split("_").str[0]):
        n = int(n_str)
        rows = group.sort_values("id")
        out[n] = [
            Pose(parse_s_value(r["x"]), parse_s_value(r["y"]), parse_s_value(r["deg"]))
            for _, r in rows.iterrows()
        ]
    return out


def layout_to_rows(n: int, layout: Layout) -> list[dict[str, str]]:
    return [
        {
            "id": f"{n:03d}_{i}",
            "x": format_s_value(p.x),
            "y": format_s_value(p.y),
            "deg": format_s_value(p.deg),
        }
        for i, p in enumerate(layout)
    ]


def layouts_to_dataframe(layouts: dict[int, Layout]) -> pd.DataFrame:
    rows: list[dict[str, str]] = []
    for n in sorted(layouts):
        rows.extend(layout_to_rows(n, layouts[n]))
    return pd.DataFrame(rows, columns=["id", "x", "y", "deg"])


def save_submission(layouts: dict[int, Layout], path: str | Path) -> None:
    layouts_to_dataframe(layouts).to_csv(path, index=False)


def extract_group(full: dict[int, Layout], n: int) -> dict[int, Layout]:
    if n not in full:
        raise KeyError(f"n={n} not in submission")
    return {n: full[n]}


def merge_group(full: dict[int, Layout], n: int, layout: Layout) -> dict[int, Layout]:
    merged = dict(full)
    merged[n] = layout
    return merged


def merge_best(layouts_list: Iterable[dict[int, Layout]]) -> dict[int, Layout]:
    out: dict[int, Layout] = {}
    scores: dict[int, float] = {}
    for layouts in layouts_list:
        for n, layout in layouts.items():
            poses = layout_to_poses(layout)
            try:
                validate_group(poses)
                sc = score_group(poses)
            except Exception:
                continue
            if n not in out or sc < scores[n]:
                out[n] = layout
                scores[n] = sc
    return out


def save_checkpoint(n: int, layout: Layout, checkpoint_dir: str | Path) -> Path:
    checkpoint_dir = Path(checkpoint_dir)
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    path = checkpoint_dir / f"{n:03d}.json"
    data = {"n": n, "trees": [{"x": p.x, "y": p.y, "deg": p.deg} for p in layout]}
    path.write_text(json.dumps(data, indent=2))
    return path


def load_checkpoint(path: str | Path) -> Layout:
    data = json.loads(Path(path).read_text())
    return [Pose(t["x"], t["y"], t["deg"]) for t in data["trees"]]


def load_checkpoints_dir(checkpoint_dir: str | Path) -> dict[int, Layout]:
    checkpoint_dir = Path(checkpoint_dir)
    out: dict[int, Layout] = {}
    if not checkpoint_dir.exists():
        return out
    for p in sorted(checkpoint_dir.glob("*.json")):
        out[int(p.stem)] = load_checkpoint(p)
    return out
