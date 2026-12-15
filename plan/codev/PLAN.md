# Plan of record — ai-ticker co-development

*Two people, one codebase: harden what exists, make the data live, then bring Model Hub in.*
Internal, builders only. Opened 2026-12-15 by Talha with Sarthak (owner of ai-ticker). Seed task list: `plan/codev/TASKS.md`.
Live status: `plan/codev/BUILDPLAN.md` and Talha's cockpit on `127.0.0.1:7331`. Sarthak's original build arc (P1–P9): `plan/PLAN.md`.

## How this arc differs from P1–P9

P1–P9 was one person with a plan written up front. This arc is **explorative and additive**: the tracks below are open-ended, only their first leaves are written, and the plan grows as work reveals what is needed. A *spike* is a leaf that explores a question and ends in a findings note; the work it uncovers becomes new leaves marked with where they came from. Every change to the plan is one line in `plan/codev/ledger.jsonl`, so both people can change it on their own branches and git merges the two without conflicts. The percentage on the cockpit can go *down* when leaves are added: that is the plan learning, not falling behind. The Growth table in the buildplan shows how it grew.

## T0 — Co-development groundwork

set up how two people work on one codebase without stepping on each other. A shared task list that both can change at the same time (the ledger), Sarthak's original plan left exactly as it was, a shared notes vault, and agreement on branches and reviews.

## T1 — Hardening

close the holes found in the security audit of 2026-12-15 (notes vault, "Reference - Security Audit 2026-12-15"). First the two anyone can trigger today: an endless live stream and unlimited anonymous writes. Then the ones that go live when email or the YouTube key is switched on. Each fix ships with the test that proves it.

## T2 — Data and developer docs

make the data really "live" and make the repository easy to pick up. Today data refreshes about once a day because the free Vercel plan allows one scheduled run per day; we explore the options and pick one. And the repository gets a README and a complete list of its settings, so a new person can run it in one sitting.

## T3 — Model Hub integration

Model Hub is Talha's open-source dashboard for the AI models on your own computer. The plan is to bring it into ai-ticker. How is still open, so this track starts with explorations: what a visitor gets, whose data it uses, and where the code lives. The build leaves come from their findings.

## T4 — Open exploration

fresh eyes on the product. Each spike here looks at one part with no fixed answer in mind, and what it finds becomes new leaves in the right track. New spikes are welcome at any time.
