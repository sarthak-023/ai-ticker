# ai-ticker

**A live, stock-market-style terminal for the AI world.** Every model, tool, open-source repo, dataset and paper is a *ticker*, priced by measured traction rather than hype. Open one page to see what is rising right now, read what each thing is in one plain sentence, and compare any model with its peers on every published benchmark.

**Live:** https://ai-ticker.vercel.app · **API:** https://ai-ticker-api.vercel.app · **Licence:** [MIT](LICENSE) · **Security:** [SECURITY.md](SECURITY.md)

## What it does

- **Live tape and boards.** New releases, trends, listings, mentions, papers and price changes stream in, with top gainers, new listings and the most-discussed items, plus a heatmap by sector.
- **A momentum "price".** For each item, the last 24 hours' growth in stars, downloads, likes and mentions, compared only with items in the same sector (video models with video models). Every number shows its source and time.
- **Compare.** Any model next to its closest peers on every published benchmark: Artificial Analysis (via OpenRouter), Arena, Epoch AI and the labs' own model cards (marked self-reported). A gap says "not reported"; nothing is guessed or averaged across sources.
- **For newcomers.** How to try each item, what it costs, whether you can use it at work, a plain-language finder ("clone a voice"), company pages, and labels for items that are loud with nothing behind them.
- **Stay current.** A daily closing-bell digest, a weekly newsletter, personal alerts (RSS, browser, optional Telegram or email), trends over time, a price tracker with a cost calculator.
- **For creators and developers.** A video-script export, an embeddable widget and a keyed public API.
- **Six languages**, including right-to-left Arabic. No account needed: a watchlist and alerts live in your browser, with an optional sync code.

## How it works

```
public sources ──► ingest ──► Neon Postgres ──► score + enrich ──► FastAPI ──► Next.js terminal
(HF, GitHub, HN,   (every run,    (tickers,        (momentum,         (REST +      (web, Vercel)
 lab blogs, ...)   idempotent)     signals, events) sectors, one-liners) live stream)
                                     ▲
                benchmarks (AA, Arena, Epoch, model cards) ── name matching ── compare
```

| Part | Where | Stack |
|---|---|---|
| Backend: ingest, scoring, API | `backend/` | Python 3.12, FastAPI, psycopg 3 with plain SQL (no ORM), migrations in `backend/migrations/` |
| Web | `web/` | Next.js 16, React 19, Tailwind; hand-drawn SVG charts |
| Database | Neon (production), any Postgres 16+ locally | |
| Deploy | Vercel: `ai-ticker` (web, root `web/`) and `ai-ticker-api` (Python function, root `backend/`) | Vercel Cron runs ingest, benchmarks and the digest daily |
| Plans | `plan/` (build arc P1–P9), `plan/codev/` (co-development arc) | phasedoc task lists with a runnable check per task |

Design decisions, data sources and the data model are in [`docs/Brain.md`](docs/Brain.md); requirements in [`docs/PRD.md`](docs/PRD.md).

## Run it locally

You need Python 3.12, Node 24 and a Postgres 16+ database (local or Docker).

```bash
cp .env.example .env            # then set DATABASE_URL (and anything optional you want)

# Backend on :7110
cd backend
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/python -m app.migrate                  # create or upgrade the tables
.venv/bin/python -m app.ingest                   # one run of every source (--bench for benchmarks, --digest for the digest)
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 7110

# Web on :7111 (another terminal)
cd web && npm ci
NEXT_PUBLIC_API_URL=http://127.0.0.1:7110 npm run dev
```

Check: `curl 127.0.0.1:7110/health` returns `{"ok":true}`; open http://127.0.0.1:7111. API docs are at `/docs` (local only). Both can also run under PM2: `pm2 start ecosystem.config.js` (build the web app first with `npm run build`).

Before changing web code, read [`web/AGENTS.md`](web/AGENTS.md): Next.js 16 has breaking changes.

### Configuration

Every setting is listed with a comment in [`.env.example`](.env.example). Only `DATABASE_URL` is required; each optional source, the AI writing and the alert delivery switch on when their keys are set and skip cleanly otherwise.

## Tests

```bash
# Backend: 100+ tests on recorded fixtures (no network). Needs a throwaway Postgres:
TEST_DATABASE_URL=postgresql://USER:PASS@127.0.0.1:5432/DB backend/.venv/bin/python -m pytest -q backend/tests
plan/codev/checks/pytest.sh                      # or: starts a throwaway Postgres in Docker for you

# Plan script (ledger mode)
python3 -I plan/test_plan_ledger.py

# Web
cd web && npm run build
```

CI (`.github/workflows/ci.yml`) runs the backend tests and the web build on every push and pull request.

## Status

Live and in active development. The build arc P1–P9 is done ([`plan/BUILDPLAN.md`](plan/BUILDPLAN.md)); co-development continues in [`plan/codev/`](plan/codev/PLAN.md): hardening, live data every 10 minutes, and bringing Model Hub (a local AI models dashboard) into ai-ticker. Data currently refreshes about once a day.

## Contributing

Work happens on branches and pull requests; CI must pass and another maintainer reviews. Tasks are tracked in the co-development plan: `./plan/codev/plan tree` shows them, `./plan/codev/plan tick <id>` runs a task's check and marks it done only if it passes. See [`plan/codev/PLAN.md`](plan/codev/PLAN.md).

## Security

Please report vulnerabilities privately, never in a public issue: see [SECURITY.md](SECURITY.md).

## Licence and data

The code is released under the [MIT licence](LICENSE). Data shown on the site keeps its own terms: benchmarks from [Artificial Analysis](https://artificialanalysis.ai/) (attribution required), [Epoch AI](https://epoch.ai/benchmarks) ([CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/)) and the [Arena leaderboard dataset](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset); activity from Hugging Face, GitHub, Hacker News, OpenRouter, Reddit, Civitai, ModelScope and the labs' own feeds. Each is credited on the site.

Maintainers: [@sarthak-023](https://github.com/sarthak-023) (owner) and [@TalhaKhan-WN](https://github.com/TalhaKhan-WN).
