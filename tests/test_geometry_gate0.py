"""Gate 0: geometry vertices match official metric source."""

from decimal import Decimal

from tree_opti.geometry import OFFICIAL_VERTICES_UNSCALED


def _metric_reference_vertices() -> list[tuple[Decimal, Decimal]]:
    """Reconstructed from santa_2025_metric.py ChristmasTree polygon definition."""
    trunk_w = Decimal("0.15")
    trunk_h = Decimal("0.2")
    base_w = Decimal("0.7")
    mid_w = Decimal("0.4")
    top_w = Decimal("0.25")
    tip_y = Decimal("0.8")
    tier_1_y = Decimal("0.5")
    tier_2_y = Decimal("0.25")
    base_y = Decimal("0.0")
    trunk_bottom_y = -trunk_h
    return [
        (Decimal("0.0"), tip_y),
        (top_w / Decimal("2"), tier_1_y),
        (top_w / Decimal("4"), tier_1_y),
        (mid_w / Decimal("2"), tier_2_y),
        (mid_w / Decimal("4"), tier_2_y),
        (base_w / Decimal("2"), base_y),
        (trunk_w / Decimal("2"), base_y),
        (trunk_w / Decimal("2"), trunk_bottom_y),
        (-(trunk_w / Decimal("2")), trunk_bottom_y),
        (-(trunk_w / Decimal("2")), base_y),
        (-(base_w / Decimal("2")), base_y),
        (-(mid_w / Decimal("4")), tier_2_y),
        (-(mid_w / Decimal("2")), tier_2_y),
        (-(top_w / Decimal("4")), tier_1_y),
        (-(top_w / Decimal("2")), tier_1_y),
    ]


def test_gate0_vertices_match_official_metric():
    ref = _metric_reference_vertices()
    assert len(OFFICIAL_VERTICES_UNSCALED) == 15
    assert len(ref) == 15
    for i, (a, b) in enumerate(zip(OFFICIAL_VERTICES_UNSCALED, ref)):
        assert a == b, f"vertex {i} mismatch: {a} vs {b}"
