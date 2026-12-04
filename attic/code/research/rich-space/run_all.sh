#!/bin/sh
# Every embedding run of this test, one at a time, each inside the memory cap. Rerun from research/rich-space/.
# Skips a run whose .npy already exists. Logs go to logs/.
cd "$(dirname "$0")"
export FASTEMBED_CACHE_PATH="$HOME/.cache/fastembed"
run() {  # TAG MODEL PREFIX BATCH SHAPE...
  tag=$1; model=$2; prefix=$3; batch=$4; shift 4
  todo=""
  for sh in "$@"; do [ -f "emb/$tag-$sh.npy" ] || todo="$todo $sh"; done
  [ -z "$todo" ] && return
  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
    .venv/bin/python -I embed.py "$model" $todo --tag "$tag" --prefix "$prefix" --batch "$batch" --threads 12 \
    >> "logs/$tag.log" 2>&1
}
swap() {  # ENVVAR MODE LENS TAGPREFIX: re-embed one lens of bge-base full with other text, the rest copied
  t=$(echo "$2" | tr -d '+')
  [ -f "emb/bge-base-$4$t-full.npy" ] && return
  env "$1=$2" systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
    .venv/bin/python -I embed.py BAAI/bge-base-en-v1.5 full --tag "bge-base-$4$t" --base bge-base --lens "$3" \
    --threads 12 >> "logs/swaps.log" 2>&1
}
run bge-base     BAAI/bge-base-en-v1.5               ""                           32 title full
# talk abstracts from conference sites (research/talk-abstracts), high and medium matches, two ways
swap RICH_TALK_MODE abstract talks talk
swap RICH_TALK_MODE abstract+youtube talks talk
# Hacker News text (research/hn-text), once it exists
if [ -f ../hn-text/hn_text.jsonl ]; then
  for mode in link self+link self+link+comments; do swap RICH_HN_MODE $mode news hn; done
fi
# news titles embedded as search queries (bge's query instruction): the model's own bridge from short to long text
[ -f emb/bge-base-newsq-full.npy ] || systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
  .venv/bin/python -I embed.py BAAI/bge-base-en-v1.5 full --tag bge-base-newsq --base bge-base --lens news \
  --prefix "Represent this sentence for searching relevant passages: " --threads 12 >> logs/swaps.log 2>&1
# (nomic-v1.5 on the whole corpus ran out of the 4 GB cap at batch 32: see run_sample.sh)
run bge-base     BAAI/bge-base-en-v1.5               ""                           32 eq64 chunks
# (gemma-300m and mxbai-large on the whole corpus: replaced by run_sample.sh and the gemma-rich run below)

# the winner of the sample comparison, on the whole corpus, with the richest text of every lens
[ -f emb/gemma-rich-full.npy ] || RICH_TALK_MODE=abstract+youtube RICH_HN_MODE=self+link+comments \
  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 \
  .venv/bin/python -I embed.py google/embeddinggemma-300m title full --tag gemma-rich \
  --prefix "task: clustering | query: " --batch 8 --threads 12 >> logs/gemma-rich.log 2>&1
