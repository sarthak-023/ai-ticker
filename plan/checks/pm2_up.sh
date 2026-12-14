#!/usr/bin/env bash
# P1.1.3: both services are online under PM2 and the API answers /health.
set -euo pipefail
pm2 jlist | python3 -c 'import json,sys; s={p["name"]:p["pm2_env"]["status"] for p in json.load(sys.stdin)}; sys.exit(0 if s.get("ai-ticker-api")=="online" and s.get("ai-ticker-web")=="online" else 1)'
curl -sf http://127.0.0.1:7110/health | grep -q '"ok":true'
