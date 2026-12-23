"""Tests for tools/check_neutral.py (ADR-0001). Standard library only:

    python3 -m unittest discover -s tools -p "test_*.py"

The cases name what the rules look for, so the tool checks this file against site terms only.
"""

import importlib.util
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_spec = importlib.util.spec_from_file_location("check_neutral", Path(__file__).resolve().parent / "check_neutral.py")
check_neutral = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_neutral)


def _terms(*words: str):
    return [(re.compile(r"(?<![A-Za-z0-9])" + re.escape(w) + r"(?![A-Za-z0-9])", re.IGNORECASE), "") for w in words]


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
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"NEUTRAL_SITE_TERMS": os.path.join(tmp, "missing")}):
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


if __name__ == "__main__":
    unittest.main()
