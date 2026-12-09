#!/usr/bin/env python3
r"""Keeps the repository free of personal and site information (ADR-0004).

    python3 tools/check_neutral.py                 every tracked or new (not ignored) file of the repository
    python3 tools/check_neutral.py --text FILE...  any text, e.g. a commit message or a pull request description
    python3 tools/check_neutral.py --commits REV   all commits in REV (e.g. origin/main..HEAD)

A commit is checked by its message and by its author and committer (ADR-0005): their addresses must be GitHub
no-reply addresses (<id>+<account>@users.noreply.github.com, a bot's, or GitHub's own for merges), their names hold no
site term.

Two kinds of rules:
- Generic rules, here in the code: private and carrier-grade NAT addresses (examples use 192.0.2.0/24 or
  2001:db8::/32), host names in URLs that are neither placeholders (*.example, *.invalid, *.test, example.org) nor a
  public site in PUBLIC, e-mail addresses other than GitHub's, placeholders and loopback (a version pin such as
  name@v1.2.3 is no address), paths outside the repository
  (/mnt/<drive>/, /home/<user>/, C:\Users\<user>\, \\wsl$\), and the wording of an operations log ("first real
  test", "at home", "since 2026-12-09").
- Site terms: names of people, host names, domains, devices and paths of one installation. They stay outside the
  repository, because a list in here would give them away. Every *.txt file in $NEUTRAL_SITE_TERMS (a file or a
  directory), else in ~/.config/neutral/. One term per line, matched as a whole word without regard to case;
  "re:<regex>" for a regular expression; "person:<name>" for a person (no exception anywhere: decisions name a role
  such as "maintainer"). "#" starts a comment line; " # " after a term starts a hint printed with each hit. Without a
  list the check refuses (exit 2) and says how to go on, or runs the generic rules only with
  NEUTRAL_SITE_TERMS="none: <reason>"; the reason is printed with every run.

Not matched: the publishing account (from the manifest's documentation URL) as "@account", as "<account>/" (URLs,
merge commits), as the whole name of a commit's author or committer and in the copyright line of LICENSE. This file
itself is checked against site terms only.
Exit 0 clean, 1 hits (file:line and what matched), 2 no site list or git cannot list the commits.
"""

import glob
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SELF = os.path.abspath(__file__)
SELF_TEST = os.path.join(ROOT, "tests", "test_check_neutral.py")  # its cases are what the rules look for
MANIFEST = os.path.join(ROOT, "custom_components", "hilferuf", "manifest.json")

PUBLIC = (
    "adr.github.io",
    "anthropic.com",
    "astral.sh",
    "claude.com",
    "esphome.io",
    "github.com",
    "github.io",
    "home-assistant.io",
    "hacs.xyz",
    "huggingface.co",
    "pypi.org",
    "python.org",
    "semver.org",
)
PLACEHOLDER_SUFFIXES = (".example", ".invalid", ".test", ".localhost", "example.org", "example.com", "example.net")
SITE_NETS_V4 = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10")]
SITE_V6 = re.compile(r"^(?:f[cd][0-9a-f]{0,2}|fe[89ab][0-9a-f]?|(?!2001:0?db8:)[23][0-9a-f]{3}):", re.IGNORECASE)

IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w]|\.\d)")
IPV6 = re.compile(r"(?<![\w:.])[0-9a-fA-F]{1,4}:[0-9a-fA-F]{0,4}:[0-9a-fA-F:]*(?:/\d{1,3})?(?![\w:])")
URL_HOST = re.compile(r"\b(?:https?|wss?|ssh|mqtts?|tcp)://(?:[^@/\s\"'`<>]+@)?([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
EMAIL_ALLOWED = ("users.noreply.github.com", "noreply.github.com", "github.com", "anthropic.com", *PLACEHOLDER_SUFFIXES)
VERSION_PIN = re.compile(r"v?\d+(?:\.\d+)+")  # go install tool@v1.9.0, module@v0.31.0: a version, not a mail domain
OUTSIDE_PATHS = re.compile(
    r"/mnt/[a-z]/|/home/(?!assistant\b)[a-z_][\w.-]*/|[A-Za-z]:\\+Users\\+|[\\/]{2}wsl(?:\.localhost|\$)[\\/]",
    re.IGNORECASE,
)
OPERATIONS = re.compile(
    r"\bfirst real\b|\breal test\b|\blive[- ]probe\b|\bin the pilot\b|\bhome network\b|\bin the house\b"
    r"|\bat home\b(?!\s+assistant)|\bour (?:house|kids|children|family|satellites?)\b"
    r"|\bmy (?:house|kids|children|family)\b"
    r"|\bim Haus\b|\bzu Hause\b|\bdaheim\b|\bunsere[nrm]? (?:Kinder|Familie|Satelliten)\b",
    re.IGNORECASE,
)
DATED = re.compile(
    r"\b(?:on|since|until|as of)\s+20\d\d-[01]\d-[0-3]\d\b|\b(?:am|seit|bis|vom)\s+[0-3]?\d\.[01]?\d\.", re.IGNORECASE
)
DATE_ALLOWED = re.compile(r"^(?:date|decision-makers):|Backfilled on|decided on|^## \d", re.IGNORECASE)
QUOTED = re.compile(r"\"[^\"]*\"|`[^`]*`")


def generic(line: str) -> list[str]:
    """What the generic rules find in one line."""
    found = []
    for m in IPV4.finditer(line):
        parts = m.group().split(".")
        if any(len(p) > 1 and p[0] == "0" or int(p) > 255 for p in parts):
            continue  # a version string, no address
        if any(ipaddress.ip_address(m.group()) in n for n in SITE_NETS_V4):
            found.append(f"site address {m.group()}")
    for m in IPV6.finditer(line):
        if m.group().count(":") >= 2 and SITE_V6.match(m.group()):
            found.append(f"address {m.group()}")
    for m in URL_HOST.finditer(line):
        host = m.group(1).lower().rstrip(".")
        if re.fullmatch(r"[\d.]+", host):
            continue  # an IPv4 literal: the address rule decides
        if host.endswith(PLACEHOLDER_SUFFIXES) or any(host == p or host.endswith("." + p) for p in PUBLIC):
            continue
        found.append(f"host name {host} (use a placeholder like host-a.example.org, or add a public site to PUBLIC)")
    for m in EMAIL.finditer(line):
        domain = m.group(1).lower()
        kind = _loopback_or_address(domain)
        if kind == "loopback" or (not kind and VERSION_PIN.fullmatch(domain)) or domain.endswith(EMAIL_ALLOWED):
            continue
        found.append(f"e-mail address {m.group()}")
    m = OUTSIDE_PATHS.search(line)
    if m:
        found.append(f"path outside the repository {m.group()!r}")
    plain = QUOTED.sub("", line)
    m = OPERATIONS.search(plain)
    if m:
        found.append(f"operations log {m.group()!r} (state the design, not what happened at one installation)")
    if not DATE_ALLOWED.search(line):
        m = DATED.search(plain)
        if m:
            found.append(f"dated observation {m.group()!r}")
    return found


def _loopback_or_address(domain: str) -> str:
    """'loopback' for 127.0.0.0/8, 'address' for any other IPv4 literal, '' for a name or version."""
    if not re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}", domain) or any(int(p) > 255 for p in domain.split(".")):
        return ""
    return "loopback" if ipaddress.ip_address(domain).is_loopback else "address"


