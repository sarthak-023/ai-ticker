# Plan — ai-ticker

Status: **waiting for approval (plan gate).** Stages 5–8 (PRD, task DB, phasedoc, development) start only after the OK.

| Phase | Summary |
|---|---|
| **P1 Foundation** | Repo + GitHub remote, a Next.js 16.5 app (`web/`), FastAPI (`backend/`, venv), the Neon schema with migrations, and a PM2 ecosystem. `/health` live locally, and a preview deploy on Vercel. |
| **P2 Ingest** | One adapter per source, writing normalized `events` + `signals`, idempotent, with tests on recorded fixtures. Order: HF → GitHub → HN → arXiv → lab RSS → OpenRouter → Reddit. |
| **P3 Score + enrich** | Momentum z-score per sector, 24h/7d change, listing detection, the sector classifier, Haiku one-liners (optional) and a backfill so charts aren't empty. |
| **P4 Benchmarks + compare** | Adapters for Artificial Analysis, the Arena HF dataset, the Epoch CSV and HF self-reported evals, writing to `benchmarks`. Alias matching (rules + a review list), the peer finder, and `/compare` with source and date on every cell. |
| **P5 API + live** | The REST endpoints from Brain.md, an SSE `/stream` with a polling fallback, response caching, and the `POST /ingest/run` endpoint called by the GitHub Actions 10-minute schedule. |
| **P6 Terminal UI** | Dark trading-terminal look: scrolling tape, gainers/new/talked boards, a sector heatmap, ticker pages with SVG charts and a "vs peers" strip, a compare page (pick models, grouped benchmark table, best per row, source badges), search, and a localStorage watchlist. Every number shows its source and time. |
| **P7 Digest + ship** | A daily closing-bell job (Vercel Cron, daily), a digest page and RSS, the production deploy, and checks against the success metrics (sources, latency ≤ 15 min, ≥ 500 tickers, LCP < 2.5 s). |

| **P8 Useful for newcomers** | Try-it panel (how to try, cost, licence in plain words), use-case finder and collections, company pages, hype-vs-substance badge, spam/duplicate filter and source status. |
| **P9 Global reach, alerts, creators** | Six languages, more sources (Civitai, ModelScope, Product Hunt, Replicate, YouTube), share previews + sitemap, alerts (RSS, in-browser, Telegram, email), weekly newsletter, trend charts, price tracker + cost calculator, script export, embed widget + public API, sync code + votes. |

P8–P9 approved by the user on 2026-12-14 (items 1–15 of the follow-up list).

Key deviation from the house stack: ingest is scheduled by GitHub Actions (or local PM2), not Vercel Cron. See Gap Analysis.
