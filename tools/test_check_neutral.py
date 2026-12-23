"""Tests for tools/check_neutral.py (ADR-0001). Standard library only:

    python3 -m unittest discover -s tools -p "test_*.py"

The cases name what the rules look for, so the tool checks this file against site terms only.
"""

import importlib.util
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_spec = importlib.util.spec_from_file_location("check_neutral", Path(__file__).resolve().parent / "check_neutral.py")
check_neutral = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_neutral)

GOOD = "acct <123+acct@users.noreply.github.com>"
CONTRIBUTOR = "Some One <dev@private-domain.ch>"
GITHUB = "GitHub <noreply@github.com>"


def _terms(*words: str):
    return [(re.compile(r"(?<![A-Za-z0-9])" + re.escape(w) + r"(?![A-Za-z0-9])", re.IGNORECASE), "") for w in words]


def _env_without_git() -> dict:
    # GIT_DIR or GIT_WORK_TREE would send test commits into the real repository
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


class GenericRules(unittest.TestCase):
    def test_find(self) -> None:
        for line in [
            "server at 192.168.1.20",
            "see http://nas.lan.internal/status",
            "mail me: someone@private-domain.ch",
            "mail to x@10.0.0.5",
            "stored in /home/alice/models",
            r"copy to C:\Users\alice\Desktop",
            "data on /mnt/g/training",
            "In the first real test it failed",
            "our kids shout it",
            "works since 2026-12-09",
        ]:
            with self.subTest(line=line):
                self.assertTrue(check_neutral.generic(line))

    def test_allow(self) -> None:
        for line in [
            "example at 192.0.2.10",
            "version 1.10.2.3",
            "see https://github.com/home-assistant/core",
            '"resolved": "https://registry.npmjs.org/lit/-/lit-3.2.1.tgz"',
            "host-a.example.org",
            "Co-Authored-By: Claude <noreply@anthropic.com>",
            "author <someone@users.noreply.github.com>",
            "contact support@github.com",
            "go install golang.org/x/vuln/cmd/govulncheck@v1.9.0",
            "ws://test-only@127.0.0.1:1/ and user@127.0.0.1",
            "Home Assistant at home assistant level",
            "date: 2026-12-09",
            "## 0.1.0 (2026-12-09)",
            "the path `/home/assistant/config` in quotes is a placeholder",
        ]:
            with self.subTest(line=line):
                self.assertFalse(check_neutral.generic(line))


class SiteTerms(unittest.TestCase):
    def test_match_whole_words_everywhere(self) -> None:
        terms = _terms("alice", "hostx")
        self.assertTrue(check_neutral.check_text("decision-makers: Alice", "docs/adr/0001-x.md", terms, None))
        self.assertTrue(check_neutral.check_text("runs on HOSTX", "README.md", terms, None))
        self.assertFalse(check_neutral.check_text("malice and hostxy", "README.md", terms, None))

    def test_publishing_account_is_allowed_where_it_publishes(self) -> None:
        terms = _terms("acct")
        for line, rel in [
            ("https://github.com/acct/family-week-planner-card", "README.md"),
            ("Copyright (c) 2026 acct", "LICENSE"),
            (" * MIT License. Copyright (c) 2026 acct.", "src/family-week-planner-card.js"),
            ("MIT © 2026 acct", "README.md"),
            ('  "author": "acct",', "package.json"),
            ("Merge pull request #1 from acct/branch", "commit abc"),
        ]:
            with self.subTest(line=line):
                self.assertFalse(check_neutral.check_text(line, rel, terms, "acct"))
        self.assertTrue(check_neutral.check_text("runs on acct", "README.md", terms, "acct"))
        self.assertTrue(check_neutral.check_text('  "author": "acct",', "other.json", terms, "acct"))

    def test_publishing_account_comes_from_package_json(self) -> None:
        author = json.loads(Path(check_neutral.MANIFEST).read_text(encoding="utf-8"))["author"]
        self.assertTrue(author)
        self.assertEqual(check_neutral.publishing_account(), author)


