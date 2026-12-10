// The Preview tab's Markdown (src/preview.js mdNodes), without a browser: what each simple form comes out as, and that
// nothing in a text can come out as anything but the elements listed here.   node atlas-v4/checks/markdown.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const src = fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'src', 'preview.js'), 'utf8');
const code = src.slice(src.indexOf('const MD_URL'), src.indexOf('/* ---------- the files'));
if (/innerHTML|insertAdjacent|document\.write|outerHTML/.test(src)) throw new Error('preview.js writes HTML');
const E = (tag, attrs, ...kids) => { const n = kids.flat(9).filter((k) => k != null && k !== false); return { tagName: tag.toUpperCase(), attrs: Object.fromEntries(Object.entries(attrs || {}).filter(([k, v]) => k !== 'text' && v != null && v !== false)), childNodes: attrs && attrs.text != null ? [attrs.text] : n }; };
const { mdNodes } = new Function('E', code + '\nreturn { mdNodes };')(E);
const show = (n) => (typeof n === 'string' ? n : n.tagName.toLowerCase() + (n.attrs.href ? '<' + n.attrs.href + '>' : '') + '(' + n.childNodes.map(show).join('') + ')');
const md = (t) => mdNodes(t).map(show).join(' ');
let bad = 0, n = 0;
const is = (t, want) => { n++; const got = md(t); if (got !== want) { bad++; console.log('FAIL ' + JSON.stringify(t) + '\n  got  ' + got + '\n  want ' + want); } };
is('One *two* **three** `fo*u*r` and_a_name __bold__ _it_', 'p(One em(two) strong(three) code(fo*u*r) and_a_name strong(bold) em(it))');
is('# A\n## B\n### C #\ntext\nmore', 'h3(A) h3(B) h4(C) p(text more)');
is('- a\n- b\n  - c\n  - d\n\n- e', 'ul(li(a)li(bul(li(c)li(d)))li(e))');
is('1. a\n2. b\n\ntext', 'ol(li(a)li(b)) p(text)');
is('- [ ] do\n- [x] done', 'ul(li(☐ do)li(☑ done))');
is('> a\n> b\n\nc', 'blockquote(p(a b)) p(c)');
is('```js\nif (a < b) { **x** }\n```\nafter', 'pre(code(if (a < b) { **x** })) p(after)');
is('```\nnever closed <b>', 'pre(code(never closed <b>))');
is('| a | b |\n|---|---|\n| 1 | **2** |', 'div(table(thead(tr(th(a)th(b)))tbody(tr(td(1)td(strong(2))))))');
is('a\n\n---\n\nb', 'p(a) hr() p(b)');
is('[t](https://e.org/a_(b)?c=1) https://www.e.org/x. <https://e.org>', 'p(a<https://e.org/a_(b)?c=1>(t) a<https://www.e.org/x>(e.org/x). a<https://e.org>(https://e.org))');
// what must never be a link, an image or a tag
is('[t](javascript:alert(1)) [u](data:text/html,x) ![p](https://e.org/x.png)', 'p(span(t) span(u) a<https://e.org/x.png>(p))');
is('<script>alert(1)</script> <img src=x onerror=1>', 'p(<script>alert(1)</script> <img src=x onerror=1>)');
is('[<b>x</b>](https://e.org "t")', 'p(a<https://e.org>(<b>x</b>))');
is('a\\*b\\* 2 * 3 * 4 snake_case_name', 'p(a*b* 2 * 3 * 4 snake_case_name)');
is('', '');
// odd and hostile texts end, quickly, as these elements only
const OK = new Set('P H3 H4 H5 UL OL LI BLOCKQUOTE PRE CODE HR DIV TABLE THEAD TBODY TR TH TD A SPAN STRONG EM DEL BR'.split(' '));
const walk = (x) => { if (typeof x === 'string') return; if (!OK.has(x.tagName)) throw new Error('an element ' + x.tagName); for (const k of Object.keys(x.attrs)) if (!['href', 'target', 'rel', 'class', 'start', 'tabindex'].includes(k)) throw new Error('an attribute ' + k); if (x.attrs.href && !/^https?:\/\//i.test(x.attrs.href)) throw new Error('a link to ' + x.attrs.href); x.childNodes.forEach(walk); };
const hostile = ['*'.repeat(8000), '['.repeat(8000), '`'.repeat(7999), '> '.repeat(3000) + 'x', '- '.repeat(2000) + 'x', '**a '.repeat(3000), '[a]('.repeat(3000), '_a '.repeat(3000), '|'.repeat(3000) + '\n|---|\n', 'https://'.repeat(2000), Array.from({ length: 400 }, (_, i) => ' '.repeat(i % 60) + '- x' + i).join('\n'), '~~'.repeat(4000), 'word '.repeat(12000)];
for (const t of hostile) { n++; const t0 = Date.now(); mdNodes(t).forEach(walk); if (Date.now() - t0 > 1500) { bad++; console.log('SLOW ' + (Date.now() - t0) + ' ms: ' + t.slice(0, 20)); } }
console.log(`markdown: ${n - bad} of ${n} right`);
process.exit(bad ? 1 : 0);
