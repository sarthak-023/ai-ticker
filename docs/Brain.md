# Brain — ai-ticker

The context file to reload. Keep it current.

## One-liner
A live stock-market-style terminal for AI models, tools and open-source repos, priced by measured traction.

## Decisions (with date)
- 2026-12-14: Momentum-market approach (Ideation option B).
- 2026-12-14: Public, free, no login in v1 (assumed); watchlist in localStorage.
- 2026-12-14: "Live" = ingest every ~10 min + push to browser (SSE, polling fallback). Free sources don't allow true real-time.
- 2026-12-14: Ingest scheduling = GitHub Actions cron (or the local PM2 worker), **not** Vercel Cron: Hobby Vercel Cron allows once per day only (see Gap Analysis).
- 2026-12-14: LLM (Claude Haiku 4.5) for one-liners + digest text only; optional, cached, rule-based fallback.
- 2026-12-14: X/Twitter excluded (paid API).
- 2026-12-14: Papers come from HF daily papers, not the raw arXiv RSS. The raw feed for cs.AI+CL+CV+LG had 858 papers in one day (measured), which would flood the tape and has no traction signal; HF daily papers are arXiv papers with upvotes.
- 2026-12-14: **Compare feature added** (user request): every model page shows its peers side by side with all available benchmarks. Benchmarks come only from published sources, each labelled with its source, date and whether it is independent or self-reported. No mixing of scores run under different settings in one column.

- 2026-12-14: Production ingest runs `python -m app.ingest` directly in GitHub Actions against Neon (no serverless time limit). `POST /ingest/run` exists for other schedulers.
- 2026-12-14: Artificial Analysis scores come from OpenRouter's public models API (`benchmarks.artificial_analysis`, 228 models); a direct AA key is optional.
- 2026-12-14: Closed models with no public traction signals (no stars/downloads/mentions) get no momentum score; their pages say so.
- 2026-12-14: Hugging Face `/api/trending` accepts limit ≤ 20 per type (30 returns 400), so a second call fetches the top 100 models by trending score.

- 2026-12-14: Deployed. Web: https://ai-ticker.vercel.app (Vercel project `ai-ticker`, root `web/`). API: https://ai-ticker-api.vercel.app (Vercel project `ai-ticker-api`, root `backend/`, FastAPI as a Python function, `api/index.py`). DB: Neon `ai-ticker-db`, free plan, created via the Vercel Marketplace and connected to `ai-ticker-api` (DATABASE_URL in its env; pulled to the git-ignored `.env`).

## Sources
| Source | Signals | Access |
|---|---|---|
| Hugging Face Hub | trending models/datasets/spaces; downloads, likes, pipeline_tag | `https://huggingface.co/api/trending`, `/api/models?sort=trendingScore&direction=-1&limit=100` (no key) |
| GitHub | stars, star velocity, releases of AI repos | REST search + repo API (token) |
| Hacker News | stories/points/comments mentioning AI items | Algolia `hn.algolia.com/api/v1` (no key) |
| Reddit | posts in AI subreddits | JSON/OAuth API (assumed OK at low volume) |
| Papers (arXiv) | arXiv papers picked for HF daily papers, with upvotes, linked repo and stars | `huggingface.co/api/daily_papers` (no key) |
| Lab blogs | official releases | RSS where available |
| OpenRouter | new models, prices | public models API |
| Artificial Analysis | intelligence / coding / math indices, speed, latency, price; text-to-image ELO | free API (key), **attribution required** |
| Arena (ex-LMArena) | human-preference Elo: text, vision, image, video… | HF dataset `lmarena-ai/leaderboard-dataset` (`latest` + `full` splits) |
| Epoch AI Benchmarking Hub | per-benchmark scores (e.g. GPQA, SWE-bench, FrontierMath) | CSV/ZIP download, CC-BY (external data keeps its own licence) |
| HF model cards | self-reported evals (`model-index`) | Hub API; shown as **self-reported** |

