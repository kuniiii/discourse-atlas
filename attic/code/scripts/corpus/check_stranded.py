"""Stranded items: works the 2D map placed far from their nearest neighbours in the embedding space.

Run: .venv/bin/python scripts/corpus/check_stranded.py (inside systemd-run, it holds a 2000 x 16967 block).
Found 4 Dec 2026 from Peter's question about "Nvidia agrees to acquire Hugging Face" sitting in XR (H17477):
its 15 nearest works by text sit in region 6, but UMAP placed it (in 2D and 10D) inside 4b EEG.
"""
import json, numpy as np
m=json.load(open('corpus/map.json')); its=m['items']; idx=[o['id'] for o in its]
ids=json.load(open('corpus/work/emb-gemma-rich-full.ids.json')); ids=ids if isinstance(ids,list) else ids['ids']
sp=np.load('corpus/work/space-gemma-rich-full-coral0.3.npy').astype(np.float32); sp/=np.linalg.norm(sp,axis=1,keepdims=True)
pos={o['id']:(o['x'],o['y'],o['region'],o.get('fit')) for o in its}
X=np.array([pos[i][:2] for i in ids]); R=np.array([pos[i][2] for i in ids]); F=np.array([bool(pos[i][3]) for i in ids])
items={json.loads(l)['id']:json.loads(l) for l in open('corpus/items.jsonl')}
K=15; out=[]
for a in range(0,len(ids),2000):
    S=sp[a:a+2000]@sp.T
    for r,row in enumerate(S):
        i=a+r; row[i]=-9; nn=np.argpartition(-row,K)[:K]
        med=np.median(X[nn],axis=0); d=float(np.hypot(*(X[i]-med)))
        same=float(np.mean(R[nn]==R[i]))
        out.append((d,same,i))
out.sort(reverse=True)
d=np.array([o[0] for o in out]); print('items',len(out),'2D dist to neighbour median: p50 %.3f p90 %.3f p99 %.3f'%tuple(np.percentile(d,[50,90,99])))
strand=[o for o in out if o[0]>0.15 and o[1]<0.2]
print('stranded (>0.15 of map width from its 15 nearest, <20%% of them in its region):',len(strand),' fit:',sum(F[o[2]] for o in strand))
from collections import Counter
print('by source:',Counter(items[ids[o[2]]]['source_group'] for o in strand).most_common(6))
print('by text_kind:',Counter(items[ids[o[2]]].get('text_kind') for o in strand).most_common(4))
for dd,ss,i in strand[:12]: print(round(dd,3), ids[i], 'fit' if F[i] else '   ', 'region',R[i], items[ids[i]]['title'][:70])
