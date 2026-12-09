#!/bin/sh
# Larger models on the model-comparison sample only (spaces.sample_mask, 3,784 items): embedding the whole corpus
# with them would take about two hours each on this CPU. Same cap, one at a time.
cd "$(dirname "$0")"
export FASTEMBED_CACHE_PATH="$HOME/.cache/fastembed"
s() {  # TAG MODEL PREFIX BATCH
  [ -f "emb/$1.sample-full.npy" ] && return
  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
    .venv/bin/python -I embed.py "$2" title full --tag "$1" --prefix "$3" --batch "$4" --threads 12 --sample >> "logs/$1.log" 2>&1
}
s gemma-300m  google/embeddinggemma-300m         "task: clustering | query: " 16
s mxbai-large mixedbread-ai/mxbai-embed-large-v1 ""                           16
# nomic on the whole corpus ran out of the 4 GB cap on its longest texts (8,192-token context, batch 32): sample, batch 4
s nomic-v1.5  nomic-ai/nomic-embed-text-v1.5     "clustering: "               4
