# Plan of record — ai-ticker

*A live stock market for AI: what's moving, what it is, and how it compares.*
Internal, builders only. Opened 2026-12-14. Authored task list: `plan/TASKS.md`.
Live status: `plan/BUILDPLAN.md` and the cockpit on `127.0.0.1:7108`.
Product docs: `docs/Ideation.md`, `docs/Brain.md`, `docs/Gap Analysis.md`, `docs/Plan.md`, `docs/PRD.md`.

## The one-sentence goal

Anyone can open one page and see, live and with sources, which AI models, tools, repos and datasets are rising. They can read what each one is in a sentence and compare any model with its peers on every published benchmark.

## P1 — Foundation

Set up the empty building, with no features yet. A website project, a small server project and a database with the right tables. A way to start everything on this computer with one command, and the online links: GitHub for the code, Neon for the database, Vercel for the website. At the end, the site shows a blank board and the server answers "I'm alive".

## P2 — Ingest

Build the readers that go out to the public AI sources every few minutes and bring back what is new. These are Hugging Face, GitHub, Hacker News, arXiv, the AI labs' blogs, OpenRouter and Reddit. Each one turns what it finds into the same simple shape: a "ticker" (the thing), "signals" (its numbers right now, such as stars or downloads) and "events" (something happened). Running a reader twice never creates duplicates.

## P3 — Score and enrich

Turn the raw numbers into a "price". For each item we look at how fast it is growing today (new stars, downloads, likes, mentions) compared with others in the same field, so a video model is compared with video models. That gives a score, its change over a day and a week, and "new listing" when something shows up for the first time. Then each item gets a sector label and a one-sentence plain-English description.

## P4 — Benchmarks and compare

Collect published test results for models from independent scorekeepers (Artificial Analysis, Arena's human-vote rankings, Epoch AI) and from labs' own model cards, marked as "self-reported". The tricky part is that each source spells model names differently, so we keep a list of name matches and show unmatched names for a person to fix. Then, for any model, we find its closest peers and build a side-by-side table where every number shows its source and date, and gaps say "not reported".

## P5 — API and live updates

Open the doors so the website can ask for data. One address for each view: the live tape, the boards, a ticker, search, compare and the digest. Plus a live channel that pushes new events to open browsers without a reload. The scheduler (GitHub Actions every 10 minutes) calls a protected address to start a data run.

## P6 — Terminal UI

The screen people actually see, a dark trading terminal. A scrolling tape of what just happened, boards for top gainers, new listings and most talked about, and a heatmap by sector. Each item's page has its chart, its one-line explanation and a "vs similar models" strip. A compare page lines models up on every benchmark. Plus search, a personal watchlist kept in the browser, and credits to the data sources.

## P7 — Digest and ship

The "closing bell". Once a day we write down the ten biggest moves, put them on a page and in an RSS feed, then publish the whole thing on Vercel and check it against the goals we set: enough sources, fresh enough, enough items, fast enough.

## P8 — Useful for newcomers (v1.1, items 1–5)

Make every item answer the questions a newcomer actually has. What is it, how do I try it, what does it cost, and can I use it at work? Let people say what they want to do ("clone a voice", "code on my laptop") and get a short list. Give every AI company its own page with all its releases. Warn when something is loud but has nothing behind it. Clean out spam and copies so the lists can be trusted.

## P9 — Global reach, alerts and creators (v1.2–v3, items 6–15)

Open the site to the world. Six languages, more sources (including Chinese models and image communities), and good previews when links are shared. Bring people back: alerts when something they care about happens, a weekly newsletter, charts of how fields change over weeks, and a price tracker with a cost calculator. Give creators a one-click video script, an embeddable widget and a public API. Let people optionally sync their watchlist across devices and vote, without needing an account.

