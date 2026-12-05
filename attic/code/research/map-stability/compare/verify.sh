#!/bin/bash
# Re-fit one key comparison per alternative with the shared harness, one job at a time, each under a 4 GB cap.
# Writes results/verify-*.json (no plots). Waits for any other harness run to finish first.
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 1   # the repo root
export OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
while pgrep -f "harness/run.py" > /dev/null; do sleep 5; done
S=research/map-stability
run() {  # name method suites
  echo "== $1 $(date +%T)"
  systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
    .venv/bin/python -I $S/harness/run.py "$2" --name "$1" --suites "$3" --reps 1 --no-plot 2>&1 | grep -v "^    member" | tail -25
  echo "== $1 done $(date +%T) exit ${PIPESTATUS[0]}"
}
run verify-A $S/alternatives/A-codebook-jev/method.py S4,S5
run verify-B $S/alternatives/B-discover-freeze/method_B.py S4,S5
run verify-D $S/alternatives/D-topics-phrases/method_topics_phrases.py S4
run verify-E $S/alternatives/E-persistent-granularity/method.py S4
run verify-baseline $S/harness/methods/baseline.py S4
