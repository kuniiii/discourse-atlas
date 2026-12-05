/* slug.js: the address of a place's own page, /p/<slug>/ (INTENT-AND-PLAN 3.5). Pure (no DOM): the page uses it for
   "Copy link" and scripts/launch/build_pages.mjs for the pages themselves, so the two never disagree.
   A slug is the place's name in lowercase ASCII words joined by dashes ("voice-agents-speech-and-audio"), at most 60
   characters, cut at a dash. Regions first, then clusters, each by id; a slug already taken gets "-region" or
   "-place", then a number. Exports: SLUG (of, places). */
const SLUG = (() => {
  const of = (name) => {
    let s = String(name || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    if (s.length > 60) s = s.slice(0, 61).replace(/-[^-]*$/, '');
    return s || 'place';
  };
  /* every place's slug: Map 'r:ID' | 'c:ID' -> slug, and the reverse */
  function places(D) {
    const bySlug = new Map(), byKey = new Map();
    const add = (key, name, word) => {
      let s = of(name);
      if (bySlug.has(s)) s = s + '-' + word;
      for (let k = 2; bySlug.has(s); k++) s = s.replace(/-\d+$/, '') + '-' + k;
      bySlug.set(s, key); byKey.set(key, s);
    };
    for (const r of D.regions) add('r:' + r.id, r.name, 'region');
    for (const c of D.clusters) add('c:' + c.id, c.name, 'place');
    return { byKey, bySlug };
  }
  return { of, places };
})();
