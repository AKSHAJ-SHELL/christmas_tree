# Tree_opti — Project Handoff

Santa 2025 (Kaggle) Christmas tree packing optimizer. This document covers what was built, known gaps, troubleshooting from real runs, and exact commands to reproduce results.

**Repository:** [AKSHAJ-SHELL/christmas_tree](https://github.com/AKSHAJ-SHELL/christmas_tree)

---

## What this project is

A Python orchestrator that reproduces the **Lane A medalist loop** from [aruaru0/kaggle-santa2025](https://github.com/aruaru0/kaggle-santa2025):

```
seeds → best(valid) → repeat(physics, ALNS) until flat → squeeze → checkpoint → merge → submission.csv
```

The competition goal is to pack 1–200 Christmas trees into the smallest square bounding box per group. Lower score is better. Output is a CSV with columns `id,x,y,deg` (e.g. `042_0`, `042_1`, …).

---

## What was built

### Core package (`tree_opti/`)

| Module | Purpose |
|--------|---------|
| `metric.py` | Official Decimal/Shapely validation and scoring (overlap gate, competition metric) |
| `geometry.py` | Tree polygon geometry and bounding-square helpers |
| `io.py` | CSV load/save, per-group extract/merge, `s`-prefixed decimal format |
| `solver_n1.py` | Closed-form optimal layout for n=1 |
| `motif_search.py` | Cluster/motif seed generation for larger n |
| `construction.py` | Baseline warm-start, cluster-freeze, seed picking |
| `runner.py` | Per-n Lane A loop + full-submission polish entry points |
| `submit.py` | Kaggle export with epsilon overlap buffer |
| `wrappers/physics.py` | `sp_wave2` → `tree_merge` → `polish_expand` → `squeeze_v3s` → `1mile` → `last_reduce` |
| `wrappers/alns.py` | `chaos_opt` + `solver2` + `merge_submission.py` |
| `wrappers/squeeze.py` | `squeeze_v3s` + `1mile` beam polish |
| `collision/sparrow_engine.py` | Sparrow JSON/SVG seed generation wrapper |

### Scripts (`scripts/`)

| Script | Purpose |
|--------|---------|
| `fetch_baseline.py` | Download or synthesize warm-start `data/baseline.csv` |
| `run_lane_a.py` | Main runner — `--mode per-n` or `--mode full-polish` |
| `run_python_polish.py` | Python-only fallback (`1mile.py` + `last_reduce.py`, no Go/C++) |
| `score.py` | Score and validate a submission CSV |
| `setup_vendor.sh` | Build `chaos_opt`, `solver2`, `squeeze_v3s`, Sparrow release binary |

### Tests (`tests/`)

- `test_metric.py` — scoring and validation
- `test_geometry_gate0.py` — geometry invariants
- `test_runner.py` — orchestrator smoke tests
- `test_sparrow_*.py` — Sparrow round-trip (marked `@pytest.mark.sparrow`)

### Docs

- `README.md` — quick start
- `docs/binary_contracts.md` — vendored binary CLI reference

### Local artifacts produced during development

These are **gitignored** but exist after a full per-n run:

- `data/baseline.csv` — warm-start submission
- `data/submission.csv` — merged best layouts (upload candidate)
- `data/submission_final.csv` — epsilon-buffered Kaggle export
- `data/checkpoints/*.json` — per-n best layouts (n=1..200)
- `data/_polish_*.csv` — temp files from Python polish script

---

## Architecture

```mermaid
flowchart TD
    A[fetch_baseline.py] --> B[data/baseline.csv]
    B --> C{run_lane_a.py mode}
    C -->|per-n| D[collect_seeds per n]
    D --> E[optimize_n: physics ↔ ALNS loop]
    E --> F[squeeze]
    F --> G[data/checkpoints/n.json]
    G --> H[merge_best → submission.csv]
    C -->|full-polish| I[run_alns_full_submission]
    I --> H
    H --> J[score.py / submit.py]
```

### Run modes

**`--mode per-n`** (slowest, highest quality potential)

- For each n in `[start, end]`: seeds → physics → ALNS (repeat until flat) → squeeze → checkpoint
- Supports `--workers N` for parallel n (each worker spawns vendor subprocesses)

**`--mode full-polish`** (default, faster)

- Runs `chaos_opt` + `solver2` ALNS loop on the entire submission file (2 inner loops)
- Skips per-n physics chain

**`run_python_polish.py`** (no compiled binaries)

- Only `1mile.py` + `last_reduce.py` from vendor repo
- Limited improvement vs full pipeline

---

## Known gaps and issues

### 1. Vendor binaries not built (critical for ALNS/squeeze)

At handoff time, these were **missing** from `vendor/kaggle-santa2025/`:

- `chaos_opt` (C++, needs `g++` + OpenMP)
- `solver2` (Go)
- `squeeze_v3s` (Go)

Without them:

- `full-polish` mode passes through baseline unchanged
- Per-n ALNS and squeeze steps are no-ops
- Only physics (`sp_wave2`) and Python scripts (`1mile.py`, `last_reduce.py`) run

**Fix:**

```bash
bash scripts/setup_vendor.sh
```

Requires: `go`, `g++` (with libomp on macOS: `brew install libomp`), optionally `cargo` for Sparrow seeds.

### 2. `pygame` not listed in `[physics]` extra

`sp_wave2.py` imports `pygame` at module load time even without `--view`. `pyproject.toml` only lists `pymunk` under `[physics]`.

**Symptom:** `CalledProcessError` from `run_physics` → `sp_wave2.py` exit code 1. Stderr is hidden because `run_cmd` uses `capture_output=True`.

**Fix:**

```bash
pip install pygame pymunk
# or
pip install -e ".[physics]" && pip install pygame
```

**Debug directly:**

```bash
python vendor/kaggle-santa2025/sp_wave2.py -s 3 -e 3 -t 1 -w 1 \
  -u data/baseline.csv -o /tmp/test_physics.csv
```

### 3. Hardcoded `python3` in subprocess calls

Wrappers invoke `"python3"` not `sys.executable`. If the venv is not activated, subprocesses may use system Python without deps.

**Fix:** Always activate venv or use `.venv/bin/python scripts/run_lane_a.py`.

### 4. Subprocess errors are swallowed

`tree_opti/wrappers/_common.py` → `run_cmd` captures stdout/stderr. Failures surface only as `CalledProcessError` without the underlying traceback.

### 5. Vendor repos are not committed

`vendor/kaggle-santa2025` and `vendor/sparrow` must be cloned locally (nested git repos). They are excluded from this repository; clone after checkout.

### 6. Sparrow binary optional

`collect_seeds` tries Sparrow for n>30; failure is silently skipped. Build with `cargo build --release` in `vendor/sparrow`.

### 7. Nested multiprocessing

`run_lane_a.py --workers 4` uses `ProcessPoolExecutor`; each worker runs `sp_wave2.py` which spawns its own `ProcessPoolExecutor`. High CPU/memory use; start with `--workers 1` when debugging.

### 8. `data/*.csv` gitignored

Submission outputs are local-only. Regenerate with the commands below after clone.

### 9. Competition metric vs public leaderboards

Scores depend on exact Decimal/Shapely validation in `metric.py`. Small float differences vs other tooling are possible; use `scripts/score.py` as the local source of truth.

---

## Commands to run (full workflow)

### One-time setup

```bash
cd Tree_opti   # or clone christmas_tree and cd into it

python3 -m venv .venv
source .venv/bin/activate

pip install -e ".[dev]"
pip install pygame pymunk   # physics deps (pygame not in pyproject yet)

# Vendor source (required)
git clone --depth 1 https://github.com/aruaru0/kaggle-santa2025 vendor/kaggle-santa2025
git clone --depth 1 https://github.com/akaliutau/sparrow vendor/sparrow

# Build binaries (optional but needed for ALNS/squeeze)
bash scripts/setup_vendor.sh
```

### Baseline

```bash
python scripts/fetch_baseline.py
# → data/baseline.csv
```

### Run optimization

**Full-submission ALNS polish (default, needs Go/C++ binaries):**

```bash
python scripts/run_lane_a.py \
  --mode full-polish \
  --baseline data/baseline.csv \
  --output data/submission.csv \
  --tlim 60
```

**Per-n loop (needs pygame + pymunk + binaries for full effect):**

```bash
python scripts/run_lane_a.py \
  --mode per-n \
  --start 1 \
  --end 200 \
  --workers 4 \
  --tlim 30 \
  --baseline data/baseline.csv \
  --output data/submission.csv \
  --checkpoints data/checkpoints
```

**Small smoke test:**

```bash
python scripts/run_lane_a.py \
  --mode per-n \
  --start 1 \
  --end 10 \
  --workers 1 \
  --tlim 15
```

**Python-only (no Go/C++):**

```bash
python scripts/run_python_polish.py \
  -i data/baseline.csv \
  -o data/submission.csv \
  --mile-iter 3
```

### Score and validate

```bash
python scripts/score.py data/submission.csv
python scripts/score.py data/submission.csv --validate-only
python scripts/score.py data/submission.csv -d   # debug breakdown
```

### Kaggle-ready export (epsilon buffer)

```bash
python scripts/run_lane_a.py \
  --mode full-polish \
  --output data/submission_final.csv \
  --submit
```

Or:

```bash
python -c "
from tree_opti.submit import prepare_from_file
prepare_from_file('data/submission.csv', 'data/submission_final.csv')
"
```

### Tests

```bash
pytest tests/ -m "not sparrow"
pytest tests/ -m sparrow   # needs Sparrow release binary
```

---

## Troubleshooting reference

| Error | Likely cause | Fix |
|-------|----------------|-----|
| `unrecognized arguments: ...` | Literal `...` passed to CLI | Use real flags; see examples above |
| `CalledProcessError` on `sp_wave2.py` | Missing `pygame` or wrong Python | `pip install pygame`; use venv Python |
| `Baseline missing` | No `data/baseline.csv` | `python scripts/fetch_baseline.py` |
| No score improvement | Binaries not built | `bash scripts/setup_vendor.sh` |
| `Vendor repo missing` | No `vendor/kaggle-santa2025` | `git clone` vendor repos |
| High CPU / hangs | Too many nested workers | `--workers 1`, smaller `--end` |

---

## File layout

```
Tree_opti/
├── HANDOFF.md              ← this file
├── README.md
├── pyproject.toml
├── requirements.txt
├── tree_opti/              ← Python package
├── scripts/                ← CLI entry points
├── tests/
├── docs/binary_contracts.md
├── data/                   ← CSV outputs (gitignored except .gitkeep)
└── vendor/                 ← clone locally (not in git)
    ├── kaggle-santa2025/   ← physics, ALNS, squeeze binaries + scripts
    └── sparrow/            ← seed generation (Rust)
```

---

## Session notes (what was done in development)

1. Mapped project structure, run modes, and vendor binary dependencies.
2. Documented three execution paths: `full-polish`, `per-n`, and `run_python_polish.py`.
3. Diagnosed `per-n` crash: `sp_wave2.py` failing due to missing `pygame` (stderr hidden by `capture_output=True`).
4. Clarified CLI usage (`...` is not a valid argument; must pass explicit flags).
5. Confirmed per-n run can produce `data/checkpoints/001.json` … `200.json` and `data/submission.csv` when physics deps are installed.
6. Identified unbuilt vendor binaries (`chaos_opt`, `solver2`, `squeeze_v3s`) as blocker for ALNS/squeeze improvement.

---

## Recommended next steps

1. Add `pygame` to `[project.optional-dependencies] physics` in `pyproject.toml`.
2. Build vendor binaries and rerun `full-polish` with `--tlim 300+`.
3. Surface subprocess stderr in `run_cmd` on failure (or log to file).
4. Use `sys.executable` instead of hardcoded `python3` in wrappers.
5. Consider git submodules for `vendor/` instead of manual clone.
6. Add CI that runs `pytest -m "not sparrow"` on push.

---

## Links

- [Kaggle Santa 2025 competition](https://www.kaggle.com/competitions/santa-2025)
- [aruaru0/kaggle-santa2025](https://github.com/aruaru0/kaggle-santa2025) — vendor physics/ALNS toolchain
- [akaliutau/sparrow](https://github.com/akaliutau/sparrow) — seed solver
- [AKSHAJ-SHELL/christmas_tree](https://github.com/AKSHAJ-SHELL/christmas_tree) — this repo
