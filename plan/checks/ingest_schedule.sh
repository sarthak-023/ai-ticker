#!/usr/bin/env bash
# P5.2.2: the last 3 scheduled ingest runs succeeded.
set -euo pipefail
out=$(gh run list -R sarthak-023/ai-ticker -w ingest.yml -L 3 --json conclusion -q '[.[].conclusion] | all(. == "success") and length == 3')
[ "$out" = true ]
