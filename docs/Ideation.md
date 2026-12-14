# Ideation — ai-ticker

## The prompt (Step 0)
```
PROJECT: ai-ticker (working name)
IDEA: A live, stock-market-style terminal for the AI world. Every model, tool and open-source
  repo is a "ticker" with a momentum price built from real signals (GitHub stars/day, Hugging Face
  downloads + likes, HN/Reddit mentions, new releases). A live tape streams events, with top gainers,
  new listings, sector boards and a plain-English one-liner per item.
USERS: builders, students, creators, founders who want to stay current without 20 sources
  (assumed: public, free, no login in v1).
PROBLEM: AI news is scattered (X, HF, GitHub, arXiv, lab blogs, Reddit, HN); hype is hard to tell from traction.
CORE FEATURES: live tape · tickers + momentum score · market boards per sector · ticker page ·
  daily "closing bell" digest · search + localStorage watchlist · every number cites source + time ·
  **compare: each model vs its similar models with all known benchmarks (added 2026-12-14)**.
OUT OF SCOPE (v1): login, paid tier, mobile app, comments, X/Twitter (paid API), advice/predictions.
STACK: Next.js (Vercel) · FastAPI · Neon Postgres · GitHub→Vercel CI · PM2 locally.
SUCCESS: ≥6 sources on schedule; new trend on tape ≤15 min after visible at source;
  ≥500 tickers across ≥6 sectors after week 1; LCP < 2.5 s; digest generated daily.
```

## Problem
Someone who wants to know "what moved in AI today" has to check Hugging Face trending, GitHub trending, Hacker News, several subreddits, arXiv, a dozen lab blogs and X. Each shows a different slice, none ranks by real traction, and none explains items in plain words.

## Users
- **Builders** looking for the new model/repo to use.
- **Creators** (e.g. WN News) looking for the day's stories with sources.
- **Students and founders** who want the big picture in a minute.

## Approaches considered
| Option | What | Pros | Cons |
|---|---|---|---|
| A. News aggregator | Pull RSS/headlines into one feed | Fast to build | Same noise as everywhere; no ranking; no "market" feel |
| B. **Momentum market (chosen)** | Each item is a ticker; price = normalized traction signals; tape = events | Honest ranking, "gainers" and "new listings" are meaningful, stock-market UX the user asked for | Needs time-series storage and a scoring model |
| C. LLM-curated digest only | An LLM reads sources and writes a daily summary | Very readable | Not live; trust depends on the LLM; costs per run |

## Choice and why
**B, with a little of C**: the market is built from measured numbers (trust, liveness), and an LLM only writes a cached one-liner per new ticker plus the daily digest text. This matches the "stock market for AI" picture and stays honest: every number traces to a source and time.
