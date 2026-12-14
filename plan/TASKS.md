# ai-ticker — phasedoc task list

Arc: build ai-ticker, a live stock-market-style terminal for AI models, tools, open-source repos,
datasets and papers. Items are priced by measured traction, explained in one line, and compared
with their peers on every published benchmark.
Approved plan: `docs/Plan.md` (approved 2026-12-14). Requirements: `docs/PRD.md`. Context: `docs/Brain.md`.
Repository: `/home/sarthak/ai-ticker`.
Status: authored task list, seeded 2026-12-14. Only the docs exist. No leaf is ticked.

Check runner: host

## Id scheme and component keys

Phases `P1`…`P7`, stages `P1.2`, leaves `P1.2.3`. Every level has 9 or fewer children.

Component keys (lowercase letters only; SVG ids are `comp-<key>`):
`infra`, `db`, `ingest`, `score`, `enrich`, `bench`, `compare`, `api`, `live`, `ui`, `digest`, `ship`.

Checks are shell commands run from the repository root. `human` means a person approves.
`PY` below stands for `backend/.venv/bin/python`. The tests use a throwaway Postgres
(`TEST_DATABASE_URL`) and recorded fixtures, so they need no network unless they say "live".

## P1 — Foundation

**In plain language:** set up the empty building, with no features yet. A website project, a small server project and a database with the right tables. A way to start everything on this computer with one command, and the online links: GitHub for the code, Neon for the database, Vercel for the website. At the end, the site shows a blank board and the server answers "I'm alive".

### P1.1 Repository and services — `infra`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P1.1.1 | Backend skeleton | FastAPI app with `GET /health` → `{"ok":true}`; pytest passes | `backend/.venv/bin/python -m pytest -q backend/tests/test_health.py` |
| P1.1.2 | Web skeleton | Next.js 16.5.x app in `web/` builds with no errors | `cd web && npm run build` |
| P1.1.3 | PM2 ecosystem | `ai-ticker-api` and `ai-ticker-web` run under PM2 on registered ports; `/health` answers through PM2 | `bash plan/checks/pm2_up.sh` |
| P1.1.4 | GitHub repo + CI | Repo on GitHub; Actions workflow runs the backend tests and the web build on push, and the last run is green | `bash plan/checks/ci_green.sh` |

### P1.2 Database — `db`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P1.2.1 | Schema + migration runner | `migrate.py` applies `migrations/*.sql` in order and records them; running it twice changes nothing; all Brain.md tables exist | `backend/.venv/bin/python -m pytest -q backend/tests/test_migrate.py` |
| P1.2.2 | Neon connected | Migrations applied on the Neon `main` branch; `SELECT count(*) FROM schema_migrations` > 0 | `backend/.venv/bin/python backend/scripts/neon_check.py` |
| P1.2.3 | Tasks mirrored to Neon | `plan/mirror_neon.py` copies `plan/tasks.db` tasks into the Neon `tasks` table; row counts match | `backend/.venv/bin/python plan/mirror_neon.py --verify` |

## P2 — Ingest

