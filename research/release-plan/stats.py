"""Numbers for research/release-plan.md, computed from the corpus (read-only).

Run: python3 -I research/release-plan/stats.py   (writes research/release-plan/stats.json)
Reads corpus/items.jsonl, corpus/raw/*-s2.json, corpus/raw/venues/*.json, corpus/*.json, work files and the
codebook v2 store. Writes nothing else.
"""
import collections, glob, json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
P = lambda *a: os.path.join(ROOT, *a)
out = {}

items = [json.loads(l) for l in open(P('corpus/items.jsonl'))]
out['items_total'] = len(items)
by_lens = collections.Counter(i['lens'] for i in items)
out['by_lens'] = dict(by_lens)
by_kind = collections.Counter(i['source_kind'] for i in items)
out['by_source_kind'] = dict(by_kind)

# Research: venue papers against arXiv preprints
venue = [i for i in items if i['lens'] == 'research' and i['source_kind'] == 'venue paper']
arxiv = [i for i in items if i['lens'] == 'research' and i['source_kind'] != 'venue paper']
out['venue_n'] = len(venue)
out['arxiv_n'] = len(arxiv)
out['arxiv_with_text'] = sum(1 for i in arxiv if (i.get('text') or '').strip())
out['venue_with_text'] = sum(1 for i in venue if (i.get('text') or '').strip())
out['venue_by_label'] = dict(collections.Counter(i['source_label'] for i in venue))

# Licences of venue papers, from Semantic Scholar's openAccessPdf.license, joined by DOI
lic = {}
for rec in json.load(open(P('corpus/raw/uist-s2.json'))):
    doi = ((rec.get('externalIds') or {}).get('DOI') or '').lower()
    if doi:
        lic[doi] = ((rec.get('openAccessPdf') or {}).get('license'))
for doi, rec in json.load(open(P('corpus/raw/venue-abstracts-s2.json'))).items():
    if rec:
        lic.setdefault(doi.lower(), (rec.get('openAccessPdf') or {}).get('license'))
abstract_from = {}
for f in glob.glob(P('corpus/raw/venues/*.json')):
    for p in json.load(open(f))['papers']:
        abstract_from[p['doi'].lower()] = p.get('abstract_from')

def doi_of(i):
    m = re.search(r'doi\.org/(.+)$', i.get('url') or '')
    return (i.get('doi') or (m.group(1) if m else '')).lower()

lic_count = collections.Counter()
lic_by_year = collections.Counter()
af = collections.Counter()
for i in venue:
    d = doi_of(i)
    if d not in lic:
        v = 'no S2 record matched'
    else:
        v = lic[d] or 'none recorded'
    lic_count[v] += 1
    lic_by_year[(v, i['date'][:4])] += 1
    af[abstract_from.get(d, 'not in venue raw files (UIST or other)')] += 1
out['venue_licence'] = dict(lic_count.most_common())
out['venue_licence_by_year'] = {f'{k[0]}|{k[1]}': v for k, v in sorted(lic_by_year.items())}
cc = sum(v for k, v in lic_count.items() if k.startswith('CC'))
pd = sum(v for k, v in lic_count.items() if k in ('PD', 'publicdomain', 'public-domain'))
out['venue_cc_any'] = cc
out['venue_public_domain'] = pd
out['venue_no_cc'] = len(venue) - cc - pd
out['venue_abstract_from'] = dict(af.most_common())

