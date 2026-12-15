"""Tests for plan.py's ledger mode (two people, additive arcs). Stdlib only, temp folders, no network.

  python3 -I plan/test_plan_ledger.py
"""
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLAN = Path(__file__).resolve().parent / "plan.py"
SEED = """# test arc
Seeded: 2026-12-15

## T0 — Groundwork
**In plain language:** set things up.

### T0.1 Setup — `infra`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T0.1.1 | Passing leaf | Talha | seed | exits 0 | `true` |
| T0.1.2 | Failing leaf | Sarthak | audit 4 | exits 1 | `false` |
| T0.1.3 | Person judges | Sarthak | review | a person approves | `human` |
"""


class LedgerMode(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        (self.d / "TASKS.md").write_text(SEED)
        self.env = dict(os.environ, PHASEDOC_DB=str(self.d / "tasks.db"), PHASEDOC_SOURCE=str(self.d / "TASKS.md"),
                        PHASEDOC_MIRROR=str(self.d / "BUILDPLAN.md"), PHASEDOC_EXPLAINERS=str(self.d / "ex.json"),
                        PHASEDOC_LEDGER=str(self.d / "ledger.jsonl"), PHASEDOC_ID_PREFIX="T",
                        PHASEDOC_ROOT=str(self.d), PHASEDOC_ACTOR="Talha")
        self.run_plan("init")

    def tearDown(self):
        self.tmp.cleanup()

    def run_plan(self, *args, actor=None, ledger=None, ok=True):
        env = dict(self.env)
        if actor:
            env["PHASEDOC_ACTOR"] = actor
        if ledger:
            env["PHASEDOC_LEDGER"] = str(ledger)
        r = subprocess.run([sys.executable, "-I", str(PLAN), *args], env=env, capture_output=True, text=True)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        else:
            self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def rows(self):
        con = sqlite3.connect(self.d / "tasks.db")
        con.row_factory = sqlite3.Row
        return {r["id"]: dict(r) for r in con.execute("SELECT * FROM tasks")}

    def test_tick_runs_the_check(self):
        self.run_plan("tick", "T0.1.1")
        self.run_plan("tick", "T0.1.2", ok=False)
        rows = self.rows()
        self.assertEqual(rows["T0.1.1"]["status"], "done")
        self.assertEqual(rows["T0.1.2"]["status"], "open")
        self.assertIn("check failed", rows["T0.1.2"]["note"])
        self.run_plan("tick", "T0.1.3", ok=False)          # human leaves are approved, not ticked
        self.run_plan("approve", "T0.1.3", actor="Sarthak")
        self.assertEqual(self.rows()["T0.1.3"]["status"], "done")

    def test_state_survives_losing_the_database(self):
        self.run_plan("tick", "T0.1.1")
        (self.d / "tasks.db").unlink()                       # tasks.db is a cache: the ledger is the record
        self.run_plan("tree")
        self.assertEqual(self.rows()["T0.1.1"]["status"], "done")

    def test_two_people_add_the_same_id_and_merge(self):
        base = (self.d / "ledger.jsonl").read_text()
        a, b = self.d / "a.jsonl", self.d / "b.jsonl"
        a.write_text(base), b.write_text(base)
        self.run_plan("add", "T0.1.4", "T0.1", "Talha's leaf", "exits 0", "true", actor="Talha", ledger=a)
        self.run_plan("add", "T0.1.4", "T0.1", "Sarthak's leaf", "exits 0", "true", actor="Sarthak", ledger=b)
        self.run_plan("tick", "T0.1.4", actor="Sarthak", ledger=b)          # Sarthak ticks his own T0.1.4
        merged = base + a.read_text()[len(base):] + b.read_text()[len(base):]   # what git's line merge produces
        (self.d / "ledger.jsonl").write_text(merged)
        self.run_plan("mirror")
        rows = self.rows()
        mine = next(r for r in rows.values() if r["title"] == "Talha's leaf")
        his = next(r for r in rows.values() if r["title"] == "Sarthak's leaf")
        self.assertEqual({mine["id"], his["id"]}, {"T0.1.4", "T0.1.5"})
        self.assertEqual(his["status"], "done")                              # the tick followed his task
        self.assertEqual(mine["status"], "open")
        moved = mine if mine["id"] == "T0.1.5" else his
        self.assertIn("renumbered from T0.1.4", moved["note"])

    def test_additive_tracks_stages_and_spikes(self):
        self.run_plan("add", "T1", "", "Explore")
        self.run_plan("add", "T1.1", "T1", "Spikes", ok=False)             # a stage needs a component
        self.run_plan("add", "T1.1", "T1", "Spikes", "--component", "explore")
        self.run_plan("add", "T1.1.1", "T1.1", "Follow-up", "exits 0", "true", "--from", "T0.1.1", "--owner", "Sarthak")
        r = self.rows()["T1.1.1"]
        self.assertEqual((r["origin"], r["owner"], r["component"]), ("spike T0.1.1", "Sarthak", "explore"))
        mirror = (self.d / "BUILDPLAN.md").read_text()
        self.assertIn("## Growth", mirror)
        self.assertIn("spike 1", mirror)

    def test_cancel_leaves_totals(self):
        self.run_plan("tick", "T0.1.1")
        self.run_plan("cancel", "T0.1.2", "not needed after review")
        self.assertEqual(self.rows()["T0.1.2"]["status"], "cancelled")
        mirror = (self.d / "BUILDPLAN.md").read_text()
        self.assertIn("**1/2 leaves done (50%)**", mirror)
        self.assertIn("1 cancelled (not counted)", mirror)
        self.assertIn("[-] **T0.1.2**", mirror)

    def test_natural_order_past_nine(self):
        for n in range(4, 12):
            self.run_plan("add", f"T0.1.{n}", "T0.1", f"leaf {n}", "exits 0", "true")
        tree = self.run_plan("tree")
        self.assertLess(tree.index("T0.1.9 "), tree.index("T0.1.10 "))

    def test_cancel_needs_ledger_mode(self):
        env = {k: v for k, v in self.env.items() if k != "PHASEDOC_LEDGER"}
        r = subprocess.run([sys.executable, "-I", str(PLAN), "cancel", "T0.1.1", "x"], env=env, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ledger mode", r.stderr)


if __name__ == "__main__":
    unittest.main()
