"""The embedding model, loaded on the first question (about 2 s), on this machine only.

A question is embedded as "task: search result | query: ...", the model's own rule for a question. The rows of a map
were embedded with the clustering prefix; a question with that prefix finds the work it was made from in the first ten
far less often (title as the question, 300 works of the AI map: 75% against 96%; eight words from the middle of the
text: 11% against 36%), so questions never use it. A new row that joins a map (a feed item) does.
"""
import os
import threading

QUESTION = "task: search result | query: "
ROW = "task: clustering | query: "
MODEL = "google/embeddinggemma-300m"
_lock = threading.Lock()
_model = None


def _load():
    global _model
    if _model is None:
        cache = os.environ.setdefault("FASTEMBED_CACHE_PATH", os.path.expanduser("~/.cache/fastembed"))
        if os.path.isdir(os.path.join(cache, "models--onnx-community--embeddinggemma-300m-ONNX")):
            os.environ.setdefault("HF_HUB_OFFLINE", "1")   # the model is here: no request goes out
        from fastembed import TextEmbedding
        _model = TextEmbedding(model_name=MODEL, threads=int(os.environ.get("ATLAS_THREADS", "4")))
    return _model


def warm():
    """Load the model on a background thread (called by the first tool call)."""
    def go():
        with _lock:
            _load()
    if _model is None:
        threading.Thread(target=go, daemon=True).start()


def embed(texts, prefix=QUESTION, batch=8):
    """Unit vectors, one row per text, in order."""
    import numpy as np
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))   # similar lengths per batch: less padding
    with _lock:
        vecs = list(_load().embed([prefix + texts[i] for i in order], batch_size=batch))
    out = np.zeros((len(texts), len(vecs[0])), dtype=np.float32)
    out[order] = np.array(vecs, dtype=np.float32)
    return out / np.linalg.norm(out, axis=1, keepdims=True)
