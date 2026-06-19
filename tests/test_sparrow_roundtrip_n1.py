"""Sparrow SVG frame mapping unit tests (no binary required)."""

from tree_opti.collision.sparrow_engine import build_instance, parse_svg


def test_build_instance_schema_keys():
    inst = build_instance(3, 2.5)
    assert inst["name"] == "trees_3"
    assert inst["strip_height"] == 2.5
    item = inst["items"][0]
    assert item["id"] == 0
    assert item["demand"] == 3
    assert item["shape"]["type"] == "simple_polygon"
    assert len(item["shape"]["data"]) == 15


def test_svg_frame_flip():
    svg = '<g transform="translate(1.5, -2.0) rotate(90)">'
    poses = parse_svg(svg)
    assert len(poses) == 1
    assert abs(poses[0].x - 1.5) < 1e-9
    assert abs(poses[0].y - 2.0) < 1e-9
    assert abs(poses[0].deg - 270.0) < 1e-9 or abs(poses[0].deg - (-90) % 360) < 1e-9
