# Gap Analysis — ai-ticker

Checked 2026-12-14 with web search. The project is new (empty repo), so "current" means what's installed on this machine, or the house default.

| Area | Current / default | Latest (verified) | Gap | Action |
|---|---|---|---|---|
| Next.js | house default | 16.5.0 (4 Dec 2026); scheduled security release on **15 Dec 2026** | none | Use 16.5.x. **Take the 15 Dec security patch before any prod deploy.** |
| Node.js | local v24.21.0 (LTS "Krypton") | v26 became LTS in Oct 2026 (26.13.0); v24 still LTS | minor | Keep v24 locally (supported). Set Vercel to Node 24 to match local, and plan the move to 26. |
| Python | local 3.12.3 | 3.14.11 / 3.15.3 (8 Dec 2026) | outdated-ish | Use 3.12 in `backend/.venv` for v1 (supported). Consider uv-managed 3.14 later. |
| FastAPI | house default | 0.165.x (early Dec 2026) | none | Pin the latest at install. |
| Postgres driver | house default | psycopg 3.3.x | none | `psycopg[binary]` 3.3, no ORM (lean SQL + a tiny migration runner). |
| Neon | house default | — | none | One project, a `main` branch, and a dev branch for previews. |
| Scheduler | (would be Vercel Cron) | Hobby Vercel Cron: **once per day minimum** | **blocking** for "live" | **Deviation:** run ingest every 10 min from GitHub Actions `schedule` calling `POST /ingest/run` (best-effort timing). Locally, a PM2 worker. Vercel Cron only for the daily digest. |
| PM2 | installed | — | none | `ecosystem.config.js` with `ai-ticker-api` and `ai-ticker-worker` on registered free ports. |
| HTTP client | — | — | — | `httpx` (already a FastAPI test dependency). No `requests`. |
| Feeds | — | — | — | `feedparser` for RSS/arXiv (one small dependency). |
| Charts | — | — | avoid heavy | Hand-rolled SVG sparklines/line charts. No chart library in v1. |
| Styling | — | — | — | Tailwind (comes with create-next-app). No component kit. |
| LLM | none | Claude Haiku 4.5 (`claude-haiku-4-5-20251001`) | optional | `anthropic` SDK. Only used if `ANTHROPIC_API_KEY` is set. |
| Benchmark data | — | AA free API (attribution); Arena HF dataset; Epoch CSV (CC-BY) | new | Read the Arena dataset as JSON over HF's dataset viewer API, and Epoch's CSV with stdlib `csv`. **No `datasets`/`pandas`/`pyarrow` dependency.** |
| Tests | — | — | — | pytest + recorded JSON fixtures per adapter. Playwright via agent-browser for UI checks. |

## Flagged
- **Benchmark licences:** attribution is required for Artificial Analysis and Epoch (CC-BY). Arena's leaderboard has no public API, so we use its official HF dataset, not scraping.
- **Vercel Cron frequency** is the one real gap. It is solved by the GitHub Actions schedule (free on public repos; GitHub may delay scheduled runs at busy times).
- **Next.js security release on 15 Dec.** Pin after it ships.
- **No ORM, no chart library, no state library.** Every dependency above earns its place.

Sources: [Next.js versions](https://www.versio.io/en/product-release-end-of-life-eol-vercel-nextjs.html) · [Next.js Dec 2026 security release](https://nextjs.org/blog/upcoming-nextjs-security-release-december-2026) · [FastAPI release notes](https://fastapi.tiangolo.com/release-notes/) · [Node.js releases](https://nodejs.org/en/about/releases/) · [Python 3.14.11](https://www.python.org/downloads/release/python-31411/) · [psycopg](https://pypi.org/project/psycopg/) · [Vercel Cron usage & pricing](https://vercel.com/docs/cron-jobs/usage-and-pricing) · [Artificial Analysis API](https://artificialanalysis.ai/api-reference) · [Arena leaderboard dataset](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset) · [Epoch AI data](https://epoch.ai/benchmarks/use-this-data) · [HF Hub API](https://huggingface.co/docs/hub/api)
