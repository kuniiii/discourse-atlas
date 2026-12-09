"""Where the area lives, and its config (pipeline/DESIGN.md section 3).

The area is areas/<name>/: area.yaml (window, lenses, sources, ...), lexicon/, labels/ (the committed model and human
answers). Its name comes from --area NAME (or --area=NAME) on the command line, then the DAP_AREA environment
variable, then the default, ai-discourse. The --area argument is taken out of sys.argv, so a stage's own argument
parsing never sees it. area.local.yaml next to area.yaml (gitignored) is merged over it, key by key.

Outputs: every stage writes under out(), the area's output folder: DAP_OUT, else `outputs:` in area.yaml (a path from the
repository root), else runs/<name>/. The AI discourse area sets `outputs: corpus` (its committed files); any other area
writes under runs/ (gitignored) and never touches corpus/.
"""
import functools, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT = "ai-discourse"


def _take_area_arg(argv):
    for i, a in enumerate(argv[1:], 1):
        if a == "--area" and i + 1 < len(argv):
            name = argv[i + 1]; del argv[i:i + 2]; return name
        if a.startswith("--area="):
            del argv[i]; return a.split("=", 1)[1]
    return None


NAME = (_take_area_arg(sys.argv) or os.environ.get("DAP_AREA") or DEFAULT).strip()
# DAP_AREA_DIR: an area folder outside the repository (a private area); its outputs then need DAP_OUT
AREA = os.path.abspath(os.path.expanduser(os.environ["DAP_AREA_DIR"])) if os.environ.get("DAP_AREA_DIR") else os.path.join(ROOT, "areas", NAME)
LABELS = os.path.join(AREA, "labels")
LEXICON = os.path.join(AREA, "lexicon")
CONFIG = os.path.join(AREA, "area.yaml")
LOCAL = os.path.join(AREA, "area.local.yaml")


def rel(path):
    """A path relative to the repository root, for messages."""
    return os.path.relpath(path, ROOT)


def _merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(out[k], v) if isinstance(out.get(k), dict) and isinstance(v, dict) else v
    return out


@functools.cache
def config():
    """area.yaml with area.local.yaml merged over it."""
    import yaml
    if not os.path.exists(CONFIG):
        sys.exit(f"{rel(CONFIG)} is missing: the area '{NAME}' has no config (areas/ lists the areas; README: Another area)")
    cfg = yaml.safe_load(open(CONFIG)) or {}
    if os.path.exists(LOCAL):
        cfg = _merge(cfg, yaml.safe_load(open(LOCAL)) or {})
    return cfg


def user_agent(tool):
    """The User-Agent a fetcher sends: DAP_USER_AGENT, or fetch.user_agent in the area config, plus the tool's name.
    Refuses to go on without one: every request should say honestly who is asking."""
    ua = os.environ.get("DAP_USER_AGENT") or (config().get("fetch") or {}).get("user_agent")
    if not ua:
        sys.exit(f"fetch.user_agent is not set for the area '{NAME}': put an honest name with a way to reach you in "
                 f"{rel(LOCAL)} (fetch: {{user_agent: \"my-atlas/0.1 (+https://example.org/contact)\"}}) or DAP_USER_AGENT")
    return f"{ua} ({tool})"


@functools.cache
def out_dir():
    """The area's output folder (absolute): DAP_OUT, else area.yaml `outputs:`, else runs/<name>."""
    o = os.environ.get("DAP_OUT") or config().get("outputs") or os.path.join("runs", NAME)
    return o if os.path.isabs(o) else os.path.join(ROOT, o)


def out(*parts):
    """A path under the area's output folder."""
    return os.path.join(out_dir(), *parts)


def out_rel(*parts):
    """The same, relative to the repository root (for preflight.need and messages)."""
    return rel(out(*parts))


@functools.cache
def data_roots():
    """Where a shared data file (a path in area.yaml such as corpus/raw/hn) is looked for, in order: the area folder, the
    repository, then the other checkouts named by DAP_DATA_ROOT or area.local.yaml `data_root` (read only). A checkout
    that was not the one that fetched the data can read it from the one that was."""
    more = os.environ.get("DAP_DATA_ROOT") or config().get("data_root") or []
    more = more.split(os.pathsep) if isinstance(more, str) else list(more)
    return [AREA, ROOT] + [os.path.abspath(os.path.expanduser(m)) for m in more if m]


def find(path):
    """The first place `path` exists under data_roots() (an absolute or ~ path is taken as it is), or None."""
    path = os.path.expandvars(os.path.expanduser(str(path)))
    for r in data_roots():
        full = os.path.join(r, path)
        if os.path.exists(full):
            return full
    return None


def raw(*parts):
    """A path in the area's raw folder: answers as they were fetched (never committed, never fetched twice)."""
    return out("raw", *parts)
