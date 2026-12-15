# ai-ticker co-development — phasedoc task list

Arc opened 2026-12-15 by Talha, co-developing with Sarthak (owner). Sarthak's build arc P1–P9 stays in `plan/` and is
not repeated here; its open leaves (P5.2.2, P6.1.7, P7.2.x) are his.

**This arc is explorative and additive.** Phases are open-ended *tracks*. Only seed leaves are written here; the plan
grows through `./plan/codev/plan add`, and a growing plan is the design, not slippage.
- A **spike** leaf is an exploration. Its check is `plan/codev/checks/spike.sh <id>`: a findings note
  `plan/codev/spikes/<id>.md` with a Question, an Outcome and New leaves. Leaves it produces are added with `--from <id>`.
- Every leaf has an **owner** (Talha or Sarthak) and an **origin** (seed, audit <n>, review, spike <id>, idea, P1–P9 id).
- State lives in `ledger.jsonl` (one JSON line per change, merges cleanly in git). `tasks.db` is a rebuilt cache.
- Never edit leaves below by hand once the arc runs: add new ones, cancel old ones (`plan cancel <id> "<why>"`).

Seeded: 2026-12-15

Ids: tracks `T0`…, stages `T1.2`, leaves `T1.2.3`, natural order (T10 after T9). Component keys (lowercase letters):
`collab`, `sources`, `ingest`, `score`, `api`, `live`, `alerts`, `weekly`, `accounts`, `ui`, `modelhub`, `infra`, `docs`.
Checks run from the repository root. `pytest.sh` uses `$TEST_DATABASE_URL` or a throwaway Postgres (Docker).
`human` means a person approves (`plan approve <id>`).

## T0 — Co-development groundwork

**In plain language:** set up how two people work on one codebase without stepping on each other. A shared task
list that both can change at the same time (the ledger), Sarthak's original plan left exactly as it was, a shared
notes vault, and agreement on branches and reviews.

### T0.1 Working together — `collab`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T0.1.1 | Ledger-mode plan script works for two people | Talha Khan | seed | the 7 ledger tests pass, including two people adding the same id and merging | `python3 -I plan/test_plan_ledger.py` |
| T0.1.2 | Sarthak's P1–P9 arc unchanged by ledger mode | Talha Khan | seed | the mirror regenerated from `plan/tasks.db` is identical to the committed `plan/BUILDPLAN.md` | `t=$(mktemp -d) && cp plan/tasks.db $t/ && env -i PATH="$PATH" PHASEDOC_DB=$t/tasks.db PHASEDOC_MIRROR=$t/B.md python3 -I plan/plan.py mirror && cmp $t/B.md plan/BUILDPLAN.md` |
| T0.1.3 | Workflow agreed: branches, PRs, ledger, who does what | Sarthak | seed | Sarthak approves the co-development runbook in the notes vault | `human` |
| T0.1.4 | Shared notes vault reachable by both | Sarthak | seed | Sarthak is a collaborator on `TalhaKhan-WN/ai-ticker-vault-notes` | `plan/codev/checks/github.sh notes` |
| T0.1.5 | Talha's cockpit serves this arc | Talha Khan | seed | `127.0.0.1:7331/healthz` answers 200 on Talha's machine | `curl -fsS http://127.0.0.1:7331/healthz` |

## T1 — Hardening

