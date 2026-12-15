# Security policy

## Supported versions

ai-ticker is deployed continuously from `main`. Only the current `main` branch and the live deployments are supported:

| Target | Supported |
|---|---|
| `main` branch | yes |
| https://ai-ticker.vercel.app (web) | yes |
| https://ai-ticker-api.vercel.app (API) | yes |
| older commits, forks, self-hosted copies | no |

## Reporting a vulnerability

**Please do not open a public issue, discussion or pull request for a security problem.**

Report it privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**. Only the maintainers can see the report.

Please include:
- what is affected (a URL, an API route or a file and line),
- the steps to reproduce it, and what an attacker could do with it,
- any proof of concept, kept to the minimum needed.

## What to expect

- We confirm we have your report within **3 working days**.
- We tell you whether we accept it, and our plan, within **10 working days**.
- We fix accepted issues as fast as their severity calls for, and credit you in the fix (unless you prefer not to be named).

## Scope

In scope: this repository's code, the two Vercel deployments above, and how they handle data (device tokens, alert and newsletter emails, API keys).

Out of scope: the third-party sources we read (Hugging Face, GitHub, OpenRouter and others), denial-of-service by volume against the free-tier hosting, social engineering, and reports from automated scanners without a demonstrated impact.

## Safe harbour

We will not take action against research done in good faith that respects this policy: no access to other people's data beyond what proves the issue, no degradation of the service, and no public disclosure before a fix (or 90 days, whichever comes first).
