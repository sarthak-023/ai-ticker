"""Match model names across sources ('Claude Opus 5.5 (High)', 'OpenAI: GPT-6.3 Astra',
'kling-4.0-20261103') to our tickers. Rules only; anything unmatched is stored with ticker_id NULL
so a person can review it (model_aliases), and a confirmed row always wins over the rules."""
import re

VARIANT = re.compile(r"\s*\(([^)]*)\)\s*$")
DATE = re.compile(r"(?:^|[-\s,(])(?:20\d{2}-?(\d{2})-?(\d{2})|(\d{2})-(\d{2})-(\d{2})|(\d{4}))(?=$|[)\s,])")
NOISE = re.compile(r"(-|\s)(\d{8}|\d{4}-\d{2}-\d{2}|\d{4}|latest|exp|experimental|instruct|it|chat|"
                   r"beta|beta \d|bf16|fp8|fp4|nvfp4|gguf|awq)$")   # sizes (26b, a4b) are kept: they tell models apart


def split_variant(name):
    m = VARIANT.search(name)
    return (name[:m.start()], m.group(1)) if m else (name, "")


def snapshot(name):
    """MMDD of a dated snapshot ('-20260910', '(0309)', '-1017', '(26-02-10)'), or '' if undated."""
    m = None
    for m in DATE.finditer(name):
        pass
    if not m:
        return ""
    g = m.groups()
    return (g[0] + g[1]) if g[0] else (g[3] + g[4]) if g[2] else g[5]


def norm(name):
    name = split_variant(name)[0].strip().lower()
    name = re.sub(r"^[\w .-]+:\s+", "", name)            # 'openai: gpt-6.3 astra' -> 'gpt-6.3 astra'
    name = name.rsplit("/", 1)[-1]                         # 'qwen/qwen4-35b-a3b' -> 'qwen4-35b-a3b'
    for _ in range(5):
        name = NOISE.sub("", name)
    return re.sub(r"[^a-z0-9.]", "", name)


def build_index(pairs):
    """pairs of (ticker id, name) -> {norm: [(ticker id, snapshot)]}; OpenRouter ids first on ties."""
    idx = {}
    for tid, name in sorted(pairs, reverse=True):
        for raw in {name, tid.split(":", 1)[1]}:
            key = norm(raw)
            if key and tid not in [t for t, _ in idx.get(key, [])]:
                idx.setdefault(key, []).append((tid, snapshot(raw)))
    return idx


def index(con):
    return build_index([(t["id"], t["name"]) for t in con.execute("SELECT id, name FROM tickers WHERE kind = 'model'")])


def match(idx, alias):
    """Same normalized name, and never two different dated snapshots ('0910' vs '1017')."""
    snap = snapshot(split_variant(alias)[0]) or snapshot(alias)
    # exact snapshot first, then undated tickers; a different dated snapshot never matches
    for tid, s in sorted(idx.get(norm(alias), []), key=lambda c: (c[1] != snap, c[1] != "")):
        if not (snap and s and snap != s):
            return tid
    return None


def resolve(con, alias, source, idx):
    """Return the ticker id for this alias (or None), recording the outcome in model_aliases."""
    row = con.execute("SELECT ticker_id, confirmed FROM model_aliases WHERE alias=%s AND source=%s",
                      (alias, source)).fetchone()
    if row and row["confirmed"]:
        return row["ticker_id"]
    tid = match(idx, alias)
    con.execute("""INSERT INTO model_aliases (alias, source, ticker_id) VALUES (%s,%s,%s)
                   ON CONFLICT (alias, source) DO UPDATE SET ticker_id = excluded.ticker_id
                   WHERE NOT model_aliases.confirmed""", (alias, source, tid))
    return tid


def unmatched(con, source=None):
    q = "SELECT alias, source FROM model_aliases WHERE ticker_id IS NULL"
    return [dict(r) for r in con.execute(q + (" AND source=%s" if source else "") + " ORDER BY source, alias",
                                         (source,) if source else ())]
