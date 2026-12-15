#!/usr/bin/env python3
"""Plan script for the ai-ticker phasedoc.

Owns the task tree in SQLite. Seeds from TASKS.md, renders BUILDPLAN.md (the mirror)
on every state change. Nobody ticks a leaf by assertion: `tick` runs the leaf's check
from the repository root and marks it done only if the check exits 0. `human` leaves
are approved by a person with `approve`.

Copied from the tokenwise plan script (maths-ai, orbital-foundry, agent-harness lineage); host runner.
The guard tables are kept so the shared cockpit reads this database unchanged.
"""
import argparse
import datetime as dt
import json
import os
import re
import secrets
import sqlite3
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = Path(os.environ.get("PHASEDOC_DB", HERE / "tasks.db"))
SOURCE = Path(os.environ.get("PHASEDOC_SOURCE", HERE / "TASKS.md"))
MIRROR = Path(os.environ.get("PHASEDOC_MIRROR", HERE / "BUILDPLAN.md"))
EXPLAINERS = Path(os.environ.get("PHASEDOC_EXPLAINERS", HERE / "explainers.json"))
TITLE = os.environ.get("PHASEDOC_TITLE", "ai-ticker")
ROOT = Path(os.environ.get("PHASEDOC_ROOT", HERE.parent))
ACTOR = os.environ.get("PHASEDOC_ACTOR") or os.environ.get("USER") or "unknown"
# Ledger mode (off unless PHASEDOC_LEDGER is set): for arcs with more than one person. Every state change is one
# JSON line appended to the ledger (a text file in git, so two people's changes merge line by line); tasks.db
# becomes a cache rebuilt from TASKS.md + the ledger on every command. Adds leaves that record owner and origin,
# tracks and stages added mid-arc, `cancel`, and spike leaves that spawn new work (`add --from`).
LEDGER = Path(os.environ["PHASEDOC_LEDGER"]) if os.environ.get("PHASEDOC_LEDGER") else None
PREFIX = os.environ.get("PHASEDOC_ID_PREFIX", "P")

ID_RE = re.compile(rf"^{re.escape(PREFIX)}\d+(\.\d+){{0,2}}$")
COMPONENT_RE = re.compile(r"^[a-z]+$")
STATUSES = ("open", "partial", "done") + (("cancelled",) if LEDGER else ())

SCHEMA = """
CREATE TABLE tasks (
  id         TEXT PRIMARY KEY,
  parent     TEXT NOT NULL DEFAULT '',
  title      TEXT NOT NULL,
  acceptance TEXT NOT NULL DEFAULT '',
  "check"    TEXT NOT NULL DEFAULT '',
  component  TEXT NOT NULL DEFAULT '',
  status     TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','partial','done')),
  updated_at TEXT NOT NULL,
  note       TEXT NOT NULL DEFAULT ''
);
CREATE TABLE events (
  seq     INTEGER PRIMARY KEY AUTOINCREMENT,
  ts      TEXT NOT NULL,
  actor   TEXT NOT NULL,
  verb    TEXT NOT NULL,
  task_id TEXT NOT NULL DEFAULT '',
  detail  TEXT NOT NULL DEFAULT ''
);
"""

# Ledger mode: tasks also carry a stable uid (events refer to it, so a renumbered task keeps its history), an owner,
# an origin (seed, audit, spike <id>, idea, review ...) and when it was added; notes also go to a notes table.
LEDGER_SCHEMA = SCHEMA.replace("CHECK (status IN ('open','partial','done'))",
                               "CHECK (status IN ('open','partial','done','cancelled'))").replace(
    "  note       TEXT NOT NULL DEFAULT ''\n);",
    "  note       TEXT NOT NULL DEFAULT '',\n  uid TEXT NOT NULL DEFAULT '', owner TEXT NOT NULL DEFAULT '',\n"
    "  origin TEXT NOT NULL DEFAULT '', added_at TEXT NOT NULL DEFAULT ''\n);") + \
    "CREATE TABLE notes (task_id TEXT NOT NULL, ts TEXT NOT NULL, text TEXT NOT NULL);\n"
assert "cancelled" in LEDGER_SCHEMA and "uid TEXT" in LEDGER_SCHEMA

