#!/bin/sh
# Run backend tests (arguments go to pytest). Uses $TEST_DATABASE_URL, or a throwaway Postgres on a random port.
set -e
cd "$(dirname "$0")/../../../backend"
if [ -z "$TEST_DATABASE_URL" ]; then
  name="ai-ticker-check-$$"
  docker run -d --rm --name "$name" -e POSTGRES_PASSWORD=t -p 127.0.0.1::5432 postgres:17-alpine >/dev/null
  trap 'docker stop "$name" >/dev/null' EXIT
  i=0; until docker exec "$name" pg_isready -q -U postgres 2>/dev/null; do i=$((i+1)); [ $i -gt 30 ] && exit 1; sleep 1; done
  sleep 1
  TEST_DATABASE_URL="postgresql://postgres:t@$(docker port "$name" 5432/tcp | head -1)/postgres"
  export TEST_DATABASE_URL
fi
.venv/bin/python -m pytest -q "$@"
