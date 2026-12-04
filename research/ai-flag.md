# About AI: the flag and the clean-up (1 Dec 2026, evening)

Peter, inspecting the page "Corpus table": the "not about AI" filter showed many items that are about AI, and the
Bluesky posts in news did not seem to belong. Both were true. Numbers below come from
`scripts/corpus/ai_flag_eval.py` (`corpus/work/ai-flag-eval.json`) unless a line says otherwise.

## What the Bluesky posts were

135 posts from 29 accounts. They came from Peter's follow-list project in the social media agent: `fresh.py` there
collects fresh posts by the people on his lists, for his weekly replies, with no topic filter. The groups were five of his
8 crowds (Ink & Switch, Observable, tldraw, GitHub Next, a wider circle) and "What the crowds read", accounts those
people follow (Paul Frazee, Molly White, Dan Abramov, Gergely Orosz, xkcd and others). 13 were about AI by the word
rule. Peter's network and taste, not the field, and close to the line that keeps his own records out. All dropped.

## How wrong the word rule was

Three Sonnet checkers judged all 1,012 items the word rule called not about AI (title and the first 500 characters;
`corpus/work/ai-audit-2026-12-01.tsv`): 202 about AI, 695 not, 115 unsure. The misses were mostly short Hacker News
titles and names the word list does not know ("open models", "Qwen3.5", "LiteLLM", "Opus 5.5", "agents" alone, "A.I."
with dots). A longer word list caught only about half of the 202 (98 in a one-off run; 91 to 94 when re-run on other text fields) and added false hits ("ICE agents", "philosophy" matching a
model name; measured once, `corpus/work/ai-audit-rule-candidate.py`). A logistic regression on the map's embeddings,
trained on these labels with 5-fold cross-validation, scored 85% on G1 below in one run (86 to 88% under other set-ups), under the word rule (measured once
during the audit, on the embeddings before the clean-up).

## Jev, asked two ways

Gold sets: G1 = 292 items where two independent Opus passes agreed (the Jev trial, both sides of the word rule);
G2 = the checkers' 897 yes or no verdicts on the word rule's "not AI" items.

| Method | G1 accuracy | G1 precision / recall | G2 accuracy | G2 precision / recall |
| --- | ---: | ---: | ---: | ---: |
| Word rule | 89% | 94% / 93% | 77% | none / 0% (by design) |
| Jev, "How central is AI?" (trial question) | 96% | 99% / 96% | 82% | 61% / 84% |
| Jev, "Is this item about AI?" | 96% | 97% / 98% | 95% | 89% / 88% |
| Word rule or Jev (in use) | 93% | 93% / 99% | 95% | 89% / 88% |

The trial question presumes some AI: on hard cases it called GUI widgets, a smartring display and recyclable circuit
boards "AI is the main subject". The direct question fixed that. Asking it of all 7,038 items cost $0.1454
(3,462,859 input tokens, jev-1.14.0; answers cached by id in `corpus/work/jev-about-ai.json`, so rebuilds never
re-ask). Over all items the two methods agreed on 6,470: both AI 5,683, neither 787; the word rule alone said AI for
343, Jev alone for 225. (2 Dec 2026: 3 answers were added and the podcast answers moved with their episodes; the cache
then held 3,464,367 tokens, $0.1455. The agreement counts above stay those of 1 Dec. A recount pairs the 1 Dec word
flags with Jev's answers by item id, and podcast ids P54 to P60 moved, so it would pair different episodes. Later that
day the review fixes asked Jev about 15 changed texts: 3,471,580 tokens, $0.1458; see `research/spoken.md`.)

**The call: about AI = word rule or Jev.** Where Jev alone said "not AI" against the word rule, a read of 36 such
items found it right about half the time (it sees only the first 600 characters, so an LLM described later in an
abstract is missed); on G1 the combined rule misses 2 of 252 AI items and lets 18 of 40 others through. It favours
keeping items, which suits a rule that also decides what leaves. Every item says who called it: `ai_by` is
"word rule and Jev", "word rule", "Jev", "event" (every AI Engineer talk) or empty; `jev_p` keeps Jev's probability
and `ai_word` the word rule's answer.

## The clean-up

News, YC companies and the venues other than UIST are meant to hold AI items. In those, items that neither the word
rule nor Jev calls about AI left: 173 Hacker News stories, 151 YC companies, 30 papers (CHI 12, PACM HCI 8, DIS 4,
arXiv 4, C&C 2) and 11 newsletter posts, 365 in all. Of those 365, the checkers had said not AI for 296, unsure for
55 and AI for 14. UIST and the design conferences stay whole by design; podcasts were already only AI episodes.
With the 135 Bluesky posts, 500 items left; they are kept in full in `corpus/work/dropped-not-ai.jsonl`, and the
corpus before the clean-up is in `corpus/work/items.before-ai-clean.jsonl`. Item ids did not change.

The corpus went from 7,038 to 6,538 items. Map regions and clusters were rebuilt (still 14 and 64), currents went
from 47 to 45, and both were named again by a model (`corpus/README.md` has the new numbers).

## After automatic chapters left (2 Dec 2026)

YouTube's automatic chapters left the talk and podcast text (`research/spoken.md`, "Automatic chapters left"). The
word rule had read them: 17 design talks (Config 15, Hatch 2) were about AI only because of words in those chapters,
and Jev said no to all 17. They are now not about AI: design talks about AI are 84 of 200 (Config 70 of 177, Hatch 14
of 23). One Dive Club episode lost its AI flag the same way, so 446 episodes count as AI (was 447). Over the corpus,
`ai_by` reads: word rule and Jev 12,083, word rule only 756, Jev only 2,467, event 1,339, not about AI 322 (UIST 206,
design talks 116). G1 holds no design talks, and G2 holds the items the word rule called not AI on 1 Dec, which
did not include these 17, so the table above is unchanged (`corpus/work/ai-flag-eval.json`, rerun on 2 Dec).

