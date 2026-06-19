#!/usr/bin/env bash
# Build vendored binaries when toolchain is available.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENDOR="$ROOT/vendor/kaggle-santa2025"

cd "$VENDOR"

if command -v g++ >/dev/null; then
  if g++ -O3 -std=c++17 -fopenmp -o chaos_opt chaos_optimizer.cpp 2>/dev/null; then
    echo "built chaos_opt"
  else
    echo "skip chaos_opt (needs libomp / OpenMP)"
  fi
fi

if command -v go >/dev/null; then
  go build -o solver2 solver2_src/solver2.go && echo "built solver2"
  go build -o squeeze_v3s LAST/squeeze_v3s.go && echo "built squeeze_v3s"
else
  echo "skip Go binaries (go not installed)"
fi

if command -v cargo >/dev/null; then
  cd "$ROOT/vendor/sparrow" && cargo build --release && echo "built sparrow"
else
  echo "skip Sparrow (cargo not installed)"
fi