# Harness state alongside the plan: who holds which leaf, work handed in for verification
# (a submission is a verification job: pending -> running -> passed | failed |
# awaiting_approval -> approved), leaves locked by the loop guard, per-database settings, agent
# runs, and the OpenTelemetry spans of those runs (the local trace store, see harness/tracing.py).
# PRIMARY KEY on claims.task_id is what makes a second claim on the same leaf impossible.
# The events table is the audit trail: rows can be added, never changed or removed.
GUARDS = """
CREATE TABLE IF NOT EXISTS claims (
  task_id TEXT PRIMARY KEY REFERENCES tasks(id),
  agent   TEXT NOT NULL,
  ts      TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS submissions (
  seq     INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT NOT NULL REFERENCES tasks(id),
  agent   TEXT NOT NULL,
  ts      TEXT NOT NULL,
  summary TEXT NOT NULL DEFAULT '',
  state   TEXT NOT NULL DEFAULT 'pending'
);
CREATE TABLE IF NOT EXISTS locks (
  seq        INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id    TEXT NOT NULL REFERENCES tasks(id),
  ts         TEXT NOT NULL,
  reason     TEXT NOT NULL,
  cleared_at TEXT,
  cleared_by TEXT
);
CREATE TABLE IF NOT EXISTS meta (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
  run_id      TEXT PRIMARY KEY,
  agent       TEXT NOT NULL,
  task_id     TEXT NOT NULL DEFAULT '',
  trace_id    TEXT NOT NULL,
  started_at  TEXT NOT NULL,
  ended_at    TEXT,
  exit_status INTEGER,
  cost_usd    REAL,
  summary     TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS spans (
  trace_id  TEXT NOT NULL,
  span_id   TEXT NOT NULL,
  parent_id TEXT NOT NULL DEFAULT '',
  name      TEXT NOT NULL,
  service   TEXT NOT NULL DEFAULT '',
  start_ns  INTEGER NOT NULL,
  end_ns    INTEGER NOT NULL,
  status    TEXT NOT NULL DEFAULT '',
  attrs     TEXT NOT NULL DEFAULT '{}',
  PRIMARY KEY (trace_id, span_id)
);
CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events
  BEGIN SELECT RAISE(ABORT, 'events is append-only'); END;
CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events
  BEGIN SELECT RAISE(ABORT, 'events is append-only'); END;
"""


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def die(msg):
    sys.exit(f"plan: {msg}")


# Columns added to submissions after it first shipped; added in place on older databases.
JOB_COLUMNS = {"workspace": "TEXT NOT NULL DEFAULT ''", "started_at": "TEXT", "finished_at": "TEXT",
               "exit_code": "INTEGER", "output": "TEXT NOT NULL DEFAULT ''", "run_id": "TEXT NOT NULL DEFAULT ''"}


def ensure_schema(con):
    con.executescript(GUARDS)
    have = {r[1] for r in con.execute("PRAGMA table_info(submissions)")}
    for col, decl in JOB_COLUMNS.items():
        if col not in have:
            con.execute(f"ALTER TABLE submissions ADD COLUMN {col} {decl}")
    con.commit()


def connect():
    if LEDGER:
        return rebuild()
    if not DB.exists():
        die(f"no database at {DB}; run `plan.py init` first")
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    ensure_schema(con)
    return con


def get_meta(con, key, default=""):
    row = con.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def task_flags(con):
    """{task_id: label} for leaves in flight: 'verifying', 'awaiting approval' or 'locked'.
    Display only; tasks.status remains the single record of done."""
    flags = {}
    for tid, state in con.execute("SELECT task_id, state FROM submissions WHERE state IN "
                                  "('pending','running','awaiting_approval') ORDER BY seq"):
        flags[tid] = "awaiting approval" if state == "awaiting_approval" else "verifying"
    for (tid,) in con.execute("SELECT task_id FROM locks WHERE cleared_at IS NULL"):
        flags[tid] = "locked"
    return flags


def log(con, verb, task_id="", detail="", actor=None, ts=None):
    con.execute("INSERT INTO events (ts, actor, verb, task_id, detail) VALUES (?,?,?,?,?)",
                (ts or now(), actor or ACTOR, verb, task_id, detail))


def natkey(task_id):
    """Natural order: T2 before T10, T1.2 before T1.10 (text order puts T10 between T1 and T2)."""
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", task_id) if x]


# ---------- seeding from TASKS.md ----------

def strip_ticks(cell):
    cell = cell.strip()
    return cell[1:-1].strip() if len(cell) > 1 and cell[0] == cell[-1] == "`" else cell


