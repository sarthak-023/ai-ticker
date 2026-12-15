#!/bin/sh
# A spike is done when its findings note exists with a Question, an Outcome and New leaves (ids added with
# `plan add ... --from <spike>`, or "none"). Usage: spike.sh T3.1.1
f="$(dirname "$0")/../spikes/$1.md"
[ -f "$f" ] || { echo "no findings note: plan/codev/spikes/$1.md (copy spikes/_TEMPLATE.md)"; exit 1; }
python3 -I - "$f" <<'PY'
import re, sys
t = open(sys.argv[1]).read()
def section(h):
    m = re.search(rf"^## {h}\s*\n(.*?)(?=^## |\Z)", t, re.M | re.S)
    return re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S).strip() if m else ""
missing = [h for h in ("Question", "Outcome", "New leaves") if not section(h)]
sys.exit(f"findings note lacks: {', '.join(missing)}" if missing else 0)
PY
