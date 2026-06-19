"""Collision engine protocol — Sparrow is seeder, not per-move oracle."""

from __future__ import annotations

from typing import Protocol

from tree_opti.io import Layout


class CollisionEngine(Protocol):
    def seed_layout(self, n: int, side0: float, hint: Layout | None = None) -> Layout | None: ...
