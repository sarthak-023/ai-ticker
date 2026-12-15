#!/bin/sh
# Every environment variable the code reads is listed in .env.example.
cd "$(dirname "$0")/../../.."
V='[A-Z][A-Z0-9_]+'
need=$( { grep -rhoE "environ(\.get)?\(\s*\"$V\"|environ\[\"$V\"|skip\(\"$V\"" --include='*.py' backend/app
          grep -rhE 'environ\.get\(k\) for k in \(' --include='*.py' backend/app
          grep -rhoE "process\.env\.$V" web/app web/components web/lib web/next.config.ts 2>/dev/null; } |
        grep -oE "\"$V\"|env\.$V" | sed 's/^env\.//; s/"//g' | grep -vx 'NODE_ENV' | sort -u)
missing=$(for v in $need; do grep -q "^$v=" .env.example || echo "$v"; done)
[ -z "$missing" ] || { echo "missing from .env.example:" $missing; exit 1; }
