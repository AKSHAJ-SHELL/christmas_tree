"""Submission export with overlap epsilon safety margin."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from tree_opti.io import Layout, layouts_to_dataframe, load_submission
from tree_opti.metric import validate_submission


EPSILON = 1e-6


def apply_epsilon_buffer(layouts: dict[int, Layout], epsilon: float = EPSILON) -> dict[int, Layout]:
    """Nudge each tree slightly toward group centroid to avoid float overlap on submit."""
    from tree_opti.io import Pose

    buffered: dict[int, Layout] = {}
    for n, layout in layouts.items():
        if not layout:
            buffered[n] = layout
            continue
        cx = sum(p.x for p in layout) / len(layout)
        cy = sum(p.y for p in layout) / len(layout)
        new_layout: Layout = []
        for p in layout:
            dx, dy = cx - p.x, cy - p.y
            dist = (dx * dx + dy * dy) ** 0.5
            if dist < 1e-12:
                new_layout.append(p)
                continue
            scale = epsilon / dist
            new_layout.append(Pose(p.x + dx * scale, p.y + dy * scale, p.deg))
        buffered[n] = new_layout
    return buffered


def prepare_submission(
    layouts: dict[int, Layout],
    path: str | Path,
    epsilon: float = EPSILON,
    validate: bool = True,
) -> pd.DataFrame:
    buffered = apply_epsilon_buffer(layouts, epsilon)
    df = layouts_to_dataframe(buffered)
    if validate:
        try:
            validate_submission(df)
        except Exception:
            df = layouts_to_dataframe(layouts)
            validate_submission(df)
    df.to_csv(path, index=False)
    return df


def prepare_from_file(input_path: str | Path, output_path: str | Path, epsilon: float = EPSILON) -> pd.DataFrame:
    layouts = load_submission(input_path)
    return prepare_submission(layouts, output_path, epsilon=epsilon)