## Sectors
LLM · image · video · audio/voice · code · agents/tools · robotics · datasets · research (papers).
Sector from HF `pipeline_tag`, GitHub topics, then keyword rules; LLM only for unclassified items.

## Momentum score (v1, to be tuned)
For each ticker and metric m (stars, downloads, likes, mentions):
`velocity_m = Δvalue over 24h`; `z_m = (log1p(velocity_m) − μ_sector) / σ_sector`.
`score = Σ w_m · z_m` (initial w: stars 0.35, downloads 0.30, likes 0.15, mentions 0.20).
`change_24h` = score now vs 24 h ago, shown as %.
**New listing** = the first time a ticker enters the top N of its sector or passes an absolute threshold.

## Compare (peers + benchmarks)
- **Peers** = same sector + same task, then nearest by (open/closed, parameter size class, price band, overall index). The user can add or remove peers; the URL holds the set (`/compare?ids=a,b,c`).
- **Table:** rows = benchmarks grouped (reasoning, coding, math, knowledge, multimodal, speed, price, human preference); columns = models; best per row highlighted; empty cell = "not reported", never guessed.
- **Each cell** shows the source badge (AA / Arena / Epoch / self-reported) and the date; hovering shows the eval setting.
- **Non-LLM sectors:** image/video use Arena + AA arena Elo where available; others show only what sources publish.
- **Hard part:** matching model names across sources. A `model_aliases` table, filled by rules and reviewed by hand, with unmatched names listed on an admin page.

## Data model sketch (Neon Postgres)
- `tickers(id text pk, kind, sector, name, symbol, urls jsonb, source_ids jsonb, oneliner, licence, is_open bool, first_seen, score, ch24, ch7, updated_at)`
- `signals(ticker_id, source, metric, value double, ts)`; index (ticker_id, metric, ts)
- `events(id, ticker_id, type[release|trend|listing|mention|paper], title, url, source, ts)`; index ts desc
- `benchmarks(ticker_id, benchmark, score, unit, source, setting, independent bool, measured_at, fetched_at)`
- `model_aliases(alias, source, ticker_id, confirmed bool)`
- `digests(date pk, items jsonb, text)`
- `tasks(id, parent, title, acceptance, component, status, updated_at)`

## API sketch (FastAPI)
- `GET /health`
- `GET /tape?since=<ts>&limit=` gives the latest events
- `GET /stream` gives SSE of new events
- `GET /boards/{gainers|losers|new|talked}?sector=`
- `GET /tickers/{id}` gives the ticker, signal series and events
- `GET /search?q=`
- `GET /tickers/{id}/peers` gives suggested similar models
- `GET /compare?ids=a,b,c` gives the benchmark matrix with source and date per cell
- `GET /digest/{date|today}`, plus `/digest.rss`
- `POST /ingest/run` (secret-protected; called by the scheduler)

## Risks
- **Rate limits and terms of service** (GitHub, Reddit). Mitigate with caching, tokens and low frequency.
- **Matching the same item across sources** (an HF model and a GitHub repo for the same thing). v1 matches on exact URL links and explicit cross-references; fuzzy merging comes later.
- **SSE on serverless** has time limits. The client reconnects, with polling as the fallback.
- **Cold start**: no source exposes history. GitHub's stargazer list (`/repos/{r}/stargazers`) returned 404 for every repo tried on 2026-12-14, and HF has no download history. Charts fill from our own 10-minute runs; until a ticker has a 20-hour-old point, star/download/like velocity uses value ÷ age in days as a proxy.
- **Benchmark trust:** self-reported numbers are often run under different settings. Label them, keep them separate from independent ones, and never average across sources.
- **Licences:** AA requires attribution and Epoch is CC-BY. Both are credited in the footer and on the compare page.
- **LLM cost**: one call per new ticker only, cached.

## Glossary
- **Ticker:** one tracked model/tool/repo/dataset.
- **Tape:** the live event feed.
- **Listing:** a ticker appearing on the boards for the first time.
- **Closing bell:** the daily digest.
