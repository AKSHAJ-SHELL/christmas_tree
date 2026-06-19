"""Canonical Christmas tree geometry — vertex list matches official Kaggle metric."""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Iterable

import numpy as np

TRUNK_W = Decimal("0.15")
TRUNK_H = Decimal("0.2")
BASE_W = Decimal("0.7")
MID_W = Decimal("0.4")
TOP_W = Decimal("0.25")
TIP_Y = Decimal("0.8")
TIER_1_Y = Decimal("0.5")
TIER_2_Y = Decimal("0.25")
BASE_Y = Decimal("0.0")
TRUNK_BOTTOM_Y = -TRUNK_H

OFFICIAL_VERTICES_UNSCALED: list[tuple[Decimal, Decimal]] = [
    (Decimal("0.0"), TIP_Y),
    (TOP_W / Decimal("2"), TIER_1_Y),
    (TOP_W / Decimal("4"), TIER_1_Y),
    (MID_W / Decimal("2"), TIER_2_Y),
    (MID_W / Decimal("4"), TIER_2_Y),
    (BASE_W / Decimal("2"), BASE_Y),
    (TRUNK_W / Decimal("2"), BASE_Y),
    (TRUNK_W / Decimal("2"), TRUNK_BOTTOM_Y),
    (-(TRUNK_W / Decimal("2")), TRUNK_BOTTOM_Y),
    (-(TRUNK_W / Decimal("2")), BASE_Y),
    (-(BASE_W / Decimal("2")), BASE_Y),
    (-(MID_W / Decimal("4")), TIER_2_Y),
    (-(MID_W / Decimal("2")), TIER_2_Y),
    (-(TOP_W / Decimal("4")), TIER_1_Y),
    (-(TOP_W / Decimal("2")), TIER_1_Y),
]

TREE_VERTICES = np.array(
    [[float(x), float(y)] for x, y in OFFICIAL_VERTICES_UNSCALED],
    dtype=np.float64,
)


def tree_polygon(x: float, y: float, deg: float) -> np.ndarray:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    rot = np.array([[c, -s], [s, c]], dtype=np.float64)
    return TREE_VERTICES @ rot.T + np.array([x, y], dtype=np.float64)


def tree_aabb(x: float, y: float, deg: float) -> tuple[float, float, float, float]:
    pts = tree_polygon(x, y, deg)
    return float(pts[:, 0].min()), float(pts[:, 1].min()), float(pts[:, 0].max()), float(pts[:, 1].max())


def bounding_square_side(poses: Iterable[tuple[float, float, float]]) -> float:
    poses = list(poses)
    if not poses:
        return 0.0
    xmin = ymin = math.inf
    xmax = ymax = -math.inf
    for x, y, deg in poses:
        x0, y0, x1, y1 = tree_aabb(x, y, deg)
        xmin, ymin = min(xmin, x0), min(ymin, y0)
        xmax, ymax = max(xmax, x1), max(ymax, y1)
    return max(xmax - xmin, ymax - ymin)


def group_score(poses: Iterable[tuple[float, float, float]]) -> float:
    s = bounding_square_side(poses)
    return s * s
