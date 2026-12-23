---
status: accepted
date: 2026-12-23
decision-makers: maintainer
---

# No personal or site information in the repository, enforced by a check

## Context and Problem Statement

The repository is public. The card is developed while it runs on one real dashboard, so examples, screenshots, test
data and commit messages easily pick up names of family members, host names, devices and stories of what happened
there. Each of them tells strangers something about the people behind the project, and a list of forbidden words inside
the repository would give the same information away.

## Decision Drivers

* Nothing in the repository, its commits or its pull request texts may identify people or allow conclusions about the
  installation it was developed on. Examples and the development harness use invented names.
* The check has to run without anyone remembering to do it.
* The list of forbidden words is itself private.

## Considered Options

* Rely on careful writing and review.
* A check in the repository with generic rules plus a list of site terms kept outside the repository.
* Keep the repository private.

## Decision Outcome

Chosen option: "A check with generic rules plus an outside list", because rules in a text are the weakest protection
and a private repository defeats the purpose of sharing the card.

`tools/check_neutral.py` checks every tracked file, commit messages (`--commits`) and any text (`--text`, for pull
request descriptions). Generic rules (private addresses, foreign host names, e-mail addresses, paths outside the
repository, operations-log wording) live in the code. Site terms (people, hosts, domains, devices) are read from
`~/.config/neutral/*.txt` or `$NEUTRAL_SITE_TERMS`; without a list the check refuses unless a reason for running the
generic rules only is given. Decisions name a role ("maintainer"), never a person. The publishing account (the
`author` in `package.json`) is allowed where it is the publishing location: URLs, copyright lines and the `author`
field. The tool is adapted from the same check in other public repositories of the maintainer; its tests use the
standard library only, so the repository needs no Python packages.

**Commits.** Every commit message is checked. The maintainer's commits are also checked by author and committer: their
addresses must be GitHub no-reply addresses (`<id>+<account>@users.noreply.github.com`, a bot's, or GitHub's own for
merges) and their names hold no site term, so no work or private address reaches the history through a git
configuration. Whose commits they are follows from the GitHub account that brought them, which GitHub vouches for:
CI passes the author of the pull request or the account that pushed (`--by`, `NEUTRAL_COMMITS_BY`); the maintainer is
the publishing account; a local run checks the commits as the maintainer's. Someone else's commits keep the identity
their author chose, also where the message repeats it (`Signed-off-by:`). A push to `main` (`--push`,
`NEUTRAL_PUSH_BEFORE`) is checked on the branch's own line without the merge and squash commits GitHub made itself;
their content was checked in the pull request.

Removing personal or site information from an accepted ADR is an editorial correction, like fixing a typo: the
decision itself does not change, so it needs no superseding ADR.

### Consequences

* Good, because `scripts/check.sh` runs the check together with the other checks, locally with the full list.
* Good, because the list never enters the repository.
* Bad, because CI only runs the generic rules (it has no list); the full check depends on the maintainer's machine.
* Bad, because a list can only find what it names; new kinds of information still need attention.
* Good, because anyone can contribute from their own account as they are.
* Bad, because a commit the maintainer adds to someone else's pull request is checked as that person's; GitHub's
  settings "Keep my email addresses private" and "Block command line pushes that expose my email" cover that case.
* Neutral: commits published before this check existed are not rewritten.

### Confirmation

`bash scripts/check.sh` fails on any hit, locally and in CI. `tools/test_check_neutral.py` covers each generic rule,
the site terms, the publishing-account exception, the maintainer's and someone else's commits, a push with merged and
squashed pull requests, and the refusals.
