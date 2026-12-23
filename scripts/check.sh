#!/usr/bin/env bash
# All checks of this repository, locally and in CI (see AGENTS.md).
#   bash scripts/check.sh
# Needs node/npm (dependencies installed with `npm ci`), python3 and git.
set -euo pipefail
cd "$(dirname "$0")/.."

base="${CHECK_BASE:-origin/main}"

echo "== personal and site information (ADR-0001)"
python3 tools/check_neutral.py
if git rev-parse --verify --quiet "$base" >/dev/null; then
  python3 tools/check_neutral.py --commits "$base..HEAD"
else
  echo "check_neutral: no $base to compare with, commit messages not checked"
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