**In plain language:** build the readers that go out to the public AI sources every few minutes and bring back what is new. These are Hugging Face, GitHub, Hacker News, arXiv papers (via Hugging Face's daily papers), the AI labs' blogs, OpenRouter and Reddit. Each one turns what it finds into the same simple shape: a "ticker" (the thing), "signals" (its numbers right now, such as stars or downloads) and "events" (something happened). Running a reader twice never creates duplicates.

### P2.1 Core sources — `ingest`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P2.1.1 | Normalized writer | `store.upsert_ticker/add_signal/add_event` are idempotent on natural keys; test inserts the same batch twice and counts rows | `backend/.venv/bin/python -m pytest -q backend/tests/test_store.py` |
| P2.1.2 | Hugging Face adapter | From the `hf_trending.json` fixture: tickers with sector from `pipeline_tag`, download/like signals, trend events | `backend/.venv/bin/python -m pytest -q backend/tests/test_hf.py` |
| P2.1.3 | GitHub adapter | From the fixture: AI repos, star signals, release events; respects the rate-limit header | `backend/.venv/bin/python -m pytest -q backend/tests/test_github.py` |
| P2.1.4 | Hacker News adapter | From the Algolia fixture: mention events linked to existing tickers by URL; points as a signal | `backend/.venv/bin/python -m pytest -q backend/tests/test_hn.py` |
| P2.1.5 | Papers + lab RSS adapter | From the fixtures: paper tickers with upvote signals (HF daily papers, which index arXiv) and lab release events from RSS; a broken feed fails soft | `backend/.venv/bin/python -m pytest -q backend/tests/test_feeds.py` |
| P2.1.6 | OpenRouter adapter | From the fixture: new-model events and price signals | `backend/.venv/bin/python -m pytest -q backend/tests/test_openrouter.py` |
| P2.1.7 | Reddit adapter | From the fixture: mention events from AI subreddits; skips cleanly with no credentials | `backend/.venv/bin/python -m pytest -q backend/tests/test_reddit.py` |
| P2.1.8 | Ingest runner + live run | `ingest.py --all` runs every adapter, logs per-source counts, and one source failing doesn't stop the others. Live: ≥ 1 new row per enabled source | `backend/.venv/bin/python backend/scripts/ingest_live_check.py` |

## P3 — Score and enrich

**In plain language:** turn the raw numbers into a "price". For each item we look at how fast it is growing today (new stars, downloads, likes, mentions) compared with others in the same field, so a video model is compared with video models. That gives a score, its change over a day and a week, and "new listing" when something shows up for the first time. Then each item gets a sector label and a one-sentence plain-English description. (No source publishes past history: GitHub's stargazer-timestamp endpoint returned 404 on 2026-12-14, so charts fill up from our own runs.)

### P3.1 Momentum — `score`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P3.1.1 | Velocity + z-score per sector | On synthetic series, the expected ticker ranks first; a sector with one ticker doesn't divide by zero | `backend/.venv/bin/python -m pytest -q backend/tests/test_score.py` |
| P3.1.2 | ch24 / ch7 + listing detection | Synthetic 8-day series give the hand-computed ch24/ch7; a first-time top-N entry creates exactly one `listing` event | `backend/.venv/bin/python -m pytest -q backend/tests/test_listing.py` |
| P3.1.3 | History from the schedule (no backfill source exists) | After two ingest+score runs an hour apart, every ticker seen in both has ≥ 2 score points, and cumulative metrics use the real delta instead of the age proxy | `backend/.venv/bin/python -m pytest -q backend/tests/test_history.py` |

### P3.2 Sector + one-liner — `enrich`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P3.2.1 | Rule-based sector classifier | ≥ 90% accuracy on the 100-item labelled fixture | `backend/.venv/bin/python -m pytest -q backend/tests/test_sector.py` |
| P3.2.2 | One-liner (Haiku optional) | Without a key: a one-liner from the source description ≤ 140 chars. With a key: Haiku, cached (second call makes no API request) | `backend/.venv/bin/python -m pytest -q backend/tests/test_oneliner.py` |

## P4 — Benchmarks and compare

**In plain language:** collect published test results for models from independent scorekeepers (Artificial Analysis, Arena's human-vote rankings, Epoch AI) and from labs' own model cards, marked as "self-reported". The tricky part is that each source spells model names differently, so we keep a list of name matches and show unmatched names for a person to fix. Then, for any model, we find its closest peers and build a side-by-side table where every number shows its source and date, and gaps say "not reported".

### P4.1 Benchmark sources — `bench`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P4.1.1 | Artificial Analysis + Design Arena (via OpenRouter) | From the OpenRouter-models fixture: AA index rows (`source=aa`) and Design Arena Elo rows (`source=design_arena`), both `independent=true`, setting names the route; nulls skipped | `backend/.venv/bin/python -m pytest -q backend/tests/test_aa.py` |
| P4.1.2 | Arena adapter | From the HF dataset-viewer fixture: Elo rows per arena (text, vision, image, video), dated | `backend/.venv/bin/python -m pytest -q backend/tests/test_arena.py` |
| P4.1.3 | Epoch adapter | From the CSV fixture: per-benchmark scores, with the setting kept | `backend/.venv/bin/python -m pytest -q backend/tests/test_epoch.py` |
| P4.1.4 | HF self-reported evals | From the `model-index` fixture: rows with `independent=false` | `backend/.venv/bin/python -m pytest -q backend/tests/test_hfevals.py` |
| P4.1.5 | Alias matching + review list | Against a hand review of the top-100 Arena text names (76 have a ticker): ≥ 90% agreement, ≥ 90% recall on names with a ticker, 0 false matches, dated snapshots never cross; unmatched names are listed and a confirmed review wins | `backend/.venv/bin/python -m pytest -q backend/tests/test_aliases.py` |

### P4.2 Peers and matrix — `compare`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P4.2.1 | Peer finder | Returns ≥ 3 peers from the same sector, ordered by distance; never returns the model itself | `backend/.venv/bin/python -m pytest -q backend/tests/test_peers.py` |
| P4.2.2 | Compare matrix | Grouped rows, null for missing, a source and date on every value, self-reported never merged with independent, best per row marked | `backend/.venv/bin/python -m pytest -q backend/tests/test_compare.py` |

## P5 — API and live updates

**In plain language:** open the doors so the website can ask for data. One address for each view: the live tape, the boards, a ticker, search, compare and the digest. Plus a live channel that pushes new events to open browsers without a reload. The scheduler (GitHub Actions every 10 minutes) calls a protected address to start a data run.

### P5.1 REST — `api`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P5.1.1 | Tape, boards, ticker, search | Endpoints return the documented shapes on the seeded database; boards are filterable by sector | `backend/.venv/bin/python -m pytest -q backend/tests/test_api_read.py` |
| P5.1.2 | Peers, compare, digest endpoints | `/tickers/{id}/peers`, `/compare?ids=`, `/digest/{date}`, `/digest.rss` (RSS parses as XML) | `backend/.venv/bin/python -m pytest -q backend/tests/test_api_compare.py` |
| P5.1.3 | Protected ingest + caching | `POST /ingest/run` → 401 without the secret, 202 with it; boards are cached with a 60 s TTL | `backend/.venv/bin/python -m pytest -q backend/tests/test_api_ingest.py` |

### P5.2 Live — `live`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P5.2.1 | SSE stream | A newly inserted event reaches a `/stream` client within 15 s; heartbeat every 20 s | `backend/.venv/bin/python -m pytest -q backend/tests/test_stream.py` |
| P5.2.2 | Scheduled ingest | The GitHub Actions `schedule` workflow calls `/ingest/run`; the last 3 runs succeeded | `bash plan/checks/ingest_schedule.sh` |

## P6 — Terminal UI

**In plain language:** the screen people actually see, a dark trading terminal. A scrolling tape of what just happened, boards for top gainers, new listings and most talked about, and a heatmap by sector. Each item's page has its chart, its one-line explanation and a "vs similar models" strip. A compare page lines models up on every benchmark. Plus search, a personal watchlist kept in the browser, and credits to the data sources.

### P6.1 Screens — `ui`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P6.1.1 | Home: tape, boards, heatmap | Browser walk: the tape shows ≥ 10 events, 3 boards render, the heatmap has ≥ 6 sectors, 0 console errors | `node web/e2e/home.mjs` |
| P6.1.2 | Live tape update | An event inserted during the walk appears without a reload within 20 s | `node web/e2e/live.mjs` |
| P6.1.3 | Ticker page + peers strip | SVG chart, one-liner, events and ≥ 3 peers render; every number has a source/time badge | `node web/e2e/ticker.mjs` |
| P6.1.4 | Compare page | Pick 3 models; grouped table; "not reported" cells; source badges; best per row highlighted | `node web/e2e/compare.mjs` |
| P6.1.5 | Search + watchlist | Search finds a seeded ticker; a starred item survives a reload (localStorage) | `node web/e2e/watchlist.mjs` |
| P6.1.6 | Mobile + attribution | At 390 px wide, no horizontal scroll on any page; the footer credits AA (link), Epoch (CC-BY) and Arena | `node web/e2e/mobile.mjs` |
| P6.1.7 | Design review | A person signs off on the look | `human` |

## P7 — Digest and ship

**In plain language:** the "closing bell". Once a day we write down the ten biggest moves, put them on a page and in an RSS feed, then publish the whole thing on Vercel and check it against the goals we set: enough sources, fresh enough, enough items, fast enough.

### P7.1 Digest — `digest`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P7.1.1 | Daily digest job | Writes today's top 10 to `digests`; a second run the same day doesn't duplicate | `backend/.venv/bin/python -m pytest -q backend/tests/test_digest.py` |
| P7.1.2 | Digest page + RSS | `/digest/today` renders 10 items; the RSS feed validates | `node web/e2e/digest.mjs` |

### P7.2 Production — `ship`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P7.2.1 | Vercel production deploy | The production URL returns 200 on `/` and the API `/health` | `backend/.venv/bin/python backend/scripts/prod_check.py` |
| P7.2.2 | Performance | Lighthouse (mobile) on production: LCP < 2.5 s | `node web/e2e/lighthouse.mjs` |
| P7.2.3 | Success metrics after 7 days | ≥ 6 sources on schedule, ≥ 500 tickers in ≥ 6 sectors, a digest every day, alias match ≥ 90% | `backend/.venv/bin/python backend/scripts/metrics_check.py` |
