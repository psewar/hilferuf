# AGENTS.md

How this repository is developed. Applies to humans and coding agents alike. Tool-specific files (`CLAUDE.md`) only
import this file.

## What this is

A Home Assistant custom integration (`custom_components/hilferuf`) that provides a speech-to-text entity for a "Hilfe"
wake word pipeline. It always returns the trigger word, plus details from a wrapped speech-to-text engine. Why it is
built this way: [docs/adr](docs/adr/README.md).

## Workflow

- Work on a branch, open a pull request against `main`. The maintainer merges; nobody else merges.
- No pull request with a red CI.
- One topic per pull request.

## Every pull request brings

- Tests for changed behaviour in `tests/` (CI runs all of them, nothing to register).
- Version bump in `custom_components/hilferuf/manifest.json` and `pyproject.toml` (same value) when the integration
  changes, plus an entry in `CHANGELOG.md`.
- UI texts in all languages: `strings.json`, `translations/en.json` (copy of `strings.json`) and `translations/de.json`.
  Every field has a label and a description.
- Documentation in `README.md` (English and German sections) when behaviour or setup changes.
- An ADR in `docs/adr/` (English, MADR 4.0) for every design decision, including deliberately rejected options.
  Accepted ADRs are not rewritten; a new ADR supersedes the old one. The pull request description names the ADR.
- This file updated when the workflow changes. Every path named here must exist.

## Checks

    bash scripts/check.sh

Runs `tools/check_neutral.py` (files, and the commits of the branch: every message, author and committer of the
maintainer's commits), `ruff check`, `ruff format --check` and
`pytest` in a Python 3.14 virtual environment created with [uv](https://docs.astral.sh/uv/). Home Assistant tests need
Linux (or WSL); they import `fcntl`. CI additionally runs `hassfest` and the HACS validation.

## Rules for the code

- **Errors are not control flow.** Check preconditions (entity exists, metadata supported) before acting. `try/except`
  only where no prior check is possible, with a comment that says why. Never parse error texts.
- **Report state as facts.** The entity exposes what happened in its attributes (`last_wrapped_result` and others) with
  fixed values from `const.py`, instead of leaving it to log messages.
- **The alarm path never fails.** Anything after the wake word is optional. A change that can make
  `async_process_audio_stream` return an error or an empty text is a bug (see ADR-0002).
- Code, comments, identifiers, ADRs: English. User-facing texts: English and German.

## Public repository

No names of people, host names, addresses, devices, local paths or stories of a specific installation in code, tests,
docs, commit messages or pull request texts (ADR-0004). Decisions name a role (`decision-makers: maintainer`).
The maintainer, the account in the manifest's documentation URL, commits with the account's GitHub no-reply address
as `user.email`; the check refuses any other author or committer address in the maintainer's pull requests and pushes
(ADR-0005). Everyone else commits under the identity they chose, also in a `Signed-off-by:` line: the check leaves it
to them (ADR-0006).
Examples use placeholders (`host-a.example.org`, `192.0.2.0/24`).

`tools/check_neutral.py` enforces this. Its list of site terms (people, hosts, domains, devices) stays outside the
repository: every `*.txt` in `~/.config/neutral/` or `$NEUTRAL_SITE_TERMS`. Without a list `scripts/check.sh` stops
and says how to go on. Check a pull request description before posting it:

    python3 tools/check_neutral.py --text pr-description.md

## Security

Report security problems privately through the repository's security advisories, not as public issues.
