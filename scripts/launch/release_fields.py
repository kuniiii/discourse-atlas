"""The field list of the data release atlas-data-v1: one place that says what each file and column is, where it came
from and whose rights it carries. build_release.py writes from it, release_scan.py checks against it, and
build_data_page.py prints it. The licences were chosen on 5 Dec 2026 (LICENCE: data CC BY-NC 4.0, code Apache 2.0; first proposed: CC BY 4.0 and MIT); the options
that were weighed stay in LICENCE_OPTIONS.
"""

RELEASE = "atlas-data-v1"

# Who made it and how to reach them: the Method page, CREDITS.md and the repo README say the same.
MAKER = "Made by Peter Kun and his agent buddies."
CONTACT = "peter@peterkun.com"
AFFILIATION = "No affiliation with any source."
# Where things live: the maker's own site, the live map and the code. Pages take these from here, never typed twice.
MAKER_URL = "https://peterkun.com"
SITE = "https://discourse-atlas.peterkun.com"
REPO = "https://github.com/kuniiii/discourse-atlas"
# The chosen licences (id, name, url, one plain sentence). They cover what this project made; third-party fields keep theirs.
LICENCE = {
    "data": {"id": "CC-BY-NC-4.0", "name": "Creative Commons Attribution-NonCommercial 4.0", "url": "https://creativecommons.org/licenses/by-nc/4.0/",
             "plain": "You may copy, change and share the data for any non-commercial purpose, as long as you credit the Discourse Atlas, "
                      "link the licence and say what you changed. Commercial use needs the maker's permission."},
    "code": {"id": "Apache-2.0", "name": "Apache 2.0", "url": "https://www.apache.org/licenses/LICENSE-2.0",
             "plain": "You may use, copy, change and sell the code, as long as the licence and the NOTICE file stay with it and changed "
                      "files say so. Contributors also grant a licence to any patent their contribution covers."},
}

# Rights classes. Every column names exactly one.
RIGHTS = {
    "project": "Made by this project's code. Licence: CC BY-NC 4.0.",
    "project-model": "Written by a model (Claude, Anthropic) for this project, tagged as a model's. Licence as 'project'.",
    "jev-model": "A decision by a model (Jev 1.14.0, TypeSafe). TypeSafe assigns its output to the customer (MCA 4.2). "
                 "Only the decision ships, no probabilities.",
    "arxiv-cc0": "arXiv metadata, CC0 1.0 (arXiv's licence for descriptive metadata). Not endorsed by arXiv.",
    "facts": "Identifiers, dates, links and categories as the source lists them: facts, not licensed by this project.",
    "title": "The title as its source published it. Short titles; rights stay with their owners.",
    "hn": "Hacker News points: a snapshot at fetch time, via Algolia's HN Search. Not affiliated with Y Combinator.",
    "s2": "Semantic Scholar data (citation counts), under Semantic Scholar's terms (CC BY-NC or ODC-BY), "
          "not this project's licence. Attribution to Semantic Scholar is required.",
}