def parse_source(text):
    """Return (rows, explainers). Phases: '## P0 — Title'; stages: '### P0.1 Title — `key`';
    leaves: table rows '| P0.1.1 | title | acceptance | `check` |'. A check is a shell command
    run from the repository root, or the literal `human`; it may not contain '|'."""
    rows, explainers = [], {}
    P = re.escape(PREFIX)
    phase = stage = None
    stage_component = ""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(rf"^## ({P}\d+) — (.+)$", line)
        if m:
            phase, stage = m.group(1), None
            rows.append(dict(id=phase, parent="", title=m.group(2).strip(), acceptance="", check="",
                             component=""))
            continue
        m = re.match(r"^\*\*In plain language:\*\*\s*(.*)$", line)
        if m and phase:
            para = [m.group(1)]
            for nxt in lines[i + 1:]:
                if not nxt.strip():
                    break
                para.append(nxt.strip())
            text = " ".join(para).strip()
            explainers[phase] = text[:1].upper() + text[1:]
            continue
        m = re.match(rf"^### ({P}\d+\.\d+) (.+?) — `([^`]+)`\s*$", line)
        if m:
            stage, stage_component = m.group(1), m.group(3)
            rows.append(dict(id=stage, parent=phase, title=m.group(2).strip(), acceptance="",
                             check="", component=stage_component))
            continue
        if LEDGER and re.match(rf"^\|\s*{P}\d+\.\d+\.\d+\s*\|", line):
            # | id | title | owner | origin | acceptance | `check` |  (cells may not contain '|')
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) != 6:
                die(f"leaf row needs 6 cells (id, title, owner, origin, acceptance, check): {line}")
            rows.append(dict(id=cells[0], parent=stage, title=cells[1], owner=cells[2], origin=cells[3],
                             acceptance=cells[4], check=strip_ticks(cells[5]), component=stage_component))
            continue
        m = re.match(rf"^\|\s*({P}\d+\.\d+\.\d+)\s*\|(.+?)\|(.+)\|([^|]*)\|\s*$", line)
        if m:
            rows.append(dict(id=m.group(1), parent=stage, title=m.group(2).strip(),
                             acceptance=m.group(3).strip(), check=strip_ticks(m.group(4)),
                             component=stage_component))
    return rows, explainers


def validate(rows):
    errors, ids = [], set()
    children = {}
    for r in rows:
        if not ID_RE.match(r["id"]):
            errors.append(f"{r['id']}: id does not match {PREFIX}<n>[.<n>[.<n>]]")
        if r["id"] in ids:
            errors.append(f"{r['id']}: duplicate id")
        if r["parent"] is None:
            errors.append(f"{r['id']}: unknown parent (row appears before any phase or stage heading)")
            r["parent"] = ""
        elif r["parent"] and r["parent"] not in ids:
            errors.append(f"{r['id']}: unknown or later-declared parent {r['parent']!r}")
        if r["parent"] and not r["id"].startswith(r["parent"] + "."):
            errors.append(f"{r['id']}: id is not under parent {r['parent']}")
        ids.add(r["id"])
        children.setdefault(r["parent"], []).append(r["id"])
        is_leaf = r["id"].count(".") == 2
        if is_leaf and not r["acceptance"]:
            errors.append(f"{r['id']}: leaf has no acceptance test")
        if is_leaf and not r.get("check"):
            errors.append(f"{r['id']}: leaf has no check (a command, or `human`)")
        if not is_leaf and r["acceptance"]:
            errors.append(f"{r['id']}: parent rows must leave acceptance empty")
        if not is_leaf and r.get("check"):
            errors.append(f"{r['id']}: parent rows must leave check empty")
        if r["component"] and not COMPONENT_RE.match(r["component"]):
            errors.append(f"{r['id']}: component {r['component']!r} must be lowercase letters only")
        if is_leaf and not r["component"]:
            errors.append(f"{r['id']}: leaf has no component")
    return errors


CHECK_RUNNERS = ("host",)


def source_settings(source):
    """Per-database settings declared in the task list:
      'Check runner: host'     checks run as shell commands from the repository root (default)
      'Check runner: sandbox'  checks run in the verify sandbox against a snapshot at /work
      'Checks dir: <path>'     harness-owned check scripts, mounted read-only at /checks
                               (relative to the task list's folder)"""
    settings = {"check_runner": "host"}
    for line in Path(source).read_text().splitlines():
        m = re.match(r"^Check runner:\s*(\S+)\s*$", line)
        if m:
            if m.group(1) not in CHECK_RUNNERS:
                die(f"unknown check runner {m.group(1)!r}; use one of {', '.join(CHECK_RUNNERS)}")
            settings["check_runner"] = m.group(1)
        m = re.match(r"^Seeded:\s*(\d{4}-\d{2}-\d{2})\s*$", line)
        if m:
            settings["seeded"] = m.group(1)
        m = re.match(r"^Checks dir:\s*(\S+)\s*$", line)
        if m:
            settings["checks_dir"] = str((Path(source).resolve().parent / m.group(1)).resolve())
    return settings


