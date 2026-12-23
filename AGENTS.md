# AGENTS.md

How this repository is developed. Applies to humans and coding agents alike. Tool-specific files (`CLAUDE.md`) only
import this file.

## What this is

A Home Assistant Lovelace card (`custom:family-week-planner-card`): an editable family week planner with one row per
person and one column per day, backed by one calendar entity whose event titles follow `Person|Icon: Title`. Plain
JavaScript with Lit, bundled by esbuild into `dist/family-week-planner-card.js`, which HACS installs
from the GitHub release. Why it is built this way: [docs/adr](docs/adr/README.md).

## Workflow

- Work on a branch, open a pull request against `main`. The maintainer merges; nobody else merges.
- No pull request with a red CI.
- One topic per pull request.
- After the merge the maintainer tags the version (`vX.Y.Z`) and publishes a GitHub release; HACS picks it up from there.

## Every pull request brings

- Tests for changed logic in `test/*.test.mjs` (`node --test`, nothing to register). Logic that can be tested without a
  browser lives in its own module under `src/` without DOM or Home Assistant access (like `src/holidays.js`).
- The rebuilt bundle: `npm run build`, commit `dist/family-week-planner-card.js` (the checks refuse a stale bundle).
- A version bump when the card changes (semantic versioning): `npm version X.Y.Z --no-git-tag-version` (sets
  `package.json` and `package-lock.json`) and the same value in `CARD_VERSION` in `src/family-week-planner-card.js`.
  The checks refuse differing versions.
- Documentation in `README.md` (English) for every new option or changed behaviour, in the YAML overview and in its
  own section, plus the matching field in the visual editor (`FamilyWeekPlannerCardEditor`).
- The development harness `dev/index.html` (mock Home Assistant, invented names only) extended so the change can be
  tried with `npm run dev`.
- An ADR in `docs/adr/` (English, MADR 4.0) for every design decision, including deliberately rejected options.
  Accepted ADRs are not rewritten; a new ADR supersedes the old one. The pull request description names the ADR.
- This file updated when the workflow changes. Every path named here must exist.

## Checks

    npm ci
    bash scripts/check.sh

Runs `tools/check_neutral.py` (files and the commit messages of the branch) with its tests, the unit tests
(`npm test`), checks that the version is the same in all places and that `dist/` matches the source. Needs Node.js,
npm, Python 3 and git. CI runs the same script.

## Rules for the code

- **Errors are not control flow.** Check preconditions before acting. `try/catch` only where no prior check is
  possible (calls to Home Assistant, the network), with a comment that says why. Never parse error texts.
- **Report state as facts.** A failed change (create, move, delete, complete) is shown on the card as a toast with the
  reason, not only written to the console.
- **The calendar is the source of truth.** The card keeps no own store; it reads events through the REST endpoint and
  writes through Home Assistant's `calendar/event/*` WebSocket commands, the same surface the built-in calendar panel
  uses.
- Code, comments, identifiers, ADRs and the README: English. Texts shown on the card and in its editor: German.

## Public repository

No names of people, host names, addresses, devices, local paths or stories of a specific installation in code, tests,
the development harness, docs, commit messages or pull request texts (ADR-0001). Decisions name a role
(`decision-makers: maintainer`). Examples use placeholders (`calendar.your_family_calendar`, `host-a.example.org`) and
invented names.

`tools/check_neutral.py` enforces this. Its list of site terms (people, hosts, domains, devices) stays outside the
repository: every `*.txt` in `~/.config/neutral/` or `$NEUTRAL_SITE_TERMS`. Without a list `scripts/check.sh` stops
and says how to go on. Check a pull request description before posting it:

    python3 tools/check_neutral.py --text pr-description.md

## Security

Report security problems privately through the repository's security advisories, not as public issues.