# Talks
talks = [i for i in items if i['lens'] == 'talks']
out['talks_by_group'] = dict(collections.Counter(i['source_group'] for i in talks))
out['talks_with_speakers'] = sum(1 for i in talks if i.get('speakers'))
out['talks_with_org'] = sum(1 for i in talks if i.get('org'))
out['talks_with_views'] = sum(1 for i in talks if i.get('views'))
out['talks_with_text'] = sum(1 for i in talks if (i.get('text') or '').strip())
out['talks_with_chapters'] = sum(1 for i in talks if i.get('chapters'))
out['talks_host_own'] = sum(1 for i in talks if i.get('host_own'))
text_words = sorted(len((i.get('text') or '').split()) for i in talks if (i.get('text') or '').strip())
out['talks_text_median_words'] = text_words[len(text_words) // 2] if text_words else 0

# Podcasts
pods = [i for i in items if i['lens'] == 'podcasts']
out['podcasts_by_show'] = dict(collections.Counter(i['source'] for i in pods))
out['podcasts_text_kind'] = dict(collections.Counter(i['text_kind'] for i in pods))
out['podcasts_core_points'] = sum(len(i.get('core_points') or []) for i in pods)
out['podcasts_with_transcript_url'] = sum(1 for i in pods if i.get('transcript_url'))
out['podcasts_url_hosts'] = dict(collections.Counter(re.sub(r'^https?://([^/]+)/.*$', r'\1', i['url'] or '') for i in pods))

# Hacker News
hn = [i for i in items if i['lens'] == 'news']
out['hn_n'] = len(hn)
out['hn_with_ext_url'] = sum(1 for i in hn if i.get('ext_url'))
out['hn_text_nonempty'] = sum(1 for i in hn if (i.get('text') or '').strip())

# YC
yc = [i for i in items if i['lens'] == 'yc']
out['yc_n'] = len(yc)
out['yc_with_description'] = sum(1 for i in yc if (i.get('text') or '').strip())
out['yc_status'] = dict(collections.Counter(i.get('status') for i in yc))

# Fields that come from the old AI currents project (data/), not from this corpus
out['items_with_theme_old'] = sum(1 for i in items if i.get('theme_old'))
out['items_with_currents_old'] = sum(1 for i in items if i.get('currents_old'))

# Model-made fields
out['ai_by'] = dict(collections.Counter(i['ai_by'] for i in items))
out['jev_p_present'] = sum(1 for i in items if i.get('jev_p') is not None)
try:
    jl = json.load(open(P('corpus/work/jev-labels.json')))
    out['jev_labels_entries'] = len(jl) if hasattr(jl, '__len__') else None
except Exception as e:
    out['jev_labels_entries'] = f'unread: {type(e).__name__}'

# Derived files
m = json.load(open(P('corpus/map.json')))
out['map_items'] = len(m['items'])
out['map_groups'] = dict(collections.Counter(c['level'] for c in m['clusters']))
ph = json.load(open(P('corpus/phrases.json')))['phrases']
out['phrases_total'] = len(ph)
out['phrases_kept'] = sum(1 for p in ph if p.get('keep'))
out['phrases_kept_by_type'] = dict(collections.Counter(p['type'] for p in ph if p.get('keep')))
ip = json.load(open(P('corpus/item_phrases.json')))
out['item_phrase_links'] = sum(len(v) for v in ip.values())
out['items_with_phrases'] = sum(1 for v in ip.values() if v)
cur = json.load(open(P('corpus/currents.json')))
out['currents'] = len(cur['communities'])
pm = json.load(open(P('corpus/phrase_map.json')))
out['phrase_map_phrases'] = len(pm['phrases'])

# Codebook v2 memberships (Jev answers)
cb = P('research/map-stability/codebook/v2/out/jev-v2c.json')
if os.path.exists(cb):
    s = json.load(open(cb))
    out['codebook_v2c_store_entries'] = len(s) if hasattr(s, '__len__') else None
cbd = json.load(open(P('research/map-stability/codebook/data.json')))
out['codebook_meta'] = {k: cbd['meta'].get(k) for k in ('items', 'dots', 'cost_total', 'calls_total')}
out['codebook_v2_head'] = cbd['ed']['v2']['head']

# Files sizes (MB) of what a release would carry
out['sizes_mb'] = {f: round(os.path.getsize(P(f)) / 1e6, 1) for f in (
    'corpus/items.jsonl', 'corpus/map.json', 'corpus/phrases.json', 'corpus/item_phrases.json',
    'corpus/currents.json', 'corpus/phrase_map.json', 'atlas/data.json')}

json.dump(out, open(os.path.join(os.path.dirname(__file__), 'stats.json'), 'w'), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False)[:6000])
