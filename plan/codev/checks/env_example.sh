#!/bin/sh
# Every environment variable the code reads is listed in .env.example.
cd "$(dirname "$0")/../../.."
need=$( { grep -rhE 'environ|skip\(' backend/app | grep -oE '"[A-Z][A-Z0-9_]{2,}"' | tr -d '"'
          grep -rhoE 'process\.env\.[A-Z][A-Z0-9_]+' web/app web/components web/lib 2>/dev/null | sed 's/process\.env\.//'; } | sort -u)
missing=$(for v in $need; do grep -q "^$v=" .env.example || echo "$v"; done)
[ -z "$missing" ] || { echo "missing from .env.example:" $missing; exit 1; }
