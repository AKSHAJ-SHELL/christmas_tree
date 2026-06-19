"""2/4-tree interlocking motif search — density lever for large n."""

from __future__ import annotations

import math

from tree_opti.geometry import TREE_VERTICES, bounding_square_side, tree_polygon
from tree_opti.io import Layout, Pose


def _tree_area() -> float:
    pts = TREE_VERTICES
    area = 0.0
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        area += pts[i, 0] * pts[j, 1] - pts[j, 0] * pts[i, 1]
    return abs(area) / 2.0


TREE_AREA = _tree_area()


def two_tree_motif(delta_deg: float = 180.0, offset: float = 0.35) -> Layout:
    return [
        Pose(0.0, 0.0, 0.0),
        Pose(offset, 0.0, delta_deg),
    ]


def four_tree_motif(cell: float = 0.7) -> Layout:
    return [
        Pose(0.0, 0.0, 0.0),
        Pose(cell, 0.0, 180.0),
        Pose(0.0, cell, 180.0),
        Pose(cell, cell, 0.0),
    ]


def motif_density(layout: Layout) -> float:
    poses = [(p.x, p.y, p.deg) for p in layout]
    side = bounding_square_side(poses)
    if side <= 0:
        return 0.0
    return (len(layout) * TREE_AREA) / (side * side)


def best_small_motif() -> tuple[Layout, float]:
    best_layout = two_tree_motif()
    best_density = motif_density(best_layout)
    for delta in (150.0, 165.0, 180.0, 195.0, 210.0):
        for offset in (0.25, 0.30, 0.35, 0.40, 0.45):
            layout = two_tree_motif(delta, offset)
            d = motif_density(layout)
            if d > best_density:
                best_density, best_layout = d, layout
    for cell in (0.5, 0.6, 0.7, 0.8):
        layout = four_tree_motif(cell)
        d = motif_density(layout)
        if d > best_density:
            best_density, best_layout = d, layout
    return best_layout, best_density


def tile_motif_to_n(motif: Layout, n: int, cell_side: float = 1.0) -> Layout | None:
    if n <= 0 or not motif:
        return None
    copies_needed = (n + len(motif) - 1) // len(motif)
    grid = int(math.ceil(math.sqrt(copies_needed)))
    out: Layout = []
    idx = 0
    for row in range(grid):
        for col in range(grid):
            for p in motif:
                if idx >= n:
                    return out
                out.append(Pose(p.x + col * cell_side, p.y + row * cell_side, p.deg))
                idx += 1
    return out[:n]


def cluster_for_n(n: int) -> Layout | None:
    motif, _ = best_small_motif()
    cell = bounding_square_side([(p.x, p.y, p.deg) for p in motif])
    return tile_motif_to_n(motif, n, cell_side=max(cell, 0.5))
