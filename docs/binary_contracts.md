# Binary contracts — aruaru0/kaggle-santa2025

Read-first reference for orchestrator wrappers. Each tool maps to `_run_xxx(layout, n, tlim) -> layout`.

**Decision (Lane A):** Single-group CSV extraction for per-n `optimize_n`. Whole-file path for `run_alns_full_submission` / `do_sa.sh` reproduction.

## Orchestrator reference

### `do_all.sh` — physics waves (WAVE → V3 → V2)

Per wave:
```
sp_wave2|sp-v3|sp-gravity-v2  -s START -e END -t SEC -w WORKERS -u submission.csv -o submission_physics.csv [--seed N]
→ tree_merge.py                    # tmp/tree*.csv → tree.csv
→ polish_expand.py -i tree.csv -o tree.csv [-t TARGET_N] [-w WORKERS]
→ squeeze_v3s -i tree.csv -o submission_1mile.csv
→ 1mile.py -i submission_1mile.csv -o submission_1mile.csv -n MILE_ITER
→ last_reduce.py -i submission_1mile.csv -o submission_1mile.csv [-w WORKERS]
→ merge_submission.py submission.csv submission_1mile.csv submission.csv
```

Defaults in shell: `START=1 END=200`, wave times 30/1/30 sec, `mile_iter=5`.

### `do_sa.sh` — ALNS loop (×2 inner)

```
chaos_opt -i submission.csv -o t.csv -n ITER -r REPEATS -t T0
→ merge_submission.py submission.csv t.csv submission.csv
solver2 -i submission.csv -o t.csv -n ITER -t0 TEMP -r RESTARTS -s SEED
→ merge_submission.py submission.csv t.csv submission.csv
# after loops:
squeeze_v3s -i submission.csv -o t.csv
→ merge_submission.py
1mile.py -i submission.csv -o t.csv -n 3
→ merge_submission.py
```

---

## Per-binary contracts

| Binary | Source | Input | Output | Flags | Scope |
|--------|--------|-------|--------|-------|-------|
| **solver2** | `solver2_src/solver2.go` | CSV `-i` | CSV `-o` | `-n` iters (default 15000), `-r` restarts (16), `-s` seed, `-t0` init temp (negative → randomized), `-fix` local search | All groups in CSV; OpenMP per group |
| **chaos_opt** | `chaos_optimizer.cpp` | CSV `-i` | CSV `-o` | `-n` iter (50000), `-r` repeats (1), `-t` T0 (50.0) | All groups in CSV; OpenMP per group |
| **squeeze_v3s** | `LAST/squeeze_v3s.go` | CSV `-i` | CSV `-o` | `-s` start N (1), `-e` end N (200), `-w` workers | **Per-config range** via `-s/-e` |
| **1mile.py** | `1mile.py` | CSV `-i` | CSV `-o` | `-n` squeeze iterations (1) | Per group in CSV |
| **sp_wave2.py** | `sp_wave2.py` | warm `-u` CSV | `-o` + `tmp/tree*.csv` | `-s/-e` range, `-t` sec, `-w` workers, `--seed`, `--random`, `--switch-time` | Per n in range; parallel workers |
| **sp-v3.py** | `sp-v3.py` | same | same | same | same |
| **sp-gravity-v2.py** | `sp-gravity-v2.py` | same | same | same | same |
| **polish_expand.py** | `polish_expand.py` | CSV `-i` | CSV `-o` | `-w` workers, `-t` target n list (`10,20-30`) | Selected groups |
| **last_reduce.py** | `last_reduce.py` | CSV `-i` | CSV `-o` | `-w` workers | All groups; rotation+squeeze |
| **tree_merge.py** | `tree_merge.py` | `tmp/tree*.csv` | `tree.csv` | none | Concat parallel physics shards |
| **merge_submission.py** | `merge_submission.py` | `file1 file2 out` | merged CSV | valid beats invalid; lower s²/n wins | Per-n merge |

---

## Sparrow (seed generation — separate vendor)

| Tool | Source | Input | Output | Flags |
|------|--------|-------|--------|-------|
| **sparrow** | `vendor/sparrow` | JSON `-i inst.json` | SVG `final_*.svg` | `-t` time limit (sec) |

JSON schema (`vendor/sparrow/data/input/*.json`):
```json
{
  "name": "...",
  "items": [{"id": 0, "demand": N, "shape": {"type": "simple_polygon", "data": [[x,y],...]}}],
  "strip_height": SIDE
}
```

SVG → competition frame: `y = -ty`, `deg = -deg_svg`.

---

## Wrapper mapping (tree_opti)

| Wrapper | Invokes |
|---------|---------|
| `wrappers/physics.py` | sp_wave2 → tree_merge → polish_expand → squeeze_v3s → 1mile → last_reduce |
| `wrappers/alns.py` | chaos_opt → merge → solver2 → merge |
| `wrappers/squeeze.py` | squeeze_v3s → 1mile |
| `runner.run_alns_full_submission` | Full do_sa inner loop on whole CSV |

---

## Build commands

```bash
cd vendor/kaggle-santa2025
g++ -Ofast -march=native -std=c++17 -fopenmp -o chaos_opt chaos_optimizer.cpp
go build -o solver2 solver2_src/solver2.go   # or solver2_src/
go build -o squeeze_v3s LAST/squeeze_v3s.go

cd vendor/sparrow
cargo build --release
```