def cmd_init(args):
    if LEDGER:
        LEDGER.touch()
        con = rebuild()
        _, explainers = parse_source(SOURCE.read_text())
        EXPLAINERS.write_text(json.dumps(explainers, indent=2) + "\n")
        write_mirror(con)
        c = leaf_counts(con)
        print(f"ledger mode: rebuilt {DB.name} from {SOURCE.name} + {LEDGER.name} ({c['done'] + c['partial'] + c['open']} leaves)")
        return
    if DB.exists() and not args.force:
        die(f"{DB} exists; pass --force to re-seed (this discards all state)")
    rows, explainers = parse_source(SOURCE.read_text())
    if not rows:
        die(f"no tasks parsed from {SOURCE}")
    errors = validate(rows)
    if errors:
        die("seed rejected:\n  " + "\n  ".join(errors))
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    ensure_schema(con)
    con.executemany("INSERT INTO meta (key, value) VALUES (?,?)", source_settings(SOURCE).items())
    ts = now()
    con.executemany(
        'INSERT INTO tasks (id, parent, title, acceptance, "check", component, updated_at) VALUES (?,?,?,?,?,?,?)',
        [(r["id"], r["parent"], r["title"], r["acceptance"], r["check"], r["component"], ts) for r in rows])
    leaves = sum(1 for r in rows if r["id"].count(".") == 2)
    log(con, "init", detail=f"seeded {len(rows)} rows ({leaves} leaves) from {SOURCE.name}")
    con.commit()
    EXPLAINERS.write_text(json.dumps(explainers, indent=2) + "\n")
    write_mirror(con)
    print(f"seeded {len(rows)} rows ({leaves} leaves) into {DB}")


# ---------- ledger mode ----------

def ledger_events():
    """Ledger lines in a fixed order (time, actor, content), so every clone rebuilds the same state after a merge."""
    if not LEDGER.exists():
        return []
    out = []
    for n, raw in enumerate(LEDGER.read_text().splitlines(), 1):
        if raw.strip():
            try:
                out.append(json.loads(raw))
            except json.JSONDecodeError as e:
                die(f"{LEDGER.name} line {n} is not JSON ({e}); fix the merge by hand")
    return sorted(out, key=lambda e: (e["ts"], e["actor"], json.dumps(e, sort_keys=True)))


def next_child(con, parent):
    kids = [r[0] for r in con.execute("SELECT id FROM tasks WHERE parent=?", (parent,))]
    nums = [int(k.rsplit(".", 1)[-1].removeprefix(PREFIX)) for k in kids]
    n = max(nums, default=0 if parent else -1) + 1
    return f"{parent}.{n}" if parent else f"{PREFIX}{n}"


def add_note(con, task_id, ts, actor, text):
    con.execute("INSERT INTO notes (task_id, ts, text) VALUES (?,?,?)", (task_id, ts, f"{actor}: {text}"))
    row = con.execute("SELECT note FROM tasks WHERE id=?", (task_id,)).fetchone()
    con.execute("UPDATE tasks SET note=? WHERE id=?", (f"{row[0]}\n[{ts[:10]} {actor}] {text}".strip(), task_id))


def apply_event(con, e):
    verb, ts, actor = e["verb"], e["ts"], e["actor"]

    def by_uid(uid):
        r = con.execute("SELECT * FROM tasks WHERE uid=?", (uid,)).fetchone()
        if not r:
            die(f"ledger: {verb} at {ts} by {actor} refers to unknown task uid {uid}")
        return r

    if verb == "add":
        parent = by_uid(e["parent_uid"])["id"] if e["parent_uid"] else ""
        tid = e["id"]
        clash = con.execute("SELECT 1 FROM tasks WHERE id=?", (tid,)).fetchone()
        if clash or tid.rpartition(".")[0] != parent:      # two people added the same id: the later one moves
            tid = next_child(con, parent)
        con.execute('INSERT INTO tasks (id, parent, title, acceptance, "check", component, updated_at, uid, owner, '
                    "origin, added_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (tid, parent, e["title"], e.get("acceptance", ""), e.get("check", ""), e["component"], ts,
                     e["uid"], e["owner"], e["origin"], ts))
        if tid != e["id"]:
            add_note(con, tid, ts, "plan", f"renumbered from {e['id']} (id already taken after a merge)")
        log(con, "add", tid, e["title"], actor, ts)
        return
    task = by_uid(e["uid"])
    status = {"tick": "done", "approve": "done", "part": "partial", "cancel": "cancelled"}.get(verb)
    if status:
        con.execute("UPDATE tasks SET status=?, updated_at=? WHERE id=?", (status, ts, task["id"]))
    if e.get("text"):
        add_note(con, task["id"], ts, actor, e["text"])
    log(con, verb, task["id"], e.get("text", ""), actor, ts)


