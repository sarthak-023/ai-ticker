#!/bin/sh
# Checks against GitHub settings (needs `gh` logged in with access). Usage: github.sh dependabot | reporting | notes | ingest
R=sarthak-023/ai-ticker
case "$1" in
  dependabot) gh api "repos/$R/dependabot/alerts" --silent ;;
  reporting)  [ "$(gh api "repos/$R/private-vulnerability-reporting" -q .enabled)" = true ] ;;
  notes)      gh api repos/TalhaKhan-WN/ai-ticker-vault-notes/collaborators/sarthak-023 --silent ;;
  ingest)     grep -q '^  schedule:' "$(dirname "$0")/../../../.github/workflows/ingest.yml" &&
              [ "$(gh run list -R "$R" -w ingest -e schedule -L 1 --json conclusion -q '.[0].conclusion')" = success ] ;;
  *) echo "usage: github.sh dependabot|reporting|notes|ingest"; exit 2 ;;
esac
