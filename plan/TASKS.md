# ai-ticker — phasedoc task list

Arc: build ai-ticker, a live stock-market-style terminal for AI models, tools, open-source repos,
datasets and papers. Items are priced by measured traction, explained in one line, and compared
with their peers on every published benchmark.
Approved plan: `docs/Plan.md` (approved 2026-12-14). Requirements: `docs/PRD.md`. Context: `docs/Brain.md`.
Repository: `/home/sarthak/ai-ticker`.
Status: authored task list, seeded 2026-12-14. Only the docs exist. No leaf is ticked.

Check runner: host

## Id scheme and component keys

Phases `P1`…`P9`, stages `P1.2`, leaves `P1.2.3`. Every level has 9 or fewer children.

Component keys (lowercase letters only; SVG ids are `comp-<key>`):
`infra`, `db`, `ingest`, `score`, `enrich`, `bench`, `compare`, `api`, `live`, `ui`, `digest`, `ship`,
`tryit`, `finder`, `labs`, `hype`, `quality`, `intl`, `sources`, `seo`, `alerts`, `weekly`, `trends`, `prices`, `creator`, `accounts`.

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

### P6.2 Live chart of top models — `chart`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P6.2.1 | Chart series API | `/chart/top?n=&hours=&sector=` returns the current top-N models with their momentum points over the window, a `latest` timestamp, and excludes hidden items; tests on a synthetic series | `backend/.venv/bin/python -m pytest -q backend/tests/test_chart.py` |
| P6.2.2 | Live chart on the market page | Browser walk: one line per top model with labels and a legend; hovering shows values with source and time; a new score inserted during the walk appears without a reload | `node web/e2e/livechart.mjs` |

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

## P8 — Useful for newcomers (v1.1, items 1–5)

**In plain language:** make every item answer the questions a newcomer actually has. What is it, how do I try it, what does it cost, and can I use it at work? Let people say what they want to do ("clone a voice", "code on my laptop") and get a short list. Give every AI company its own page with all its releases. Warn when something is loud but has nothing behind it. Clean out spam and copies so the lists can be trusted.

### P8.1 Try it — `tryit`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P8.1.1 | Try-it facts per ticker | `/tickers/{id}/tryit` returns demo/playground links, a run command when one is known (GGUF → `ollama run hf.co/…`, OpenRouter id → API snippet, pip/npm for repos), a price line and a plain-words licence verdict (commercial yes / no / check); unit tests cover each case | `backend/.venv/bin/python -m pytest -q backend/tests/test_tryit.py` |
| P8.1.2 | Try-it panel on ticker pages | Browser walk: the panel shows how to try it, the cost and the licence verdict, with copyable commands | `node web/e2e/tryit.mjs` |

### P8.2 Use-case finder — `finder`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P8.2.1 | Collections | `/collections/{key}` for best-for-coding, runs-on-a-laptop, free-for-commercial-use, cheapest-per-token, best-open-model, new-this-week; each rule is unit-tested | `backend/.venv/bin/python -m pytest -q backend/tests/test_collections.py` |
| P8.2.2 | Plain-language finder | `/find?q=` maps a request to sector + collection + keywords; ≥ 8/10 on a fixture of real requests ("clone my voice", "free model for coding on my laptop"…) | `backend/.venv/bin/python -m pytest -q backend/tests/test_finder.py` |
| P8.2.3 | Discover page | Browser walk: typing a request shows a ranked shortlist with reasons; collection cards open their lists | `node web/e2e/discover.mjs` |

### P8.3 Company pages — `labs`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P8.3.1 | Labs API | `/labs` lists organisations with model counts; `/labs/{org}` gives their models and a dated release timeline; org names are normalized across sources (`openai`, `OpenAI:` …) | `backend/.venv/bin/python -m pytest -q backend/tests/test_labs.py` |
| P8.3.2 | Lab pages | Browser walk: the labs index and one lab page render a timeline and a model list | `node web/e2e/labs.mjs` |

### P8.4 Hype vs substance — `hype`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P8.4.1 | Hype score | Each scored ticker gets `evidence` (benchmarks, downloads, stars, releases) and a label: Proven / Promising / All talk / Too new; rules unit-tested on synthetic tickers | `backend/.venv/bin/python -m pytest -q backend/tests/test_hype.py` |
| P8.4.2 | Hype badge in UI | Browser walk: the badge shows on leaderboard rows and ticker pages, with a tooltip saying why | `node web/e2e/hype.mjs` |

### P8.5 Data you can trust — `quality`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P8.5.1 | Spam and duplicate filter | Copies (same repo name, same description, different owners) and star-farm repos are flagged `hidden` and left out of boards; the dev case `*/Gemini-Config-Checker-` collapses to 0 visible | `backend/.venv/bin/python -m pytest -q backend/tests/test_quality.py` |
| P8.5.2 | Source health | `/sources` gives per source the last successful run, items and errors; the ingest runner records it | `backend/.venv/bin/python -m pytest -q backend/tests/test_sources_health.py` |
| P8.5.3 | Status + review pages | Browser walk: `/status` shows each source's freshness; `/review` lists unmatched model names | `node web/e2e/status.mjs` |