def rebuild():
    """Recreate tasks.db from TASKS.md + the ledger; written to a temp file and swapped in, so a reader never sees
    half a database."""
    rows, _ = parse_source(SOURCE.read_text())
    errors = validate(rows)
    if errors:
        die("source rejected:\n  " + "\n  ".join(errors))
    tmp = DB.with_name(DB.name + ".tmp")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    con.row_factory = sqlite3.Row
    con.executescript(LEDGER_SCHEMA)
    ensure_schema(con)
    settings = source_settings(SOURCE)
    con.executemany("INSERT INTO meta (key, value) VALUES (?,?)", settings.items())
    seeded = settings.get("seeded", "")
    con.executemany(
        'INSERT INTO tasks (id, parent, title, acceptance, "check", component, updated_at, uid, owner, origin, added_at) '
        "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [(r["id"], r["parent"], r["title"], r["acceptance"], r["check"], r["component"], seeded, r["id"],
          r.get("owner", ""), r.get("origin", "seed" if r["id"].count(".") == 2 else ""), seeded) for r in rows])
    for e in ledger_events():
        apply_event(con, e)
    con.commit()
    con.close()
    os.replace(tmp, DB)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def record(verb, uid, **fields):
    """Append one event to the ledger, then rebuild and regenerate the mirror."""
    e = {"ts": now(), "actor": ACTOR, "verb": verb, "uid": uid, **fields}
    with LEDGER.open("a") as f:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
    con = rebuild()
    write_mirror(con)
    return con


# ---------- state ----------

def get(con, task_id):
    row = con.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not row:
        die(f"no task {task_id}")
    return row


def is_leaf(con, task_id):
    return con.execute("SELECT 1 FROM tasks WHERE parent=? LIMIT 1", (task_id,)).fetchone() is None


def set_status(con, task_id, status, verb, detail=""):
    get(con, task_id)
    if not is_leaf(con, task_id):
        die(f"{task_id} is a parent; its status rolls up from its leaves")
    con.execute("UPDATE tasks SET status=?, updated_at=? WHERE id=?", (status, now(), task_id))
    log(con, verb, task_id, detail)
    con.commit()
    write_mirror(con)


def append_note(con, task_id, text, actor=None):
    row = get(con, task_id)
    stamped = f"[{now()[:10]} {actor or ACTOR}] {text}"
    note = f"{row['note']}\n{stamped}".strip()
    con.execute("UPDATE tasks SET note=?, updated_at=? WHERE id=?", (note, now(), task_id))


