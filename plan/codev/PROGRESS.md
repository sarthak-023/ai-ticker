# Progress — ai-ticker co-development

## 2026-12-15 — arc opened (Talha)

Talha joined ai-ticker as co-developer (push as TalhaKhan-WN). After a read-through and a security audit (12 findings,
notes vault), this arc was opened to track the joint work: 5 tracks, 10 stages, 33 seed leaves, every leaf with an
owner, an origin and a runnable check (or `human`).

Sarthak's `plan/plan.py` gained an opt-in **ledger mode** for this arc: state is `TASKS.md` + `ledger.jsonl`, `tasks.db`
is a rebuilt cache, tasks keep a stable uid so two people adding the same id on separate branches merge cleanly (the
later one is renumbered), plus `cancel`, `add --from <spike>`, tracks and stages added mid-arc, and a Growth table.
Default mode is unchanged: the P1–P9 mirror, tree and component rollup are byte-identical before and after.

Next: Sarthak reviews the PR and the runbook (T0.1.3); Talha starts T1.1.1 and T1.2.x (the two audit findings anyone
can trigger today).

## 2026-12-15 — hardening: audit items 1–7, 10, 11 (Talha)

**15 leaves ticked, each by running its check** (T1.1.1, T1.2.1, T1.2.2, T1.2.4, T1.3.1, T1.4.1, T1.4.2, T1.5.1, T1.5.2,
T1.6.1, T1.6.2, T1.8.5, T2.2.1–T2.2.3). Four leaves were added on the way (T1.2.4, T1.8.5, T2.2.3, T2.2.4): the plan grew.
- **Stream:** polls no faster than every 2 s and ends by 55 s; the browser reconnects.
- **Anonymous writes:** 20 new devices per address per hour (addresses kept only as a keyed hash, one day); 50 alert rules
  per device; votes from devices younger than 24 h are saved but counted later (the voter still sees theirs).
- **Keys and errors:** the YouTube key travels in a header; stored source errors keep type, status and host only;
  Telegram/email failures no longer print the bot token's URL.
- **Email:** alert emails wait for a confirm link; one confirmation email per address per hour (newsletter and alerts
  together); unsubscribe route and link; a stop link in every alert email. The old newsletter confirm link pointed at
  the web site (`/api/...`, no such route): links now use `PUBLIC_API_URL`.
- **Device token** only in the `X-Device-Token` header; the personal RSS feed has its own code (`feed_token`).
- **Public API rate limit** counted in Postgres (`api_hits`), shared across processes.
- **Admin routes:** `/review/*` needs the ingest secret (the web reads it server-side); `/docs` off in production.
- **Web security headers:** CSP, nosniff, referrer and permissions policies; framing only for `/embed`.
- README, MIT licence, SECURITY.md, Dependabot config, complete `.env.example`.

Checks: 106 backend tests (94 + 12 new); web build; local browser walk of 7 pages with 0 console errors, alert creation,
voting and the review list working through the new headers; migration 006 tested on existing rows.

Open for Sarthak (admin or Vercel): T1.6.3 env vars, T1.8.1–T1.8.3 GitHub security settings, T2.2.4 About link.
T1.7.1 ticks once the live site serves the headers.

## 2026-12-15 — workflows hardened; hardening re-opened onto main as PR #3 (Talha)

T1.8.4 ticked: both workflows get a read-only token (`permissions: contents: read`) and pin their actions to commit
SHAs (same major versions; Dependabot proposes upgrades). T1.7.2 stays open: the Next.js 15 Dec security release is not
on npm yet (newest 16.5.1). Everything left in T1 needs admin or Vercel access (T1.6.3, T1.8.1–3) or a deploy (T1.7.1).
Sarthak merged PR #1 into `main`, then PR #2 into its stacked base `talha/codev-phasedoc`, so the hardening never
reached `main`. PR #3 (`talha/hardening` → `main`) brings it there. Vercel's Git deployments fail on every commit,
including ones from before this arc (e.g. `13dac28`), so a merge does not deploy by itself: Sarthak deploys and runs
migration 006 on Neon.