class SiteList(unittest.TestCase):
    def test_missing_list_refuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"NEUTRAL_SITE_TERMS": os.path.join(tmp, "x")}):
            with self.assertRaises(SystemExit) as exit_info:
                check_neutral.load_terms()
        self.assertEqual(exit_info.exception.code, 2)

    def test_generic_only_needs_a_reason(self) -> None:
        with mock.patch.dict(os.environ, {"NEUTRAL_SITE_TERMS": "none: CI has no list"}):
            self.assertEqual(check_neutral.load_terms(), (None, "CI has no list"))

    def test_list_directory_reads_every_txt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.txt").write_text("# comment\nperson:alice # use a role\n", encoding="utf-8")
            Path(tmp, "b.txt").write_text("re:\\bhost-\\d+\\b\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"NEUTRAL_SITE_TERMS": tmp}):
                terms, reason = check_neutral.load_terms()
        self.assertIsNone(reason)
        hits = check_neutral.check_text("Alice on host-7", "README.md", terms, None)
        self.assertEqual(len(hits), 2)
        self.assertIn("use a role", hits[0])

    def test_option_looking_revision_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"NEUTRAL_SITE_TERMS": "none: test"}):
            out = Path(tmp, "written-by-git")
            self.assertEqual(check_neutral.main(["--commits", f"--output={out}"]), 2)
            self.assertFalse(out.exists())


class Identities(unittest.TestCase):
    def test_no_reply_identity_is_accepted(self) -> None:
        for person in [GOOD, GITHUB, "bot[bot] <4+bot[bot]@users.noreply.github.com>"]:
            with self.subTest(person=person):
                self.assertFalse(check_neutral.check_identities((person, person), "commit x", None, None))

    def test_identity_without_no_reply_address_is_a_hit(self) -> None:
        for person in ["Some One <dev@example.org>", "acct <acct@github.com>"]:
            with self.subTest(person=person):
                hits = check_neutral.check_identities((person, GOOD), "commit x", None, None)
                self.assertEqual(len(hits), 1)
                self.assertIn("author address", hits[0])

    def test_site_term_in_author_name_is_a_hit(self) -> None:
        alice = "Alice Doe <1+acct@users.noreply.github.com>"
        self.assertEqual(len(check_neutral.check_identities((alice, GOOD), "commit x", _terms("alice"), None)), 1)

    def test_publishing_account_as_whole_author_name_is_no_hit(self) -> None:
        terms = _terms("acct")
        self.assertFalse(check_neutral.check_identities((GOOD, GOOD), "commit x", terms, "acct"))
        longer = "acct Doe <1+acct@users.noreply.github.com>"
        self.assertEqual(len(check_neutral.check_identities((longer, GOOD), "commit x", terms, "acct")), 1)

    def test_someone_elses_commit_keeps_its_identity(self) -> None:
        signed = "Fix the parser\n\nSigned-off-by: Some One <DEV@private-domain.ch>\n"
        people = (CONTRIBUTOR, CONTRIBUTOR)
        self.assertEqual(check_neutral.check_commit("commit x", people, signed, None, "acct", own=False), [])
        # The same commit as the maintainer's: author, committer and the address in the message are hits.
        self.assertEqual(len(check_neutral.check_commit("commit x", people, signed, None, "acct", own=True)), 3)

    def test_someone_elses_message_is_still_checked(self) -> None:
        for message in [
            "Co-authored-by: Other <other@private-domain.ch>",
            "Reported-by: <xdev@private-domain.ch>",  # contains the author's address, but is another one
            "hub at 192.168.1.2",
        ]:
            with self.subTest(message=message):
                people = (CONTRIBUTOR, CONTRIBUTOR)
                self.assertEqual(len(check_neutral.check_commit("commit x", people, message, None, "acct", own=False)), 1)

    def test_options_after_the_range(self) -> None:
        self.assertEqual(check_neutral.commit_options([]), (None, False))
        self.assertEqual(check_neutral.commit_options(["--by", "acct", "--push"]), ("acct", True))
        self.assertEqual(check_neutral.commit_options(["--push", "--by", "x"]), ("x", True))
        for args in (["--by"], ["--by", ""], ["--by", "--push"], ["--by", "a", "--by", "b"], ["--push", "--push"], ["x"]):
            with self.subTest(args=args):
                self.assertIsNone(check_neutral.commit_options(args))


