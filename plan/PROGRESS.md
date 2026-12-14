# Progress — ai-ticker

## 2026-12-14 — arc opened

The ideaprompt pipeline ran through stages 1–6, and the plan was approved by the user. Docs are in `docs/`.
Authored `plan/TASKS.md`: 7 phases, 12 stages, **44 leaves**, 12 components. Every leaf has a runnable check or `human`.
Seeded `plan/tasks.db` with `plan.py init` (a copy of the tokenwise plan script, host runner).
Wrote `PLAN.md` and `ARCHITECTURE.md` (12 `comp-<key>` boxes). The shared cockpit (`~/auto_agents/cockpit/cockpit.py`)
serves this arc on `127.0.0.1:7108` under PM2 (`phasedoc-ai-ticker`). The port is registered in `~/auto_agents/PORTS.md`.

**0/44 leaves done (0%).** Next up: P1.1.1, the backend skeleton.

## 2026-12-14 — P1–P7.1 built locally

**37/44 leaves done.** Each was ticked by `plan.py tick` after its check ran and passed.
- **Data:** 6 sources ingest into a local Postgres; Reddit skips cleanly until OAuth keys exist. GitHub's stargazer history returned 404, so history builds from our own runs (P3.1.3 rewritten).
- **Sector classifier:** 95/100 on the tuning set, 40/50 (80%) on a held-out set labelled afterwards.
- **Benchmarks:** AA + Design Arena (via OpenRouter), Arena, Epoch and HF self-reported, about 3,800 rows in dev.
- **Alias matching:** 99/100 agree with the hand review, 0 false matches.
- **API:** REST + SSE.
- **UI:** market, ticker, compare, search, watchlist and digest; 7 browser checks pass at desktop and 390 px.
- **Bugs found by the checks and fixed:**
  - Cold-start "listings" flooded the tape; the first scoring run is now a baseline.
  - The SSE stream held connections: it is now async, and the EventSource closes on pagehide.
- **Open:**
  - P1.2.2, P1.2.3 and P5.2.2 need the Neon DATABASE_URL.
  - P6.1.7 needs the user's design review.
  - P7.2.x need a Vercel deploy (to be confirmed with the user) and 7 days of data.

## 2026-12-14 — P8 + P9 built (items 1–15 of the follow-up list)

All 30 new leaves were ticked by `plan.py tick` after their checks passed.

**What was built**
- Try-it panel; collections and a plain-language finder.
- Company pages; hype labels; spam/copy filter (21 copy-farm repos hidden in dev); source status and review pages.
- Six languages with RTL Arabic; translated one-liners cached, written by Haiku when a key is set.
- New sources:
  - Civitai, filtered to PG/PG-13 only: 10 of the week's top items pass;
  - ModelScope: 50 models;
  - Product Hunt, Replicate and YouTube: built, waiting for keys.
- Share previews, sitemap and metadata.
- Alerts: personal RSS, browser notifications, and Telegram/email when configured.
- Weekly newsletter with double opt-in; trends page with a ranking race.
- Price-change events and a cost calculator.
- Video script export; embed widget; keyed public API with rate limits.
- Sync code and votes.

**Checks:** 92 backend tests and 18 browser checks pass, including all pages at 390 px.

**Honest notes**
- The finder fixture (10/10) was written alongside its rules.
- Translation, script polish, Reddit, Product Hunt, Replicate, YouTube, Telegram and email all need keys that are not set yet.
- Trend lines need a second day of history.
- Still open from v1:
  - Neon: P1.2.2, P1.2.3, P5.2.2;
  - design sign-off: P6.1.7;
  - Vercel deploy and the 7-day metrics: P7.2.x.
