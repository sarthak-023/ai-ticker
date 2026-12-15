#!/bin/sh
# Checks against the live deployment. Usage: live.sh headers | cors | fresh
API=https://ai-ticker-api.vercel.app WEB=https://ai-ticker.vercel.app
case "$1" in
  headers) h=$(curl -fsSI "$WEB") && echo "$h" | grep -qi '^x-content-type-options: nosniff' && echo "$h" | grep -qi '^content-security-policy:' ;;
  cors)    ! curl -fsSI -H 'Origin: https://evil.example' "$API/health" | grep -qi '^access-control-allow-origin: \*' ;;
  fresh)   curl -fsS "$API/sources" | python3 -I -c 'import json,sys; s={r["source"]: r for r in json.load(sys.stdin)["sources"]}; sys.exit(0 if s["hf"]["runs_24h"] >= 100 else f"hf ran {s[\"hf\"][\"runs_24h\"]} times in 24 h, want >= 100")' ;;
  *) echo "usage: live.sh headers|cors|fresh"; exit 2 ;;
esac