def load_terms() -> tuple[list | None, str | None]:
    """Site terms as (pattern, hint) and None, or None and the reason why the generic rules alone run."""
    setting = os.environ.get("NEUTRAL_SITE_TERMS", "")
    if setting.lower().startswith("none:") and setting[5:].strip():
        return None, setting[5:].strip()
    place = os.path.expanduser(setting or "~/.config/neutral")
    files = (
        sorted(glob.glob(os.path.join(place, "*.txt")))
        if os.path.isdir(place)
        else ([place] if os.path.isfile(place) else [])
    )
    if not files:
        sys.stderr.write(
            f"check_neutral: no site term list at {place}.\n"
            "  Next step: write the names of people, host names, domains and paths of your installation into a .txt\n"
            "  file there, one per line (an empty file is fine), or set NEUTRAL_SITE_TERMS to a file or directory,\n"
            '  or to "none: <reason>" for the generic rules only.\n'
        )
        sys.exit(2)
    terms = []
    for path in files:
        with open(path, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                t, _, hint = line.partition(" # ")
                t, hint = t.strip(), hint.strip()
                if t.startswith("person:"):
                    t = t[len("person:") :].strip()
                if t.startswith("re:"):
                    terms.append((re.compile(t[3:], re.IGNORECASE), hint))
                elif t:
                    terms.append(
                        (re.compile(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])", re.IGNORECASE), hint)
                    )
    return terms, None


def publishing_account() -> str | None:
    """The account of the publishing location, from the manifest's documentation URL."""
    with open(MANIFEST, encoding="utf-8") as f:
        url = json.load(f).get("documentation", "")
    m = re.match(r"https://github\.com/([^/]+)/", url)
    return m.group(1) if m else None


def repo_files() -> list[str]:
    git = shutil.which("git")
    out = subprocess.run(
        [git, "-C", ROOT, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        capture_output=True,
        check=True,
    ).stdout
    names = [p for p in out.decode("utf-8").split("\0") if p]
    return sorted(p for p in names if os.path.isfile(os.path.join(ROOT, p)))


def check_text(text: str, rel: str, terms, account: str | None, own: bool = False) -> list[str]:
    hits = []
    for no, line in enumerate(text.splitlines(), 1):
        found = [] if own else generic(line)
        plain = line
        if account:
            plain = re.sub(rf"github\.com/{re.escape(account)}/", "github.com/", plain, flags=re.IGNORECASE)
            plain = plain.replace("@" + account, "@")
            plain = re.sub(rf"(?<![\w-]){re.escape(account)}/", "/", plain)  # "account/branch" in merge commits
            if rel == "LICENSE" and line.startswith("Copyright"):
                plain = plain.replace(account, "")
        for pattern, hint in terms or []:
            m = pattern.search(plain)
            if m:
                found.append(f"site term {m.group()!r}" + (f": {hint}" if hint else ""))
        hits += [f"{rel}:{no}: {what}" for what in found]
    return hits


def check_file(path: str, rel: str, terms, account: str | None) -> list[str]:
    with open(path, "rb") as f:
        raw = f.read()
    if b"\0" in raw[:8192]:
        return []  # binary
    own = os.path.abspath(path) in (SELF, SELF_TEST)
    return check_text(raw.decode("utf-8", errors="replace"), rel, terms, account, own)


def commit_messages(rev: str) -> list[tuple[str, tuple[str, str], str]] | None:
    """The commits in rev as (name, (author, committer) as "Name <address>", message), or None when git cannot list
    them."""
    done = subprocess.run(
        [shutil.which("git"), "-C", ROOT, "log", "--format=%h%x00%an <%ae>%x00%cn <%ce>%x00%B%x01", rev, "--"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if done.returncode != 0:
        return None
    commits = []
    for entry in (e.strip("\n") for e in done.stdout.split("\x01") if e.strip()):
        short, author, committer, message = entry.split("\0", 3)
        commits.append((f"commit {short}", (author, committer), message))
    return commits


# A published commit names its author and committer. Only GitHub's no-reply addresses keep the person's own address
# (work, private domain) out of the history: the account's no-reply address, a bot's, and GitHub's own for merges.
IDENTITY = re.compile(r"^(?P<name>.*) <(?P<address>[^<>]*)>$")


def check_identities(people: tuple[str, str], name: str, terms, account: str | None) -> list[str]:
    """Author and committer of one commit: the address must be a GitHub no-reply one, the name holds no site term.
    The publishing account as the whole name is no hit: it is the one that publishes."""
    hits = []
    for role, person in zip(("author", "committer"), people, strict=True):
        m = IDENTITY.match(person)
        address = m.group("address").lower() if m else ""
        if not (address.endswith("@users.noreply.github.com") or address == "noreply@github.com"):
            hits.append(
                f"{name}: {role} address {address!r} is no GitHub no-reply address (set user.email to the account's"
                " <id>+<account>@users.noreply.github.com and rewrite the commit before it is pushed)"
            )
        shown = m.group("name") if m else person
        if not (account and shown.strip().lower() == account.lower()):
            hits += check_text(shown, f"{name} {role}", terms, account)
    return hits


def main(argv: list[str]) -> int:
    terms, why_generic_only = load_terms()
    account = publishing_account()
    if argv[:1] == ["--text"]:
        hits = [h for p in argv[1:] for h in check_file(p, p, terms, account)]
        count = len(argv[1:])
    elif argv[:1] == ["--commits"] and len(argv) == 2:
        if argv[1].startswith("-"):  # it would reach git log as an option (e.g. --output=<file>)
            print(f"check_neutral: {argv[1]!r} is no revision range", file=sys.stderr)
            return 2
        msgs = commit_messages(argv[1])
        if msgs is None:
            print(f"check_neutral: git cannot list the commits {argv[1]!r}; name a revision range", file=sys.stderr)
            return 2
        hits = [
            h
            for name, people, text in msgs
            for h in check_identities(people, name, terms, account) + check_text(text, name, terms, account)
        ]
        count = len(msgs)
    else:
        files = repo_files()
        hits = [h for r in files for h in check_file(os.path.join(ROOT, r), r, terms, account)]
        count = len(files)
    if why_generic_only:
        print(f"check_neutral: generic rules only, no site terms: {why_generic_only}")
    if hits:
        print("check_neutral: no personal or site information in the repository (ADR-0004):", file=sys.stderr)
        print("\n".join("  " + h for h in hits), file=sys.stderr)
        return 1
    print(f"check_neutral: {count} checked, clean")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
