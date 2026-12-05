#!/bin/bash
# After verify.sh: C's data-fix and growth suites (new 30-member ensembles), then B's rediscovery recheck.
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 1   # the repo root
export OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
# (no wait loop: run directly, one at a time)
S=research/map-stability
echo "== C S4,S5 $(date +%T)"
systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
  .venv/bin/python -I $S/harness/run.py $S/alternatives/C-consensus/method.py --name C-consensus-partial --suites S1,S4,S5 --reps 1 --reuse 2>&1 | grep -v "^    member" | tail -30
echo "== C done $(date +%T) exit ${PIPESTATUS[0]}"
echo "== B reseed $(date +%T)"
systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 .venv/bin/python -I $S/compare/check_B_reseed.py 2>&1 | tail -5
echo "== all done $(date +%T)"
