"""Official Kaggle Santa 2025 metric replica — Decimal/Shapely validation gate."""

from __future__ import annotations

from decimal import Decimal, getcontext

import pandas as pd
from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

from tree_opti.geometry import OFFICIAL_VERTICES_UNSCALED

getcontext().prec = 25
SCALE_FACTOR = Decimal("1e18")


class ParticipantVisibleError(Exception):
    pass


class OverlapError(ParticipantVisibleError):
    pass


class ChristmasTree:
    def __init__(self, center_x: str | Decimal = "0", center_y: str | Decimal = "0", angle: str | Decimal = "0"):
        self.center_x = Decimal(str(center_x))
        self.center_y = Decimal(str(center_y))
        self.angle = Decimal(str(angle))
        self.polygon = self._build_polygon()

    @staticmethod
    def base_coords_scaled() -> list[tuple[float, float]]:
        return [(float(x * SCALE_FACTOR), float(y * SCALE_FACTOR)) for x, y in OFFICIAL_VERTICES_UNSCALED]

    def _build_polygon(self) -> Polygon:
        initial = Polygon(self.base_coords_scaled())
        rotated = affinity.rotate(initial, float(self.angle), origin=(0, 0))
        return affinity.translate(
            rotated,
            xoff=float(self.center_x * SCALE_FACTOR),
            yoff=float(self.center_y * SCALE_FACTOR),
        )


def _strip_s_prefix(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in ("x", "y", "deg"):
        if not out[col].astype(str).str.startswith("s").all():
            raise ParticipantVisibleError(f"Value(s) in column {col} found without `s` prefix.")
        out[col] = out[col].astype(str).str[1:]
    return out


def poses_to_trees(poses: list[tuple[float, float, float]]) -> list[ChristmasTree]:
    return [ChristmasTree(str(x), str(y), str(deg)) for x, y, deg in poses]


def validate_group(poses: list[tuple[float, float, float]], group_id: str = "") -> None:
    if not poses:
        return
    trees = poses_to_trees(poses)
    polys = [t.polygon for t in trees]
    rtree = STRtree(polys)
    for i, poly in enumerate(polys):
        for j in rtree.query(poly):
            if int(j) == i:
                continue
            other = polys[int(j)]
            if poly.intersects(other) and not poly.touches(other):
                gid = group_id or f"n={len(poses)}"
                raise OverlapError(f"Overlapping trees in group {gid}")


def score_group(poses: list[tuple[float, float, float]]) -> float:
    n = len(poses)
    if n == 0:
        return 0.0
    validate_group(poses)
    polys = [ChristmasTree(str(x), str(y), str(d)).polygon for x, y, d in poses]
    bounds = unary_union(polys).bounds
    side_scaled = max(bounds[2] - bounds[0], bounds[3] - bounds[1])
    group_score = (Decimal(str(side_scaled)) ** 2) / (SCALE_FACTOR**2) / Decimal(n)
    return float(group_score)


def score_submission(df: pd.DataFrame, row_id_column_name: str = "id", debug: bool = False) -> float:
    submission = _strip_s_prefix(df.astype(str))
    limit = 100
    if (submission["x"].astype(float) < -limit).any() or (submission["x"].astype(float) > limit).any():
        raise ParticipantVisibleError("x values outside bounds -100 to 100.")
    if (submission["y"].astype(float) < -limit).any() or (submission["y"].astype(float) > limit).any():
        raise ParticipantVisibleError("y values outside bounds -100 to 100.")

    submission = submission.copy()
    submission["tree_count_group"] = submission[row_id_column_name].str.split("_").str[0]
    total = Decimal("0")
    for group, df_group in submission.groupby("tree_count_group"):
        trees = [ChristmasTree(r["x"], r["y"], r["deg"]) for _, r in df_group.iterrows()]
        polys = [t.polygon for t in trees]
        rtree = STRtree(polys)
        for i, poly in enumerate(polys):
            for j in rtree.query(poly):
                if int(j) == i:
                    continue
                if poly.intersects(polys[int(j)]) and not poly.touches(polys[int(j)]):
                    raise OverlapError(f"Overlapping trees in group {group}")
        bounds = unary_union(polys).bounds
        side = max(bounds[2] - bounds[0], bounds[3] - bounds[1])
        gs = (Decimal(str(side)) ** 2) / (SCALE_FACTOR**2) / Decimal(len(df_group))
        total += gs
        if debug:
            print(group, float(gs))
    return float(total)


def validate_submission(df: pd.DataFrame) -> None:
    score_submission(df)
