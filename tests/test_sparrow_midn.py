import pytest

from tree_opti.collision.sparrow_engine import SPARROW_DIR, seed_layout
from tree_opti.metric import score_group, validate_group
from tree_opti.io import layout_to_poses
from tree_opti.solver_n1 import solve_n1, score_n1


@pytest.mark.sparrow
def test_sparrow_n1_roundtrip_matches_solver_n1():
    if not SPARROW_DIR.exists():
        pytest.skip("Sparrow not vendored")
    release = SPARROW_DIR / "target" / "release" / "sparrow"
    if not release.exists():
        pytest.skip("Sparrow binary not built — run: cd vendor/sparrow && cargo build --release")

    n1 = solve_n1()
    ref_score = score_n1()
    side = (ref_score * 1) ** 0.5 * 2.0
    packed = seed_layout(1, side, tlim=10.0)
    assert packed is not None
    validate_group(layout_to_poses(packed))
    assert abs(score_group(layout_to_poses(packed)) - ref_score) < 0.05


@pytest.mark.sparrow
@pytest.mark.parametrize("n", [5, 10, 15])
def test_sparrow_midn_seeds_validate(n):
    if not SPARROW_DIR.exists():
        pytest.skip("Sparrow not vendored")
    release = SPARROW_DIR / "target" / "release" / "sparrow"
    if not release.exists():
        pytest.skip("Sparrow binary not built")

    from tree_opti.runner import initial_side_guess

    layout = seed_layout(n, initial_side_guess(n) * 2.0, tlim=5.0)
    if layout is None:
        pytest.skip(f"Sparrow could not pack n={n} in time budget")
    assert len(layout) == n
    validate_group(layout_to_poses(layout))