class Repository(unittest.TestCase):
    """A throwaway repository published by the account "acct": whose commits they are decides whether author and
    committer are checked (ADR-0001)."""

    MAINTAINER = "acct <1+acct@users.noreply.github.com>"

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name)
        self.manifest = self.path / "package.json"
        self.publish("acct")
        self._patches = [
            mock.patch.dict(os.environ, {"NEUTRAL_SITE_TERMS": "none: test"}),
            mock.patch.object(check_neutral, "ROOT", str(self.path)),
            mock.patch.object(check_neutral, "MANIFEST", str(self.manifest)),
        ]
        for p in self._patches:
            p.start()
        self.git("init", "-q", "-b", "main")

    def tearDown(self) -> None:
        for p in reversed(self._patches):
            p.stop()
        self._tmp.cleanup()

    def publish(self, author: str) -> None:
        self.manifest.write_text(json.dumps({"author": author}), encoding="utf-8")

    def git(self, *args: str, author: str = MAINTAINER, committer: str | None = None) -> str:
        env = _env_without_git()
        env["NEUTRAL_SITE_TERMS"] = "none: test"
        for role, person in (("AUTHOR", author), ("COMMITTER", committer or author)):
            m = check_neutral.IDENTITY.match(person)
            env[f"GIT_{role}_NAME"], env[f"GIT_{role}_EMAIL"] = m.group("name"), m.group("address")
        done = subprocess.run(
            ["git", "-C", str(self.path), "-c", "commit.gpgsign=false", *args],
            check=True,
            env=env,
            capture_output=True,
            text=True,
        )
        return done.stdout.strip()

    def commit(self, message: str = "x", **people: str) -> str:
        self.git("commit", "-q", "--allow-empty", "-m", message, **people)
        return self.git("rev-parse", "HEAD")

    def check(self, *args: str) -> int:
        with mock.patch.dict(os.environ, _env_without_git(), clear=True):
            return check_neutral.main(["--commits", *args])

    def test_commits_carry_author_and_committer(self) -> None:
        self.commit()
        self.commit(author="Some One <dev@example.org>")
        with mock.patch.dict(os.environ, _env_without_git(), clear=True):
            commits = check_neutral.commit_messages("HEAD")
        self.assertIsNotNone(commits)
        self.assertEqual(len(commits), 2)
        hits = [h for name, people, _ in commits for h in check_neutral.check_identities(people, name, None, None)]
        self.assertEqual(len(hits), 2)
        self.assertTrue(all("address 'dev@example.org'" in h for h in hits))
        self.assertEqual(self.check("HEAD"), 1)

    def test_unreadable_revision_range_refuses(self) -> None:
        self.commit()
        self.assertEqual(self.check("no-such-ref..HEAD"), 2)

    def test_whose_commits_decides(self) -> None:
        base = self.commit()
        self.commit("Fix\n\nSigned-off-by: Some One <dev@private-domain.ch>", author=CONTRIBUTOR)
        rev = f"{base}..HEAD"
        self.assertEqual(self.check(rev, "--by", "someone-else"), 0)
        self.assertEqual(self.check(rev, "--by", "ACCT"), 1)  # the publishing account, in any case
        self.assertEqual(self.check(rev), 1)  # without --by: the maintainer's, as in a local run

    def test_a_push_checks_what_it_brought_itself(self) -> None:
        base = self.commit()
        self.git("switch", "-q", "-c", "contribution")
        self.commit(author=CONTRIBUTOR)
        self.git("switch", "-q", "main")
        # A pull request merged on GitHub: the merge is on main's own line, the contribution behind it.
        self.git("merge", "-q", "--no-ff", "--no-edit", "-m", "Merge pull request #1", "contribution", committer=GITHUB)
        # A squash of a pull request: GitHub commits it, the contributor is its author.
        self.commit(author=CONTRIBUTOR, committer=GITHUB)
        rev = f"{base}..HEAD"
        self.assertEqual(self.check(rev, "--by", "acct", "--push"), 0)
        self.assertEqual(self.check(rev, "--by", "acct"), 1)  # as a pull request of the maintainer: hits
        self.commit(author="acct <acct@private-domain.ch>")  # the maintainer pushes with a private address
        self.assertEqual(self.check(rev, "--by", "acct", "--push"), 1)

    def test_refusals(self) -> None:
        base = self.commit()
        self.commit()
        rev = f"{base}..HEAD"
        for options in (["--by"], ["--by", ""], ["--by", "--push"], ["--push", "--push"], ["--since"]):
            with self.subTest(options=options):
                self.assertEqual(self.check(rev, *options), 2)  # options that do not parse
        self.assertEqual(check_neutral.main(["--commits"]), 2)  # no revision range
        self.publish("")
        self.assertEqual(self.check(rev, "--by", "acct"), 2)  # no publishing account: nobody's commits can be told apart
        self.assertEqual(self.check(rev), 0)


if __name__ == "__main__":
    unittest.main()