**In plain language:** close the holes found in the security audit of 2026-12-15 (notes vault, "Reference - Security
Audit 2026-12-15"). First the two anyone can trigger today: an endless live stream and unlimited anonymous writes.
Then the ones that go live when email or the YouTube key is switched on. Each fix ships with the test that proves it.

### T1.1 Live stream limits — `live`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T1.1.1 | Stream polls at most every 2 s and ends within 55 s | Talha Khan | audit 5 | `test_stream_bounds` passes: poll below 2 is refused, timeout 0 still ends by 55 s | `plan/codev/checks/pytest.sh tests/test_stream.py::test_stream_bounds` |

### T1.2 Anonymous write limits — `accounts`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T1.2.1 | Device creation limited per IP address | Talha Khan | audit 4 | `test_device_rate_limit` passes: the 21st device from one IP within an hour gets 429 | `plan/codev/checks/pytest.sh tests/test_accounts.py::test_device_rate_limit` |
| T1.2.2 | At most 50 alert rules per device | Talha Khan | audit 4 | `test_rule_cap` passes: rule 51 gets 400 | `plan/codev/checks/pytest.sh tests/test_alerts.py::test_rule_cap` |
| T1.2.3 | Spike: how should votes resist stuffing? | Talha Khan | audit 4 | findings note weighs device age, IP limits and a challenge, with Sarthak's choice | `plan/codev/checks/spike.sh T1.2.3` |

### T1.3 Source error hygiene — `sources`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T1.3.1 | YouTube key sent as a header; source errors keep only type and status | Talha Khan | audit 1 | `test_youtube_key_not_in_url_or_errors` passes | `plan/codev/checks/pytest.sh tests/test_keyed_sources.py::test_youtube_key_not_in_url_or_errors` |

### T1.4 Alert delivery safety — `alerts`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T1.4.1 | Alert email used only after its owner confirms a link | Talha Khan | audit 2 | `test_contact_email_needs_confirm` passes: no alert mail before confirm | `plan/codev/checks/pytest.sh tests/test_alerts.py::test_contact_email_needs_confirm` |
| T1.4.2 | Device token sent in a header, not in URLs | Talha Khan | audit 7 | `test_device_token_header` passes: `?token=` is refused on private routes | `plan/codev/checks/pytest.sh tests/test_accounts.py::test_device_token_header` |

### T1.5 Newsletter safety — `weekly`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T1.5.1 | One confirmation email per address per hour | Talha Khan | audit 3 | `test_confirm_resend_limit` passes | `plan/codev/checks/pytest.sh tests/test_weekly.py::test_confirm_resend_limit` |
| T1.5.2 | Unsubscribe route and link in every email | Talha Khan | audit 3 | `test_unsubscribe` passes: the link removes the address; every sent mail carries it | `plan/codev/checks/pytest.sh tests/test_weekly.py::test_unsubscribe` |

### T1.6 API surface — `api`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T1.6.1 | Public API rate limit counted in Postgres | Talha Khan | audit 6 | `test_rate_limit_shared_across_processes` passes with two app instances | `plan/codev/checks/pytest.sh tests/test_public_api.py::test_rate_limit_shared_across_processes` |
| T1.6.2 | Review routes need the ingest secret; `/docs` off in production | Talha Khan | audit 10 | `test_admin_routes_need_secret` passes | `plan/codev/checks/pytest.sh tests/test_api_read.py::test_admin_routes_need_secret` |
| T1.6.3 | Live API accepts only the site's origin | Sarthak | audit 8 | the live API no longer answers `access-control-allow-origin: *` | `plan/codev/checks/live.sh cors` |

### T1.7 Web hardening — `ui`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T1.7.1 | Security headers on the live site | Talha Khan | audit 11 | the live site sends `x-content-type-options: nosniff` and a content security policy | `plan/codev/checks/live.sh headers` |
| T1.7.2 | Next.js security release of 15 Dec 2026 taken | Talha Khan | Gap Analysis | the web app runs the patched Next.js version, approved after checking the release notes | `human` |

### T1.8 Repository security — `infra`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T1.8.1 | Dependabot alerts switched on | Sarthak | audit 9 | the alerts API answers for the repo | `plan/codev/checks/github.sh dependabot` |
| T1.8.2 | Private vulnerability reporting on | Sarthak | audit 9 | GitHub reports it enabled | `plan/codev/checks/github.sh reporting` |
| T1.8.3 | `main` protected: pull requests and green CI | Sarthak | audit 9 | Sarthak confirms the rule in repository settings | `human` |
| T1.8.4 | Workflows get read-only tokens | Talha Khan | audit 12 | both workflows declare `permissions:` | `grep -q '^permissions:' .github/workflows/ci.yml && grep -q '^permissions:' .github/workflows/ingest.yml` |

## T2 — Data and developer docs

**In plain language:** make the data really "live" and make the repository easy to pick up. Today data refreshes
about once a day because the free Vercel plan allows one scheduled run per day; we explore the options and pick one.
And the repository gets a README and a complete list of its settings, so a new person can run it in one sitting.

### T2.1 Fresh data — `ingest`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T2.1.1 | Spike: how do we refresh every 10 minutes? | Sarthak | P5.2.2 | findings note compares GitHub Actions, Vercel Pro and others on cost, limits and effort, with the pick | `plan/codev/checks/spike.sh T2.1.1` |
| T2.1.2 | Hugging Face source runs at least 100 times a day | Sarthak | P5.2.2 | live `/sources` shows `hf.runs_24h >= 100` | `plan/codev/checks/live.sh fresh` |

### T2.2 Developer docs — `docs`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T2.2.1 | `.env.example` lists every variable the code reads | Talha Khan | review | the env check finds nothing missing | `plan/codev/checks/env_example.sh` |
| T2.2.2 | README: what it is, how to run it, status | Talha Khan | review | `README.md` exists and covers the backend and web start commands | `grep -q uvicorn README.md && grep -q 'npm run' README.md` |

## T3 — Model Hub integration

**In plain language:** Model Hub is Talha's open-source dashboard for the AI models on your own computer. The plan
is to bring it into ai-ticker. How is still open, so this track starts with explorations: what a visitor gets, whose
data it uses, and where the code lives. The build leaves come from their findings.

### T3.1 Scope — `modelhub`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T3.1.1 | Spike: what does a visitor get from Model Hub inside ai-ticker? | Talha Khan | spec Q1 | findings note picks between a run-locally panel, a local agent and a local-models board | `plan/codev/checks/spike.sh T3.1.1` |
| T3.1.2 | Spike: public data only, or a user's own machine data too? | Talha Khan | spec Q2 | findings note covers consent, accounts and what never leaves the machine | `plan/codev/checks/spike.sh T3.1.2` |
| T3.1.3 | Spike: where does the integration code live? | Talha Khan | spec Q3 | findings note picks Model Hub repo, ai-ticker repo or both, with the interface | `plan/codev/checks/spike.sh T3.1.3` |
| T3.1.4 | Scope agreed by both | Sarthak | spec | Sarthak and Talha approve the scope written from T3.1.1–T3.1.3 | `human` |

## T4 — Open exploration

**In plain language:** fresh eyes on the product. Each spike here looks at one part with no fixed answer in mind,
and what it finds becomes new leaves in the right track. New spikes are welcome at any time.

### T4.1 First-time visitor — `ui`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T4.1.1 | Spike: walk the site as a first-time visitor on phone and desktop | Talha Khan | idea | findings note lists what confused, broke or delighted, each with a new leaf or "none" | `plan/codev/checks/spike.sh T4.1.1` |

### T4.2 Momentum score sense check — `score`
| Id | Title | Owner | Origin | Acceptance | Check |
|---|---|---|---|---|---|
| T4.2.1 | Spike: do the top 20 by score match what really moved this week? | Talha Khan | idea | findings note compares the board with known releases and says what to tune | `plan/codev/checks/spike.sh T4.2.1` |
