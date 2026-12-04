"""Title plus abstract vectors for the research lens (bge-small, local, 2 threads), so that citation neighbours can be
compared with meaning from the whole abstract and not only the title. Writes out/emb-small-abs.npy and its id list."""
import json, sys
import numpy as np
from fastembed import TextEmbedding
from common import *

which = sys.argv[1] if len(sys.argv) > 1 else "venue"
its = [it for it in items() if it["lens"] == "research" and (which == "all" or it.get("source_kind") == "venue paper")]
texts = [((it.get("title") or "") + ". " + (it.get("text") or ""))[:4000] for it in its]
# never fetch: the model must already be in the fastembed cache (the first run on 3 Dec 2026 let fastembed check the
# Hugging Face hub for its 5 files, outside polite; fixed here)
m = TextEmbedding(model_name="BAAI/bge-small-en-v1.5", threads=2, cache_dir=os.path.expanduser("~/.cache/fastembed"), local_files_only=True)
V = np.array(list(m.embed(texts, batch_size=16)), dtype=np.float32)
np.save(os.path.join(OUT, f"emb-small-abs-{which}.npy"), V)
json.dump([it["id"] for it in its], open(os.path.join(OUT, f"emb-small-abs-{which}-ids.json"), "w"))
print(which, V.shape)
