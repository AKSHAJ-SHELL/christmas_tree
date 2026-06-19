"""n=1 exact min enclosing square: sweep θ + golden-section refine."""

from __future__ import annotations

import math

from tree_opti.geometry import tree_aabb
from tree_opti.io import Layout, Pose


def _side_at_angle(deg: float) -> float:
    x0, y0, x1, y1 = tree_aabb(0.0, 0.0, deg)
    return max(x1 - x0, y1 - y0)


def _golden_section(f, lo: float, hi: float, iters: int = 60) -> float:
    gr = (math.sqrt(5) - 1) / 2
    c = hi - gr * (hi - lo)
    d = lo + gr * (hi - lo)
    fc, fd = f(c), f(d)
    for _ in range(iters):
        if fc < fd:
            hi, d, fd = d, c, fc
            c = hi - gr * (hi - lo)
            fc = f(c)
        else:
            lo, c, fc = c, d, fd
            d = lo + gr * (hi - lo)
            fd = f(d)
    return (lo + hi) / 2


def solve_n1(coarse_steps: int = 360) -> Layout:
    best_deg = 0.0
    best_side = math.inf
    for i in range(coarse_steps):
        deg = 360.0 * i / coarse_steps
        side = _side_at_angle(deg)
        if side < best_side:
            best_side = side
            best_deg = deg

    window = 360.0 / coarse_steps
    lo = best_deg - window
    hi = best_deg + window

    def f(d: float) -> float:
        return _side_at_angle(d % 360)

    opt_deg = _golden_section(f, lo, hi)
    return [Pose(0.0, 0.0, opt_deg % 360)]


def score_n1() -> float:
    from tree_opti.metric import score_group
    from tree_opti.io import layout_to_poses

    return score_group(layout_to_poses(solve_n1()))
