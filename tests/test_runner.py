"""Runner orchestrator tests — no vendor binaries required."""

from tree_opti.io import Pose, layout_to_poses
from tree_opti.metric import score_group
from tree_opti.runner import collect_seeds, merge_best, optimize_n
from tree_opti.solver_n1 import solve_n1


def test_collect_seeds_n1():
    seeds = collect_seeds(1, {}, {})
    assert len(seeds) == 1
    assert len(seeds[0]) == 1


def test_optimize_n_no_vendor_passthrough():
    layout = solve_n1()
    out = optimize_n(1, [layout], use_vendor=False)
    assert score_group(layout_to_poses(out)) == score_group(layout_to_poses(layout))


def test_merge_best_from_runner():
    a = {1: solve_n1()}
    b = {1: [Pose(0, 0, 45.0)]}
    merged = merge_best([a, b])
    assert 1 in merged
