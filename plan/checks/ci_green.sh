#!/usr/bin/env bash
# P1.1.4: the latest CI run on GitHub succeeded.
set -euo pipefail
[ "$(gh run list -R sarthak-023/ai-ticker -w ci.yml -L 1 --json conclusion -q '.[0].conclusion')" = success ]
