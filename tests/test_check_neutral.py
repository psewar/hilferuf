"""Tests for tools/check_neutral.py (ADR-0004).

The cases name what the rules look for, so the tool checks this file against site terms only.
"""

import importlib.util
import os
from pathlib import Path
import re
import subprocess

import pytest

_spec = importlib.util.spec_from_file_location(
    "check_neutral", Path(__file__).resolve().parent.parent / "tools" / "check_neutral.py"
)
check_neutral = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_neutral)


@pytest.mark.parametrize(
    "line",
    [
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
    ],
)
def test_generic_rules_find(line: str) -> None:
    assert check_neutral.generic(line)


@pytest.mark.parametrize(
    "line",
    [
        "example at 192.0.2.10",
        "version 1.10.2.3",
        "see https://github.com/home-assistant/core",
        "host-a.example.org",
        "Co-Authored-By: Claude <noreply@anthropic.com>",
        "author <someone@users.noreply.github.com>",
        "contact support@github.com",
        "go install golang.org/x/vuln/cmd/govulncheck@v1.9.0",
        "github.com/gorilla/websocket@v1.5.3 and gopkg.in/yaml.v3@v3.0.1",
        "ws://test-only@127.0.0.1:1/ and user@127.0.0.1",
        "Home Assistant at home assistant level",
        "date: 2026-12-09",
        "## 0.1.0 (2026-12-09)",
        "the path `/home/assistant/config` in quotes is a placeholder",
    ],
)
def test_generic_rules_allow(line: str) -> None:
    assert not check_neutral.generic(line)


def _terms(*words: str):
    return [(re.compile(r"(?<![A-Za-z0-9])" + re.escape(w) + r"(?![A-Za-z0-9])", re.IGNORECASE), "") for w in words]


def test_site_terms_match_whole_words_everywhere() -> None:
    terms = _terms("alice", "hostx")
    assert check_neutral.check_text("decision-makers: Alice", "docs/adr/0001-x.md", terms, None)
    assert check_neutral.check_text("runs on HOSTX", "README.md", terms, None)
    assert not check_neutral.check_text("malice and hostxy", "README.md", terms, None)


def test_publishing_account_is_allowed_where_it_publishes() -> None:
    terms = _terms("acct")
    ok = [
        ("https://github.com/acct/hilferuf", "README.md"),
        ('"codeowners": ["@acct"]', "custom_components/hilferuf/manifest.json"),
        ("Copyright (c) 2026 acct", "LICENSE"),
        ("Merge pull request #1 from acct/branch", "commit abc"),
    ]
    for line, rel in ok:
        assert not check_neutral.check_text(line, rel, terms, "acct"), line
    assert check_neutral.check_text("runs on acct", "README.md", terms, "acct")


def test_missing_list_refuses(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("NEUTRAL_SITE_TERMS", str(tmp_path / "missing"))
    with pytest.raises(SystemExit) as exit_info:
        check_neutral.load_terms()
    assert exit_info.value.code == 2


def test_generic_only_needs_a_reason(monkeypatch) -> None:
    monkeypatch.setenv("NEUTRAL_SITE_TERMS", "none: CI has no list")
    assert check_neutral.load_terms() == (None, "CI has no list")


def test_list_directory_reads_every_txt(monkeypatch, tmp_path) -> None:
    (tmp_path / "a.txt").write_text("# comment\nperson:alice # use a role\n", encoding="utf-8")
    (tmp_path / "b.txt").write_text("re:\\bhost-\\d+\\b\n", encoding="utf-8")
    monkeypatch.setenv("NEUTRAL_SITE_TERMS", str(tmp_path))
    terms, reason = check_neutral.load_terms()
    assert reason is None
    hits = check_neutral.check_text("Alice on host-7", "README.md", terms, None)
    assert len(hits) == 2
    assert "use a role" in hits[0]


def test_option_looking_revision_is_refused(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("NEUTRAL_SITE_TERMS", "none: test")
    out = tmp_path / "written-by-git"
    assert check_neutral.main(["--commits", f"--output={out}"]) == 2
    assert not out.exists()


GOOD = "acct <123+acct@users.noreply.github.com>"


@pytest.mark.parametrize(
    "person", [GOOD, "GitHub <noreply@github.com>", "bot[bot] <4+bot[bot]@users.noreply.github.com>"]
)
def test_no_reply_identity_is_accepted(person: str) -> None:
    assert not check_neutral.check_identities((person, person), "commit x", None, None)


@pytest.mark.parametrize("person", ["Some One <dev@example.org>", "acct <acct@github.com>"])
def test_identity_without_no_reply_address_is_a_hit(person: str) -> None:
    hits = check_neutral.check_identities((person, GOOD), "commit x", None, None)
    assert len(hits) == 1 and "author address" in hits[0]


def test_site_term_in_author_name_is_a_hit() -> None:
    terms = [(re.compile(r"(?<![A-Za-z0-9])alice(?![A-Za-z0-9])", re.IGNORECASE), "")]
    alice = "Alice Doe <1+acct@users.noreply.github.com>"
    assert len(check_neutral.check_identities((alice, GOOD), "commit x", terms, None)) == 1


def test_publishing_account_as_whole_author_name_is_no_hit() -> None:
    terms = [(re.compile(r"(?<![A-Za-z0-9])acct(?![A-Za-z0-9])", re.IGNORECASE), "")]
    assert not check_neutral.check_identities((GOOD, GOOD), "commit x", terms, "acct")
    longer = "acct Doe <1+acct@users.noreply.github.com>"
    assert len(check_neutral.check_identities((longer, GOOD), "commit x", terms, "acct")) == 1


def test_commits_carry_author_and_committer(monkeypatch, tmp_path) -> None:
    for var in [v for v in os.environ if v.startswith("GIT_")]:
        monkeypatch.delenv(var)  # GIT_DIR or GIT_WORK_TREE would send these commits into the real repository
    git = ["git", "-C", str(tmp_path), "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    for who, mail in (("acct", "1+acct@users.noreply.github.com"), ("Some One", "dev@example.org")):
        subprocess.run(
            [*git, "-c", f"user.name={who}", "-c", f"user.email={mail}", "commit", "-q", "--allow-empty", "-m", "x"],
            check=True,
        )
    monkeypatch.setattr(check_neutral, "ROOT", str(tmp_path))
    commits = check_neutral.commit_messages("HEAD")
    assert commits is not None and len(commits) == 2
    hits = [h for name, people, _ in commits for h in check_neutral.check_identities(people, name, None, None)]
    assert len(hits) == 2 and all("address 'dev@example.org'" in h for h in hits)
    monkeypatch.setenv("NEUTRAL_SITE_TERMS", "none: test")
    assert check_neutral.main(["--commits", "HEAD"]) == 1


def test_unreadable_revision_range_refuses(monkeypatch) -> None:
    monkeypatch.setenv("NEUTRAL_SITE_TERMS", "none: test")
    assert check_neutral.main(["--commits", "no-such-ref..HEAD"]) == 2
