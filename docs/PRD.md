# PRD — ai-ticker

Approved plan: `docs/Plan.md` (approved 2026-12-14). Context: `docs/Brain.md`.

## Goals
1. One page that shows what is moving in AI right now (models, tools, repos, datasets, papers), ranked by measured traction.
2. Each item explained in one plain sentence, with source and time on every number.
3. Any model compared with its peers on every published benchmark, labelled by source.
4. A daily 60-second digest for people who don't watch live.

## Non-goals (v1)
Accounts, a paid tier, a mobile app, comments, X/Twitter data, investment-style advice or predictions, running our own benchmarks.

## Users and stories
| # | As a… | I want to… | So that… |
|---|---|---|---|
| U1 | builder | see the newest rising models/repos live | I find tools before everyone else |
| U2 | creator | see the day's biggest moves with links and sources | I can script a news video quickly |
| U3 | student | read what a ticker is in one sentence | I understand it without jargon |
| U4 | founder | filter by sector (video, audio, code…) | I watch only my space |
| U5 | anyone | compare a model with similar ones on benchmarks | I choose the right model |
| U6 | anyone | keep a watchlist | I follow the items I care about |
| U7 | busy person | read a daily closing-bell digest (page/RSS) | I stay current in a minute |

## Functional requirements and acceptance criteria
**F1 Ingest.** Adapters for HF, GitHub, HN, arXiv, lab RSS, OpenRouter and Reddit write normalized `tickers`, `signals` and `events`.
- Running one adapter twice on the same input adds no duplicates.
- Each adapter passes its tests on a recorded fixture.
- A live run writes at least one row for each source.

**F2 Score.** The momentum score is computed per sector as described in Brain.md, along with `ch24`, `ch7` and new-listing detection.
- A unit test on synthetic series gives the expected ranking and listing flags.
- Scores are recomputed after every ingest.

**F3 Enrich.** Each ticker gets a sector and a one-liner. Classification is rules-first, with Haiku as an optional fallback.
- The sector rules match a labelled fixture with ≥ 90% accuracy.
- Without an API key, a one-liner is still produced from the source description.

**F4 Benchmarks.** Adapters for AA, Arena, Epoch and HF self-reported evals fill `benchmarks`, with source, setting, `independent` and dates.
- Alias matching links ≥ 90% of the top 100 Arena text models to tickers.
- Unmatched names are listed on the review list.

**F5 Compare.** `/tickers/{id}/peers` returns ≥ 3 peers from the same sector. `/compare?ids=` returns a matrix grouped by category.
- Cells with no data are null and are shown as "not reported".
- Every non-null cell has a source and a date.
- Self-reported and independent scores are never merged.

**F6 API + live.** These endpoints are built as listed in Brain.md:
- `/health`, `/tape`, `/stream` (SSE), `/boards/*`, `/tickers/{id}`, `/search`, `/compare`, `/digest/*`, and the secret-protected `POST /ingest/run`.

Acceptance:
- Each endpoint has a pytest against a seeded test database.
- The SSE stream emits a newly inserted event within 15 s.
- `/ingest/run` without the secret returns 401.

**F7 Terminal UI.** Pages:
- home: tape, boards, sector heatmap;
- ticker page: chart, one-liner, events, "vs peers" strip;
- compare;
- search;
- watchlist (localStorage);
- digest.

Acceptance:
- A browser walk of every page shows 0 console errors.
- The tape updates without a reload.
- The source badge and timestamp are visible on every number.
- It works at 390 px width.

**F8 Digest.** A daily job writes the top 10 moves to `digests`. The page and RSS render them.
- Running the job twice in one day doesn't create a duplicate.
- The RSS output validates as XML.

**F9 Attribution.** The footer and the compare page credit AA (with a link), Epoch (CC-BY) and Arena.
- The credits are visible in the browser walk.

## Non-functional requirements
- **Performance:** home LCP < 2.5 s on a Vercel preview (Lighthouse, mobile). API p95 < 300 ms on cached boards.
- **Freshness:** a new HF/GitHub trend is on the tape ≤ 15 min after it appears at the source, apart from scheduler delays, which are logged.
- **Cost:** free tiers only, except optional Haiku calls, which are at most one per new ticker.
- **Honesty:** no invented numbers, and every value can be traced to a source row.
- **Security:** secrets only in env vars, the ingest endpoint behind a secret, and no user data stored.
- **Lean:** dependencies limited to the Gap Analysis list.

## Metrics (checked in P7)
- ≥ 6 sources ingesting on schedule
- ≥ 500 tickers across ≥ 6 sectors after 7 days
- LCP < 2.5 s
- the digest present every day for 7 days
- alias match rate ≥ 90% on the top 100 models

## v1.1–v3 additions (approved 2026-12-14)
| # | Feature | Acceptance (summary; full tests in plan/TASKS.md P8–P9) |
|---|---|---|
| F10 | Try-it panel | Every ticker says how to try it, what it costs and whether commercial use is allowed, in plain words |
| F11 | Use-case finder + collections | A plain request returns a ranked shortlist with reasons; ≥ 8/10 on a fixture of real requests |
| F12 | Company pages | Every lab has a page with a dated release timeline |
| F13 | Hype vs substance | Proven / Promising / All talk / Too new, with the evidence shown |
| F14 | Data quality | Spam and copies are hidden; each source shows its freshness |
| F15 | Languages | 6 UI languages, including right-to-left Arabic; translated one-liners when a key is set |
| F16 | More sources | Civitai, ModelScope live; Product Hunt, Replicate, YouTube when keys are set |
| F17 | SEO + sharing | Preview images, sitemap and metadata on every page |
| F18 | Alerts | Rules fire once; personal RSS always, plus in-browser, Telegram and email when configured |
| F19 | Weekly newsletter | One digest per ISO week; sign-up with double opt-in |
| F20 | Trends | Field charts over time and a ranking race |
| F21 | Prices + calculator | Price-change events; monthly cost per model for the user's usage |
| F22 | Creators | Script export with sources; embed widget; keyed public API with rate limits |
| F23 | Optional sync | Sync code moves the watchlist and alerts between devices; one vote per device |

**Design rule for all of these:** one idea per panel. Every number has a plain-words label and a source. Gradients are used for emphasis (hero, stat cards, bars), never behind body text.