## P9 — Global reach, alerts and creators (v1.2–v3, items 6–15)

**In plain language:** open the site to the world. Six languages, more sources (including Chinese models and image communities), and good previews when links are shared. Bring people back: alerts when something they care about happens, a weekly newsletter, charts of how fields change over weeks, and a price tracker with a cost calculator. Give creators a one-click video script, an embeddable widget and a public API. Let people optionally sync their watchlist across devices and vote, without needing an account.

### P9.1 Languages — `intl`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P9.1.1 | Six-language UI | English, हिन्दी, Español, 中文, Português and العربية (right-to-left); a switcher remembered per browser; navigation, headings, buttons, legends, field names and the main page copy come from the catalog (data such as model names stays as published) | `node web/e2e/intl.mjs` |
| P9.1.2 | Translated one-liners | `oneliner_i18n` cache; Claude Haiku translates when a key is set (fake-client test: cached, one call per ticker+language); falls back to English | `backend/.venv/bin/python -m pytest -q backend/tests/test_translate.py` |

### P9.2 More sources — `sources`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P9.2.1 | Civitai (image models) | From the fixture: image-model tickers with download/like signals; live run returns rows | `backend/.venv/bin/python -m pytest -q backend/tests/test_civitai.py` |
| P9.2.2 | ModelScope (Chinese models) | From the fixture: model tickers with download signals | `backend/.venv/bin/python -m pytest -q backend/tests/test_modelscope.py` |
| P9.2.3 | Product Hunt, Replicate, YouTube | Each adapter maps its fixture; each skips cleanly with no key | `backend/.venv/bin/python -m pytest -q backend/tests/test_keyed_sources.py` |

### P9.3 Sharing and search engines — `seo`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P9.3.1 | Preview images, sitemap, metadata | `/t/…/opengraph-image` and digest images render PNGs; `/sitemap.xml` lists tickers; each page has a title + description | `node web/e2e/seo.mjs` |

### P9.4 Alerts — `alerts`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P9.4.1 | Alert rules and evaluator | Rules: new listing in a field, price drop ≥ X %, new benchmark for a watched model, watched model trending; the evaluator fires each once (tests) | `backend/.venv/bin/python -m pytest -q backend/tests/test_alerts.py` |
| P9.4.2 | Delivery | Personal RSS feed per watchlist token (always on); in-browser notifications; Telegram and email sent when configured (fake transports in tests) | `backend/.venv/bin/python -m pytest -q backend/tests/test_delivery.py` |
| P9.4.3 | Alerts UI | Browser walk: create an alert, see it listed, copy its RSS link | `node web/e2e/alerts.mjs` |

### P9.5 Weekly newsletter — `weekly`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P9.5.1 | Weekly digest + sign-up | The weekly job writes the week's top moves (idempotent per ISO week); the page and RSS render it; sign-up stores emails (double opt-in when mail is configured) | `backend/.venv/bin/python -m pytest -q backend/tests/test_weekly.py` |

### P9.6 Trends over time — `trends`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P9.6.1 | Trends API | `/trends` gives per-field momentum and item counts by day, and the top-10 ranks over time (for the race chart) | `backend/.venv/bin/python -m pytest -q backend/tests/test_trends.py` |
| P9.6.2 | Trends page | Browser walk: field chart and animated ranking race render; the race can be paused | `node web/e2e/trends.mjs` |

### P9.7 Prices and cost calculator — `prices`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P9.7.1 | Price history and drops | Price changes become `price` events with old → new values; `/prices` lists recent changes | `backend/.venv/bin/python -m pytest -q backend/tests/test_prices.py` |
| P9.7.2 | Cost calculator | On compare: enter monthly input/output tokens and see each model's monthly cost, cheapest marked; maths unit-tested in the browser walk | `node web/e2e/calculator.mjs` |

### P9.8 Creators — `creator`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P9.8.1 | Script export | `/digest/{day}/script` returns a WN News-style script with sources (Claude when a key is set, template otherwise); test checks structure and that every item cites its source | `backend/.venv/bin/python -m pytest -q backend/tests/test_script.py` |
| P9.8.2 | Embed widget + public API | `/embed` page (iframe-safe, compact live tape + top 5) and `/v1/*` read API with keys and per-key rate limits (429 past the limit) | `backend/.venv/bin/python -m pytest -q backend/tests/test_public_api.py` |

### P9.9 Optional accounts — `accounts`

| Id | Title | Acceptance | Check |
| --- | --- | --- | --- |
| P9.9.1 | Sync code + votes | No email needed: a private sync code moves the watchlist and alerts between devices; one up/down vote per device per ticker | `backend/.venv/bin/python -m pytest -q backend/tests/test_accounts.py` |
| P9.9.2 | Accounts UI | Browser walk: get a sync code, restore it in a fresh browser profile, vote on a ticker | `node web/e2e/accounts.mjs` |
