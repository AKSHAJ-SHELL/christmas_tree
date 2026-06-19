# Tree_opti — Lane A (Santa 2025)

Medalist-loop reproduction: **physics ↔ ALNS alternate**, then squeeze. Invoke [aruaru0/kaggle-santa2025](https://github.com/aruaru0/kaggle-santa2025) binaries; build seed generation + orchestrator + validation locally.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Vendor deps
git clone --depth 1 https://github.com/aruaru0/kaggle-santa2025 vendor/kaggle-santa2025
git clone --depth 1 https://github.com/akaliutau/sparrow vendor/sparrow

# Build binaries (see docs/binary_contracts.md)
cd vendor/kaggle-santa2025
g++ -Ofast -std=c++17 -fopenmp -o chaos_opt chaos_optimizer.cpp
go build -o solver2 ./solver2_src  # adjust path if needed
go build -o squeeze_v3s ./LAST/squeeze_v3s.go
cd ../sparrow && cargo build --release

# Baseline + run
python scripts/fetch_baseline.py
pytest tests/ -m "not sparrow"
python scripts/run_lane_a.py --mode full-polish --tlim 60
python scripts/score.py data/submission.csv
```

## Layout

- `tree_opti/metric.py` — official Decimal/Shapely gate
- `tree_opti/collision/sparrow_engine.py` — Sparrow JSON/SVG wrapper
- `tree_opti/runner.py` — per-n loop + merge
- `tree_opti/wrappers/` — physics / ALNS / squeeze binary adapters
- `docs/binary_contracts.md` — CLI reference (read-first)

## Lane A per-n loop

```
seeds → best(valid) → repeat(physics, alns) until flat → squeeze → checkpoint
```
