# Architecture — ai-ticker co-development

The parts of ai-ticker this arc touches, as a flow. Each box is recoloured live from the task ledger: white = untouched,
amber = in progress, green = every leaf for that part done and verified. Box ids are `comp-<key>` and match the
component keys in `plan/codev/TASKS.md`. Model Hub joins through the screens and the API (dashed: not built yet).

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1220 640" role="img" aria-labelledby="codev-arch-title" font-family="system-ui, sans-serif">
  <title id="codev-arch-title">ai-ticker co-development: sources flow through ingest and score into the API, which serves the live stream, alerts, newsletter and devices; the screens read the API; Model Hub joins the screens; repository settings drive ingest; docs and the team agreement govern the repository</title>
  <defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="edgehead" d="M0,0 L10,5 L0,10 z" fill="#555"/></marker></defs>
  <g>
    <rect class="lane" x="10" y="20" width="1200" height="130" rx="16" fill="none"/>
    <rect class="lane" x="10" y="170" width="1200" height="130" rx="16" fill="none"/>
    <rect class="lane" x="10" y="320" width="1200" height="130" rx="16" fill="none"/>
    <rect class="lane" x="10" y="470" width="1200" height="130" rx="16" fill="none"/>
  </g>
  <g fill="none" stroke="#555" stroke-width="2">
    <path class="edge" d="M360 85 H400" marker-end="url(#ah)"/>
    <path class="edge" d="M560 85 H600" marker-end="url(#ah)"/>
    <path class="edge" d="M680 115 V160 H280 V205" marker-end="url(#ah)"/>
    <path class="edge" d="M360 235 H400" marker-end="url(#ah)"/>
    <path class="edge" d="M320 265 V285 H680 V265" marker-end="url(#ah)"/>
    <path class="edge" d="M760 235 H800" marker-end="url(#ah)"/>
    <path class="edge" d="M1080 205 V185 H700 V205" marker-end="url(#ah)"/>
    <path class="edge" d="M240 265 V355" marker-end="url(#ah)"/>
    <path class="edge" d="M480 265 V335 H340 V355" marker-end="url(#ah)"/>
    <path class="edge" d="M600 385 H360" stroke-dasharray="6 5" marker-end="url(#ah)"/>
    <path class="edge" d="M400 535 H360" marker-end="url(#ah)"/>
    <path class="edge" d="M600 535 H560" marker-end="url(#ah)"/>
    <path class="edge" d="M280 505 V460 H1190 V140 H480 V115" marker-end="url(#ah)"/>
  </g>
  <g>
    <rect id="comp-sources" x="200" y="55" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-ingest" x="400" y="55" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-score" x="600" y="55" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-api" x="200" y="205" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-live" x="400" y="205" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-alerts" x="600" y="205" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-weekly" x="800" y="205" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-accounts" x="1000" y="205" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-ui" x="200" y="355" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-modelhub" x="600" y="355" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-infra" x="200" y="505" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-docs" x="400" y="505" width="160" height="60" rx="8" fill="#ffffff"/>
    <rect id="comp-collab" x="600" y="505" width="160" height="60" rx="8" fill="#ffffff"/>
  </g>
  <g class="labels" font-size="16" text-anchor="middle" fill="#020202" style="pointer-events:none">
    <text class="lanetitle" x="30" y="90" text-anchor="start" font-size="15">Data in</text>
    <text class="lanetitle" x="30" y="240" text-anchor="start" font-size="15">Serve</text>
    <text class="lanetitle" x="30" y="380" text-anchor="start" font-size="15">Screens and</text>
    <text class="lanetitle" x="30" y="400" text-anchor="start" font-size="15">Model Hub</text>
    <text class="lanetitle" x="30" y="530" text-anchor="start" font-size="15">Repository</text>
    <text class="lanetitle" x="30" y="550" text-anchor="start" font-size="15">and team</text>
    <text x="280" y="91">Sources</text>
    <text x="480" y="91">Ingest schedule</text>
    <text x="680" y="91">Momentum score</text>
    <text x="280" y="241">API</text>
    <text x="480" y="241">Live stream</text>
    <text x="680" y="241">Alerts</text>
    <text x="880" y="241">Newsletter</text>
    <text x="1080" y="241">Devices, votes</text>
    <text x="280" y="391">Web screens</text>
    <text x="680" y="391">Model Hub</text>
    <text x="280" y="541">GitHub, CI</text>
    <text x="480" y="541">Developer docs</text>
    <text x="680" y="541">Working together</text>
  </g>
</svg>

## Flow

1. **Sources → ingest → score** (T1.3, T2.1, T4.2): keys stay out of errors; data refreshes every 10 minutes instead of daily.
2. **Score → API**, which serves the **live stream**, **alerts** (then the **newsletter**) and **devices and votes** (T1.1, T1.2, T1.4, T1.5, T1.6).
3. **API and live stream → web screens** (T1.7, T4.1). **Model Hub** joins the screens (T3, dashed until built).
4. **GitHub and CI** drive the ingest schedule and guard the repository (T1.8, T2.1). **Developer docs** and **working together** (T0, T2.2) govern how both people change it.