# file -> (what one row is, [(column, type, rights, description)])
FILES = {
    "works.csv": ("one work on the map (a paper, preprint, talk, story, company or episode)", [
        ("id", "string", "project", "Row id in this release (T talk, R venue paper, A arXiv, H Hacker News, Y YC, P podcast). "
                                    "Ids hold within one release only: join across releases on `key`."),
        ("key", "string", "facts", "Stable source key: arxiv:ID, doi:DOI, hn:ITEM, yt:VIDEO, yc:SLUG, rss:SHOW#GUID."),
        ("lens", "string", "project", "Source group: talks, research, news, yc, podcasts."),
        ("stream", "string", "project", "Finer source group: talks, venue, arxiv, news, yc, podcasts."),
        ("source", "string", "facts", "The event, venue, show, batch or site the work comes from."),
        ("month", "string", "facts", "Month published, YYYY-MM."),
        ("date", "string", "facts", "Date published as precise as the source gives it."),
        ("title", "string", "title", "Title. YC rows carry the company name only."),
        ("url", "string", "facts", "Link to the work at its source (arXiv abstract page, DOI, HN item, YouTube video, YC page, episode)."),
        ("ext_url", "string", "facts", "The linked page of an HN story, or a YC company's website."),
        ("twin", "string", "project", "The id of the same paper's other version (a venue paper and its arXiv preprint)."),
        ("yc_batch", "string", "facts", "YC batch."),
        ("yc_status", "string", "facts", "YC status (Active, Acquired, Inactive, Public)."),
        ("yc_tags", "string", "facts", "YC directory tags, separated by ' | '."),
        ("x", "number", "project", "Map position, 0 to 1. Near means similar text; the axes mean nothing."),
        ("y", "number", "project", "Map position, 0 to 1."),
        ("region", "integer", "project", "Region id (groups.csv, level region). Found by code."),
        ("cluster", "integer", "project", "Cluster id (groups.csv, level cluster). Found by code."),
        ("in_fit", "boolean", "project", "True if the work was in the set the map was fitted on; the rest were placed onto it."),
        ("pool_weight", "number", "project", "Weight in pooled shares (arXiv and HN are capped, so each of their works counts less than 1)."),
        ("ai", "boolean", "project", "About AI, by the rule in ai_by."),
        ("ai_by", "string", "jev-model", "Who decided the about-AI flag: 'word rule', 'Jev' (a model), 'word rule and Jev', 'event' (an AI conference)."),
        ("ai_why", "string", "project", "The matched words or rule, separated by ' | '."),
    ]),
    "signals.csv": ("one outside signal for one work, with the date it was read", [
        ("id", "string", "project", "Work id (works.csv)."),
        ("key", "string", "facts", "Stable source key."),
        ("signal", "string", "project", "hn_points or cites."),
        ("value", "integer", "hn", "The count. hn_points: Hacker News points. cites: citation count (rights: s2)."),
        ("as_of", "string", "project", "The day the source was read (UTC), or empty when the fetch did not record it."),
    ]),
    "arxiv_abstracts.csv": ("the abstract of one arXiv preprint", [
        ("id", "string", "project", "Work id (works.csv)."),
        ("arxiv_id", "string", "arxiv-cc0", "arXiv identifier."),
        ("abstract", "string", "arxiv-cc0", "The abstract as arXiv lists it. The only long text in the release."),
    ]),
    "groups.csv": ("one region or cluster of the map", [
        ("level", "string", "project", "region or cluster."),
        ("id", "integer", "project", "Group id within its level."),
        ("code", "string", "project", "Short code (region 1 holds clusters 1a, 1b, ...)."),
        ("parent", "integer", "project", "For a cluster: its region id."),
        ("n", "integer", "project", "Works in the group, both versions of a twin counted."),
        ("works", "integer", "project", "Works in the group, a twin counted once."),
        ("talks", "integer", "project", "Works from talks."),
        ("research", "integer", "project", "Works from research (venues and arXiv)."),
        ("news", "integer", "project", "Works from Hacker News."),
        ("yc", "integer", "project", "YC companies."),
        ("podcasts", "integer", "project", "Podcast episodes."),
        ("label_by_code", "string", "project", "The group's top phrases by code, separated by ' | '."),
        ("name_by_model", "string", "project-model", "The group's name, written by a model (Claude)."),
        ("line_by_model", "string", "project-model", "One line on the group, written by a model (Claude)."),
    ]),
    "phrases.csv": ("one phrase kept for the map", [
        ("phrase", "string", "project", "Phrase key (lower case, singular)."),
        ("display", "string", "project", "The phrase as shown."),
        ("type", "string", "project-model", "topic, product, method or org: typed by a model (Claude), reviewed in batches."),
        ("head_parent", "string", "project", "The broader phrase it was merged under by its head word, if any."),
        ("mod_parent", "string", "project", "The broader phrase it was merged under by its modifier, if any."),
        ("works", "integer", "project", "Works that carry the phrase (weighted counting is in phrase_counts.csv)."),
    ]),
    "phrase_counts.csv": ("works carrying one phrase in one source group and half-year", [
        ("phrase", "string", "project", "Phrase key."),
        ("lens", "string", "project", "Source group."),
        ("period", "string", "project", "Half-year, e.g. 2025-H1."),
        ("works", "integer", "project", "Works."),
    ]),
    "work_phrases.csv": ("one phrase found in one work", [
        ("id", "string", "project", "Work id."),
        ("phrase", "string", "project", "Phrase key (phrases.csv)."),
    ]),
    "phrase_positions.csv": ("where one phrase sits on the phrase map", [
        ("phrase", "string", "project", "Phrase key."),
        ("x", "number", "project", "Position, 0 to 1 (the mean of the works that carry it, laid out again)."),
        ("y", "number", "project", "Position, 0 to 1."),
    ]),
    "currents.csv": ("one current: phrases that keep turning up together", [
        ("id", "integer", "project", "Current id."),
        ("works", "integer", "project", "Works that carry at least one of its phrases."),
        ("stability", "number", "project", "Share of 30 runs that agree on its core (0 to 1)."),
        ("label_by_code", "string", "project", "Its top phrases by code, separated by ' | '."),
        ("name_by_model", "string", "project-model", "Its name, written by a model (Claude)."),
        ("line_by_model", "string", "project-model", "One line on it, written by a model (Claude)."),
    ]),
    "current_phrases.csv": ("one phrase of one current", [
        ("current", "integer", "project", "Current id."),
        ("phrase", "string", "project", "Phrase key."),
        ("core", "boolean", "project", "True if the phrase is in the current's stable core."),
    ]),
    "neighbours.csv": ("one of the 8 nearest works to a work, by text", [
        ("id", "string", "project", "Work id."),
        ("rank", "integer", "project", "1 is nearest."),
        ("neighbour", "string", "project", "The neighbour's work id."),
    ]),
    "counts.csv": ("works per source row and year", [
        ("row", "string", "project", "Source row, e.g. 'research|CHI|main'."),
        ("works", "integer", "project", "Works kept."),
        ("ai", "integer", "project", "Of those, about AI."),
        ("y2025", "integer", "project", "Works from 2025."),
        ("y2026", "integer", "project", "Works from 2026 (to 30 Nov)."),
    ]),
}

