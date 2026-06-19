"""Sparrow subprocess wrapper — JSON in, SVG parse out, frame mapping."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from tree_opti.geometry import TREE_VERTICES
from tree_opti.io import Layout, Pose

SPARROW_DIR = Path(__file__).resolve().parents[2] / "vendor" / "sparrow"
TX_RE = re.compile(
    r"translate\(([-\d.eE+]+)[ ,]+([-\d.eE+]+)\).*?rotate\(([-\d.eE+]+)\)",
    re.DOTALL,
)


@dataclass
class SparrowConfig:
    sparrow_dir: Path = SPARROW_DIR
    step: float = 0.99
    default_tlim: float = 20.0
    use_release_binary: bool = True


def _sparrow_binary(cfg: SparrowConfig) -> list[str]:
    release = cfg.sparrow_dir / "target" / "release" / "sparrow"
    if cfg.use_release_binary and release.exists():
        return [str(release)]
    return ["cargo", "run", "--release", "--"]


def build_instance(n: int, side: float, tree_vertices=None) -> dict:
    """Build jagua-rs/sparrow instance JSON — keys from vendor/sparrow/data/input/*.json."""
    verts = tree_vertices if tree_vertices is not None else TREE_VERTICES
    return {
        "name": f"trees_{n}",
        "items": [
            {
                "id": 0,
                "demand": n,
                "shape": {
                    "type": "simple_polygon",
                    "data": [[float(px), float(py)] for px, py in verts],
                },
            }
        ],
        "strip_height": float(side),
    }


def parse_svg(svg: str) -> list[Pose]:
    poses: list[Pose] = []
    for tx, ty, deg in TX_RE.findall(svg):
        x = float(tx)
        y = -float(ty)
        d = -float(deg)
        poses.append(Pose(x, y, d % 360))
    return poses


def _find_output_svg(cfg: SparrowConfig, workdir: Path) -> Path | None:
    for candidate in [workdir, cfg.sparrow_dir / "output", cfg.sparrow_dir]:
        if candidate.is_file() and candidate.suffix == ".svg":
            return candidate
        if candidate.is_dir():
            matches = sorted(candidate.glob("final_*.svg"), key=lambda p: p.stat().st_mtime, reverse=True)
            if matches:
                return matches[0]
            matches = sorted(candidate.glob("*.svg"), key=lambda p: p.stat().st_mtime, reverse=True)
            if matches:
                return matches[0]
    return None


def run_sparrow(inst: dict, tlim: float, cfg: SparrowConfig | None = None) -> list[Pose]:
    cfg = cfg or SparrowConfig()
    if not cfg.sparrow_dir.exists():
        raise FileNotFoundError(f"Sparrow not vendored at {cfg.sparrow_dir}")

    with tempfile.TemporaryDirectory() as td:
        workdir = Path(td)
        ip = workdir / "inst.json"
        ip.write_text(json.dumps(inst))

        cmd = _sparrow_binary(cfg) + ["-i", str(ip), "-t", str(tlim)]
        subprocess.run(cmd, cwd=cfg.sparrow_dir, check=True, capture_output=True, text=True)

        svg_path = _find_output_svg(cfg, workdir) or _find_output_svg(cfg, cfg.sparrow_dir)
        if svg_path is None:
            raise FileNotFoundError("Sparrow did not produce an SVG output file")
        return parse_svg(svg_path.read_text())


def pack_into_square(
    n: int,
    side: float,
    tree_vertices=None,
    tlim: float = 20.0,
    cfg: SparrowConfig | None = None,
) -> Layout | None:
    inst = build_instance(n, side, tree_vertices)
    try:
        poses = run_sparrow(inst, tlim, cfg)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    if len(poses) != n:
        return None
    return poses


def seed_layout(
    n: int,
    side0: float,
    hint: Layout | None = None,
    step: float = 0.99,
    tlim: float = 20.0,
    cfg: SparrowConfig | None = None,
) -> Layout | None:
    cfg = cfg or SparrowConfig(step=step, default_tlim=tlim)
    best: Layout | None = None
    side = side0
    while True:
        packed = pack_into_square(n, side, tlim=tlim, cfg=cfg)
        if packed is None:
            break
        best = packed
        side *= step
    return best