def run_check(check):
    """Run a check from the repository root; return (exit code, combined output tail)."""
    r = subprocess.run(check, shell=True, cwd=ROOT, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    return r.returncode, "\n".join(out.splitlines()[-15:])


def cmd_tick(args):
    con = connect()
    row = get(con, args.id)
    if not is_leaf(con, args.id):
        die(f"{args.id} is a parent; its status rolls up from its leaves")
    if row["status"] == "done":
        die(f"{args.id} is already done")
    if row["check"] == "human":
        die(f"{args.id} is judged by a person; use `plan.py approve {args.id}`")
    if not row["check"]:
        die(f"{args.id} has no check; it cannot be ticked")
    print(f"running: {row['check']}")
    code, tail = run_check(row["check"])
    if code != 0 and LEDGER:
        record("check_failed", row["uid"], text=f"check failed (exit {code}): {tail[-400:]}")
        print(tail)
        die(f"{args.id} check failed (exit {code}); status unchanged")
    if code != 0:
        append_note(con, args.id, f"check failed (exit {code}): {tail[-400:]}")
        log(con, "check_failed", args.id, f"exit {code}")
        con.commit()
        write_mirror(con)
        print(tail)
        die(f"{args.id} check failed (exit {code}); status unchanged")
    detail = f"check passed: {row['check']}" + (f"; evidence: {args.evidence}" if args.evidence else "")
    if LEDGER:
        record("tick", row["uid"], text=detail)
        print(f"{args.id} done (check passed)")
        return
    if args.evidence:
        append_note(con, args.id, args.evidence)
    set_status(con, args.id, "done", "tick", detail)
    print(f"{args.id} done (check passed)")


def cmd_approve(args):
    con = connect()
    row = get(con, args.id)
    if row["check"] != "human":
        die(f"{args.id} has a runnable check; use `plan.py tick {args.id}`")
    if LEDGER:
        record("approve", row["uid"], text=f"approved by {ACTOR}")
        print(f"{args.id} approved by {ACTOR}")
        return
    set_status(con, args.id, "done", "approve", f"approved by {ACTOR}")
    print(f"{args.id} approved by {ACTOR}")


def cmd_part(args):
    con = connect()
    if LEDGER:
        if not is_leaf(con, args.id):
            die(f"{args.id} is a parent; its status rolls up from its leaves")
        record("part", get(con, args.id)["uid"], text=args.text or "")
        print(f"{args.id} partial")
        return
    if args.text:
        append_note(con, args.id, args.text)
    set_status(con, args.id, "partial", "part", args.text or "")
    print(f"{args.id} partial")


def cmd_note(args):
    con = connect()
    if LEDGER:
        record("note", get(con, args.id)["uid"], text=args.text)
        print(f"noted {args.id}")
        return
    append_note(con, args.id, args.text)
    log(con, "note", args.id, args.text)
    con.commit()
    write_mirror(con)
    print(f"noted {args.id}")


def cmd_cancel(args):
    """Drop a leaf, or every unfinished leaf under a stage or track. Cancelled leaves stay visible but leave every total."""
    if not LEDGER:
        die("cancel needs ledger mode (PHASEDOC_LEDGER)")
    con = connect()
    get(con, args.id)
    targets = [r for r in con.execute("SELECT * FROM tasks WHERE (id=? OR id LIKE ?) AND status IN ('open','partial')",
                                      (args.id, args.id + ".%")) if is_leaf(con, r["id"])]
    if not targets:
        die(f"nothing open to cancel under {args.id}")
    for r in targets:
        record("cancel", r["uid"], text=args.reason)
    print(f"cancelled {len(targets)} leaf(s): {', '.join(r['id'] for r in targets)}")


def cmd_add_ledger(args):
    con = connect()
    parent = get(con, args.parent) if args.parent else None
    depth = parent["id"].count(".") + 1 if parent else 0
    if depth > 2:
        die("leaves cannot have children")
    if depth == 2 and not (args.acceptance and args.check):
        die("a new leaf needs an acceptance test and a check (a command, or `human`)")
    if depth < 2 and (args.acceptance or args.check):
        die("tracks and stages take no acceptance or check")
    if depth == 1 and not args.component:
        die("a new stage needs --component (lowercase letters, a box in the architecture diagram)")
    if args.from_:
        get(con, args.from_)
    component = args.component or (parent["component"] if parent else "")
    row = dict(id=args.id, parent=args.parent, title=args.title, acceptance=args.acceptance or "",
               check=args.check or "", component=component)
    existing = [dict(r) for r in con.execute('SELECT id, parent, title, acceptance, "check", component FROM tasks')]
    errors = [e for e in validate(existing + [row]) if e.startswith(args.id + ":")]
    if errors:
        die("\n  ".join(errors))
    origin = f"spike {args.from_}" if args.from_ else (args.origin or "idea")
    record("add", secrets.token_hex(4), id=args.id, parent_uid=parent["uid"] if parent else "", title=args.title,
           acceptance=row["acceptance"], check=row["check"], component=component, owner=args.owner or ACTOR, origin=origin)
    print(f"added {args.id} ({origin}, owner {args.owner or ACTOR})")


def cmd_add(args):
    if LEDGER:
        return cmd_add_ledger(args)
    con = connect()
    parent = get(con, args.parent)
    if parent["id"].count(".") != 1:
        die("new leaves go under a stage (e.g. P1.2)")
    component = args.component or parent["component"]
    row = dict(id=args.id, parent=args.parent, title=args.title, acceptance=args.acceptance,
               check=args.check, component=component)
    existing = [dict(r) for r in con.execute('SELECT id, parent, title, acceptance, "check", component FROM tasks')]
    errors = [e for e in validate(existing + [row]) if e.startswith(args.id + ":")]
    if errors:
        die("\n  ".join(errors))
    con.execute('INSERT INTO tasks (id, parent, title, acceptance, "check", component, updated_at) VALUES (?,?,?,?,?,?,?)',
                (args.id, args.parent, args.title, args.acceptance, args.check, component, now()))
    log(con, "add", args.id, args.title)
    con.commit()
    write_mirror(con)
    print(f"added {args.id}")


# ---------- views ----------

def rollup(con):
    """Return {id: status} with parents rolled up from leaves."""
    rows = list(con.execute("SELECT id, parent, status FROM tasks ORDER BY id"))
    kids = {}
    for r in rows:
        kids.setdefault(r["parent"], []).append(r["id"])
    own = {r["id"]: r["status"] for r in rows}
    out = {}

    def resolve(tid):
        if tid in out:
            return out[tid]
        if tid not in kids:
            out[tid] = own[tid]
        else:
            states = [s for s in (resolve(k) for k in kids[tid]) if s != "cancelled"]
            if not states:
                out[tid] = "cancelled"
            elif all(s == "done" for s in states):
                out[tid] = "done"
            elif any(s != "open" for s in states):
                out[tid] = "partial"
            else:
                out[tid] = "open"
        return out[tid]

    for r in rows:
        resolve(r["id"])
    return out


def leaf_counts(con, prefix=""):
    q = """SELECT status, COUNT(*) n FROM tasks t
           WHERE NOT EXISTS (SELECT 1 FROM tasks c WHERE c.parent = t.id) AND t.id LIKE ?
           GROUP BY status"""
    counts = dict.fromkeys(STATUSES, 0)
    for r in con.execute(q, (prefix + "%",)):
        counts[r["status"]] = r["n"]
    return counts


MARK = {"done": "[x]", "partial": "[~]", "open": "[ ]", "cancelled": "[-]"}


def counted(c):
    """Leaves that count toward totals (cancelled ones do not)."""
    return c["done"] + c["partial"] + c["open"]


def cmd_tree(args):
    con = connect()
    states = rollup(con)
    flags = task_flags(con)
    for r in sorted(con.execute("SELECT * FROM tasks"), key=lambda r: natkey(r["id"])):
        depth = r["id"].count(".")
        extra = f"  ({flags[r['id']]})" if r["id"] in flags and states[r["id"]] != "done" else ""
        if depth < 2:
            c = leaf_counts(con, r["id"] + ".")
            extra = f"  ({c['done']}/{counted(c)} done)"
        elif LEDGER:
            extra += f"  · {r['owner']} · {r['origin']}"
        comp = f"  <{r['component']}>" if depth == 1 else ""
        print(f"{'  ' * depth}{MARK[states[r['id']]]} {r['id']} {r['title']}{comp}{extra}")
        if args.verbose and depth == 2:
            print(f"{'  ' * 3}accept: {r['acceptance']}")


def components(con):
    q = """SELECT component, status, COUNT(*) n FROM tasks t
           WHERE NOT EXISTS (SELECT 1 FROM tasks c WHERE c.parent = t.id)
           GROUP BY component, status"""
    out = {}
    for r in con.execute(q):
        out.setdefault(r["component"], dict.fromkeys(STATUSES, 0))[r["status"]] = r["n"]
    for c in out.values():
        if c["done"] and not (c["open"] or c["partial"]):
            c["state"] = "done"
        elif c["done"] or c["partial"]:
            c["state"] = "active"
        else:
            c["state"] = "untouched"
    return dict(sorted(out.items()))


def cmd_components(args):
    con = connect()
    data = components(con)
    if args.json:
        print(json.dumps(data, indent=2))
        return
    for key, c in data.items():
        total = c["done"] + c["partial"] + c["open"]
        print(f"{key:<12} {c['state']:<10} {c['done']}/{total} done, {c['partial']} partial, {c['open']} open")


def write_mirror(con):
    states = rollup(con)
    flags = task_flags(con)
    c = leaf_counts(con)
    total = counted(c)
    pct = round(100 * c["done"] / total) if total else 0
    src = f"{SOURCE.name} + {LEDGER.name}" if LEDGER else "tasks.db"
    out = [
        f"# Buildplan — {TITLE}",
        "",
        f"<!-- Generated by plan.py from {src}. Do not edit by hand; run `plan.py mirror`. -->",
        "",
        f"**{c['done']}/{total} leaves done ({pct}%)** · {c['partial']} partial · {c['open']} open"
        + (f" · {c['cancelled']} cancelled (not counted)" if c.get("cancelled") else ""),
        "",
        "Legend: `[x]` done and verified · `[~]` partial · `[ ]` open" + (" · `[-]` cancelled" if LEDGER else ""),
        "",
    ]
    for r in sorted(con.execute("SELECT * FROM tasks"), key=lambda r: natkey(r["id"])):
        depth = r["id"].count(".")
        mark = MARK[states[r["id"]]]
        if depth == 0:
            pc = leaf_counts(con, r["id"] + ".")
            out += [f"## {mark} {r['id']} — {r['title']} ({pc['done']}/{counted(pc)})"]
        elif depth == 1:
            out += ["", f"### {mark} {r['id']} {r['title']} — `{r['component']}`", ""]
        else:
            flag = f" *({flags[r['id']]})*" if r["id"] in flags and states[r["id"]] != "done" else ""
            who = f" · *{r['owner']} · {r['origin']}*" if LEDGER else ""
            out.append(f"- {mark} **{r['id']}** {r['title']}{who}{flag}  ")
            out.append(f"  *Acceptance:* {r['acceptance']}  ")
            out.append(f"  *Check:* `{r['check']}`" if r["check"] else "  *Check:* none yet")
        if r["note"]:
            for line in r["note"].splitlines():
                out.append(f"  > {line}")
    if LEDGER:
        out += growth(con)
    out.append("")
    MIRROR.write_text("\n".join(out))


def growth(con):
    """Ledger mode: how the plan grew (leaves added per week, by origin) and who holds what."""
    leaves = [r for r in con.execute("SELECT * FROM tasks t WHERE NOT EXISTS (SELECT 1 FROM tasks c WHERE c.parent=t.id)")
              if r["id"].count(".") == 2]
    weeks = {}
    for r in leaves:
        wk = dt.date.fromisoformat(r["added_at"][:10]).strftime("%G-W%V") if r["added_at"] else "?"
        kind = r["origin"].split()[0] if r["origin"] else "seed"
        weeks.setdefault(wk, {}).setdefault(kind, 0)
        weeks[wk][kind] += 1
    out = ["", "## Growth", "", "Leaves added per week, by where they came from. A growing plan is the design, not slippage.", "",
           "| Week | Added | From |", "|---|---|---|"]
    for wk in sorted(weeks):
        out.append(f"| {wk} | {sum(weeks[wk].values())} | " + ", ".join(f"{k} {n}" for k, n in sorted(weeks[wk].items())) + " |")
    people = {}
    for r in leaves:
        p = people.setdefault(r["owner"] or "unassigned", dict.fromkeys(STATUSES, 0))
        p[r["status"]] += 1
    out += ["", "| Owner | Done | Partial | Open | Cancelled |", "|---|---|---|---|---|"]
    for name, p in sorted(people.items()):
        out.append(f"| {name} | {p['done']} | {p['partial']} | {p['open']} | {p['cancelled']} |")
    return out


def cmd_sync(args):
    """Bring authored text into a live database without discarding state (unlike `init --force`)."""
    if LEDGER:
        print("ledger mode: every command rebuilds the database from the task list and the ledger; nothing to sync")
        return
    con = connect()
    rows, _ = parse_source(SOURCE.read_text())
    errors = validate(rows)
    if errors:
        die("source rejected:\n  " + "\n  ".join(errors))
    have = {r["id"]: dict(r) for r in con.execute("SELECT * FROM tasks")}
    authored = {r["id"] for r in rows}
    missing = sorted(set(have) - authored)
    if missing:
        die("in the database but not in the source (add them to the source first): " + ", ".join(missing))
    added = changed = 0
    for r in rows:
        cur = have.get(r["id"])
        if cur is None:
            con.execute('INSERT INTO tasks (id, parent, title, acceptance, "check", component, updated_at) '
                        "VALUES (?,?,?,?,?,?,?)",
                        (r["id"], r["parent"], r["title"], r["acceptance"], r["check"], r["component"], now()))
            added += 1
        elif any(cur[k] != r[k] for k in ("parent", "title", "acceptance", "check", "component")):
            con.execute('UPDATE tasks SET parent=?, title=?, acceptance=?, "check"=?, component=?, updated_at=? '
                        "WHERE id=?",
                        (r["parent"], r["title"], r["acceptance"], r["check"], r["component"], now(), r["id"]))
            changed += 1
    log(con, "sync", detail=f"{added} added, {changed} updated from {SOURCE.name}")
    con.commit()
    write_mirror(con)
    print(f"synced: {added} added, {changed} updated")


def cmd_mirror(args):
    con = connect()
    write_mirror(con)
    print(f"wrote {MIRROR}")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="verb", required=True)

    s = sub.add_parser("init", help="create and seed the database from TASKS.md")
    s.add_argument("--force", action="store_true", help="discard the existing database and re-seed")
    s.set_defaults(fn=cmd_init)

    s = sub.add_parser("tick", help="run the leaf's check; done only if it passes")
    s.add_argument("id")
    s.add_argument("-e", "--evidence", default="", help="optional context recorded with the result")
    s.set_defaults(fn=cmd_tick)

    s = sub.add_parser("approve", help="a person approves a leaf whose check is `human`")
    s.add_argument("id")
    s.set_defaults(fn=cmd_approve)

    s = sub.add_parser("part", help="mark a leaf partially complete")
    s.add_argument("id")
    s.add_argument("text", nargs="?", help="optional note on what is done so far")
    s.set_defaults(fn=cmd_part)

    s = sub.add_parser("note", help="attach context to a task")
    s.add_argument("id")
    s.add_argument("text")
    s.set_defaults(fn=cmd_note)

    s = sub.add_parser("add", help="register a new leaf discovered mid-arc (ledger mode: also a new stage or track)")
    s.add_argument("id")
    s.add_argument("parent", help="the stage of a new leaf; ledger mode: a track for a new stage, '' for a new track")
    s.add_argument("title")
    s.add_argument("acceptance", nargs="?" if LEDGER else None, default="")
    s.add_argument("check", nargs="?" if LEDGER else None, default="",
                   help="shell command run from the repository root, or `human`")
    s.add_argument("--component", help="defaults to the parent stage's component")
    s.add_argument("--owner", help="ledger mode: who holds it (default: you)")
    s.add_argument("--origin", help="ledger mode: where it came from: audit, review, idea (default), ...")
    s.add_argument("--from", dest="from_", metavar="SPIKE", help="ledger mode: the spike leaf whose findings produced it")
    s.set_defaults(fn=cmd_add)

    s = sub.add_parser("cancel", help="ledger mode: drop a leaf, or the open leaves under a stage or track")
    s.add_argument("id")
    s.add_argument("reason")
    s.set_defaults(fn=cmd_cancel)

    s = sub.add_parser("sync", help="copy titles, acceptance and checks from TASKS.md into the database, keeping status")
    s.set_defaults(fn=cmd_sync)

    s = sub.add_parser("tree", help="render the task tree")
    s.add_argument("-v", "--verbose", action="store_true", help="show acceptance tests")
    s.set_defaults(fn=cmd_tree)

    s = sub.add_parser("components", help="per-component rollup")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_components)

    s = sub.add_parser("mirror", help="regenerate BUILDPLAN.md")
    s.set_defaults(fn=cmd_mirror)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