# Signals are per row: cites carry Semantic Scholar's rights, points carry HN's.
SIGNAL_RIGHTS = {"hn_points": "hn", "cites": "s2"}

# Fields of corpus/items.jsonl that never leave the project, and why (research/release-plan.md section 2b).
LEFT_OUT = {
    "text": "Long text: venue abstracts (mixed licences), talk descriptions (the channels'), podcast notes (the shows'), "
            "YC descriptions (YC's). Only arXiv abstracts ship, in arxiv_abstracts.csv.",
    "raw_title": "Carries speaker names and points.",
    "speakers": "Personal data not needed to check the map.",
    "org": "Goes with speakers.",
    "views": "YouTube view counts, scraped; YouTube's terms bar keeping them.",
    "duration": "Scraped from YouTube and feeds.",
    "one_liner": "YC's company copy (default out; the maker's call).",
    "points": "Podcast key points: the shows' text.",
    "chapters": "Talk and podcast chapters: the owners' text.",
    "core_points": "Podcast key points.",
    "jev_p": "Jev probability: only the decision ships (TypeSafe MCA 2.3(b)).",
    "theme_old": "From an older page, not this project's method.",
    "currents_old": "From an older page, not this project's method.",
    "transcript_url": "Links into the shows' own transcripts; the episode link stands in.",
    "team_size": "Not needed to check the map.",
}

# Long-text rule for the scan: any value longer than this is an error, except in these columns.
LONG = 300
LONG_OK = {("arxiv_abstracts.csv", "abstract")}

LICENCE_OPTIONS = {
    "data": [
        {"id": "CC-BY-4.0", "name": "Creative Commons Attribution 4.0", "url": "https://creativecommons.org/licenses/by/4.0/",
         "recommended": False,
         "gives": "Anyone may copy, change and use it, also commercially, if they credit the atlas.",
         "for": "Gets the atlas credited. Its section 4 covers EU database rights by name (the maker is in Denmark). Well known on HN.",
         "against": "A credit duty on people who remix it; it does not cover the third-party fields, so the field-level rights still matter."},
        {"id": "CC0-1.0", "name": "CC0 1.0 (public domain dedication)", "url": "https://creativecommons.org/publicdomain/zero/1.0/",
         "recommended": False,
         "gives": "No conditions at all.",
         "for": "The same as arXiv's metadata; no question about mixing; the simplest for researchers.",
         "against": "No credit asked, so copies need not name the atlas."},
        {"id": "ODC-BY-1.0", "name": "Open Data Commons Attribution 1.0", "url": "https://opendatacommons.org/licenses/by/1-0/",
         "recommended": False,
         "gives": "Credit required, written for databases.",
         "for": "Semantic Scholar uses it for some data; a database licence by design.",
         "against": "Less known to the HN, X and LinkedIn audience than CC BY; CC BY 4.0 already covers database rights."},
        {"id": "CC-BY-NC-4.0", "name": "Creative Commons Attribution-NonCommercial 4.0", "url": "https://creativecommons.org/licenses/by-nc/4.0/",
         "recommended": True,   # chosen by the maker, 5 Dec 2026
         "gives": "Credit required, no commercial use.",
         "for": "Would sit easy with the strictest reading of Semantic Scholar's terms.",
         "against": "Blocks the startup readers the atlas is for, and the citation counts can be held apart in signals.csv instead."},
    ],
    "code": [
        {"id": "MIT", "name": "MIT", "url": "https://opensource.org/license/mit", "recommended": False,
         "gives": "Use, copy, change, sell; keep the notice.",
         "for": "The plain default on HN; nothing to explain; fits a portfolio piece.",
         "against": "No patent grant (none is at stake here)."},
        {"id": "Apache-2.0", "name": "Apache 2.0", "url": "https://www.apache.org/licenses/LICENSE-2.0", "recommended": True,   # chosen by the maker, 5 Dec 2026
         "gives": "Like MIT, plus an explicit patent grant and a NOTICE file.",
         "for": "Liked by companies' legal teams.",
         "against": "Longer; a NOTICE file to keep; more than this code needs."},
        {"id": "AGPL-3.0", "name": "GNU AGPL 3.0", "url": "https://www.gnu.org/licenses/agpl-3.0.html", "recommended": False,
         "gives": "Changes, also on a hosted copy, must be shared under the same licence.",
         "for": "Stops a closed hosted clone.",
         "against": "Puts off the builders the atlas is for; little to protect in a static site."},
    ],
}
