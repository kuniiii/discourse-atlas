#!/bin/bash
# E refit with the resolutions its notes describe (method.py's default for "supported" is 0.2, which gives 1 group).
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 1   # the repo root
export OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
# (no wait loop: run directly, one at a time)
S=research/map-stability
echo "== verify-E06 $(date +%T)"
E_LEVELS="supported=0.6,k14=1.0" systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
  .venv/bin/python -I $S/harness/run.py $S/alternatives/E-persistent-granularity/method.py --name verify-E06 --suites S4 --reps 1 --no-plot 2>&1 | tail -14
echo "== done $(date +%T)"
