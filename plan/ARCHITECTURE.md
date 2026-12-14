# Architecture — ai-ticker

The diagram below is live in the cockpit: each box is recolored from the task database.
Grey = untouched, amber = in progress, green = every task for that part done and verified.
Box ids are `comp-<key>` and must match the `component` keys in the task table exactly.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1220 520" role="img" aria-labelledby="arch-title" font-family="system-ui, -apple-system, Segoe UI, sans-serif">
  <title id="arch-title">ai-ticker architecture: source adapters feed Neon; scoring, enrichment and benchmark matching run on it; FastAPI and an SSE stream serve the Next.js terminal and the daily digest</title>
  <defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker></defs>
  <g class="bands" font-size="11" fill="currentColor" opacity="0.6">
    <text x="12" y="70">DATA IN · P2–P3</text>
    <text x="12" y="190">BENCHMARKS · P4 + DB · P1</text>
    <text x="12" y="310">SERVE · P5 + P7</text>
    <text x="12" y="430">SCREENS · P6 + SHIP · P1/P7</text>
  </g>
  <g class="links" fill="none" stroke="currentColor" stroke-width="1.5" opacity="0.75">
    <line x1="470" y1="65" x2="510" y2="65" marker-end="url(#arrow)"/>
    <line x1="810" y1="65" x2="850" y2="65" marker-end="url(#arrow)"/>
    <line x1="470" y1="185" x2="510" y2="185" marker-end="url(#arrow)"/>
    <line x1="810" y1="185" x2="850" y2="185" marker-end="url(#arrow)"/>
    <line x1="1000" y1="100" x2="1000" y2="150" marker-end="url(#arrow)"/>
    <line x1="320" y1="100" x2="320" y2="150" marker-end="url(#arrow)"/>
    <line x1="320" y1="220" x2="320" y2="270" marker-end="url(#arrow)"/>
    <line x1="470" y1="305" x2="510" y2="305" marker-end="url(#arrow)"/>
    <line x1="1000" y1="220" x2="1000" y2="270" marker-end="url(#arrow)"/>
    <line x1="320" y1="340" x2="320" y2="390" marker-end="url(#arrow)"/>
    <line x1="1000" y1="340" x2="1000" y2="390" marker-end="url(#arrow)"/>
  </g>
  <g class="boxes">
    <rect id="comp-ingest" x="170" y="30" width="300" height="70" rx="8" fill="#e5e7eb"/>
    <rect id="comp-score" x="510" y="30" width="300" height="70" rx="8" fill="#e5e7eb"/>
    <rect id="comp-enrich" x="850" y="30" width="300" height="70" rx="8" fill="#e5e7eb"/>
    <rect id="comp-bench" x="170" y="150" width="300" height="70" rx="8" fill="#e5e7eb"/>
    <rect id="comp-compare" x="510" y="150" width="300" height="70" rx="8" fill="#e5e7eb"/>
    <rect id="comp-db" x="850" y="150" width="300" height="70" rx="8" fill="#e5e7eb"/>
    <rect id="comp-api" x="170" y="270" width="300" height="70" rx="8" fill="#e5e7eb"/>
    <rect id="comp-live" x="510" y="270" width="300" height="70" rx="8" fill="#e5e7eb"/>
    <rect id="comp-digest" x="850" y="270" width="300" height="70" rx="8" fill="#e5e7eb"/>
    <rect id="comp-ui" x="170" y="390" width="300" height="70" rx="8" fill="#e5e7eb"/>
    <rect id="comp-infra" x="510" y="390" width="300" height="70" rx="8" fill="#e5e7eb"/>
    <rect id="comp-ship" x="850" y="390" width="300" height="70" rx="8" fill="#e5e7eb"/>
  </g>
  <g class="labels" fill="#111827" text-anchor="middle">
    <text x="320" y="58" font-size="15" font-weight="600">Ingest adapters · ingest</text>
    <text x="320" y="80" font-size="11.5">HF · GitHub · HN · arXiv · RSS · OpenRouter · Reddit</text>
    <text x="660" y="58" font-size="15" font-weight="600">Momentum score · score</text>
    <text x="660" y="80" font-size="11.5">velocity z-score · ch24/ch7 · listings</text>
    <text x="1000" y="58" font-size="15" font-weight="600">Enrich · enrich</text>
    <text x="1000" y="80" font-size="11.5">sector rules · one-liner (Haiku opt.)</text>
    <text x="320" y="178" font-size="15" font-weight="600">Benchmark adapters · bench</text>
    <text x="320" y="200" font-size="11.5">AA · Arena · Epoch · HF self-reported</text>
    <text x="660" y="178" font-size="15" font-weight="600">Peers + compare · compare</text>
    <text x="660" y="200" font-size="11.5">alias match · peer finder · matrix</text>
    <text x="1000" y="178" font-size="15" font-weight="600">Neon Postgres · db</text>
    <text x="1000" y="200" font-size="11.5">tickers · signals · events · benchmarks</text>
    <text x="320" y="298" font-size="15" font-weight="600">FastAPI REST · api</text>
    <text x="320" y="320" font-size="11.5">tape · boards · ticker · search · compare</text>
    <text x="660" y="298" font-size="15" font-weight="600">Live · live</text>
    <text x="660" y="320" font-size="11.5">SSE /stream · 10-min GitHub Actions ingest</text>
    <text x="1000" y="298" font-size="15" font-weight="600">Closing bell · digest</text>
    <text x="1000" y="320" font-size="11.5">daily top 10 · page · RSS</text>
    <text x="320" y="418" font-size="15" font-weight="600">Next.js terminal · ui</text>
    <text x="320" y="440" font-size="11.5">tape · boards · heatmap · ticker · compare</text>
    <text x="660" y="418" font-size="15" font-weight="600">Repo + services · infra</text>
    <text x="660" y="440" font-size="11.5">GitHub CI · PM2 · ports</text>
    <text x="1000" y="418" font-size="15" font-weight="600">Production · ship</text>
    <text x="1000" y="440" font-size="11.5">Vercel · Lighthouse · metrics</text>
  </g>
</svg>

## Flow

1. **Ingest** (every 10 min; GitHub Actions in production, PM2 locally) pulls the public sources and writes `tickers`, `signals` and `events` to **Neon**.
2. **Score** turns signal velocity into a per-sector z-score, ch24 and ch7, and emits `listing` events. **Enrich** adds the sector and a one-liner.
3. **Benchmark adapters** write `benchmarks` rows labelled with source, setting, independent/self-reported and dates. **Alias matching** links them to tickers. **Peers + compare** builds the matrix.
4. **FastAPI** serves the read endpoints, and **Live** pushes new events over SSE. **Closing bell** writes the daily digest.
5. The **Next.js terminal** on Vercel shows everything. Every number carries its source and time.
