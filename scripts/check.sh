#!/usr/bin/env bash
# All checks of this repository, locally and in CI (see AGENTS.md).
#   bash scripts/check.sh
# Needs node/npm (dependencies installed with `npm ci`), python3 and git.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== personal and site information (ADR-0001)"
python3 tools/check_neutral.py
# Whose commits they are: CI names the author of the pull request or the account that pushed in
# NEUTRAL_COMMITS_BY; a local run checks them as the maintainer's. CI names the commit before a push in
# NEUTRAL_PUSH_BEFORE; a push is checked on the branch's own line, without the commits GitHub made itself.
commits() {
  if [ -n "${NEUTRAL_COMMITS_BY+set}" ]; then set -- "$@" --by "$NEUTRAL_COMMITS_BY"; fi
  python3 tools/check_neutral.py --commits "$@"
}
if [ -n "${NEUTRAL_PUSH_BEFORE:-}" ] && [ "$NEUTRAL_PUSH_BEFORE" != 0000000000000000000000000000000000000000 ]; then
  commits "$NEUTRAL_PUSH_BEFORE..HEAD" --push
elif git rev-parse --verify --quiet origin/main >/dev/null; then
  commits origin/main..HEAD
else
  echo "check_neutral: no origin/main in this checkout, commits not checked"
fi
python3 -m unittest discover -s tools -p "test_*.py"

echo "== unit tests"
npm test --silent

echo "== one version everywhere"
node -e '
  const fs = require("fs");
  const pkg = JSON.parse(fs.readFileSync("package.json", "utf8")).version;
  const lock = JSON.parse(fs.readFileSync("package-lock.json", "utf8")).version;
  const m = fs.readFileSync("src/family-week-planner-card.js", "utf8").match(/const CARD_VERSION = "([^"]+)"/);
  const card = m ? m[1] : "(missing)";
  if (pkg !== card || pkg !== lock) {
    console.error(`versions differ: package.json ${pkg}, package-lock.json ${lock}, CARD_VERSION ${card}`);
    console.error("next step: npm version <x.y.z> --no-git-tag-version and set CARD_VERSION to the same value");
    process.exit(1);
  }
  console.log(`version ${pkg}`);
'

echo "== bundle in dist/ matches the source"
npm run --silent build
if ! git diff --quiet -- dist/; then
  echo "dist/ is out of date: run 'npm run build' and commit dist/family-week-planner-card.js" >&2
  git --no-pager diff --stat -- dist/ >&2
  exit 1
fi

echo "== all checks passed"
