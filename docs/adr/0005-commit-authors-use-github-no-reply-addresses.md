---
status: proposed
date: 2026-12-09
decision-makers: maintainer (proposed by Claude)
---

# Commit authors and committers use GitHub no-reply addresses, enforced by the check

## Context and Problem Statement

ADR-0004 keeps personal and site information out of the files and the commit messages. A commit also carries the
name and address of its author and committer. A commit made on a machine whose git configuration holds a work or
private address publishes that address and the full name, whatever its message says, and it stays in the history of
every clone. The check of ADR-0004 did not look at these fields, and CI did not check commits at all: its checkout had
no history, so `scripts/check.sh` skipped the commit check.

## Decision Drivers

* The identity of a commit is as public as its message.
* Which machine or tool makes a commit is not under the repository's control, so the check has to catch it.
* The rule has to work without the private list of site terms, so that CI can apply it.

## Considered Options

* Rely on the git configuration of each machine.
* Check author and committer in `tools/check_neutral.py`, and give CI the history it needs.

## Decision Outcome

Chosen option: "Check author and committer", because the git configuration was the weak point: it differs between
machines and tools, and nothing reported it.

`tools/check_neutral.py --commits <range>` checks the author and the committer of every commit next to its message:

* The address must be a GitHub no-reply address: the account's `<id>+<account>@users.noreply.github.com`, a bot's,
  or GitHub's own for merges. This rule is generic and needs no list.
* The name is checked against the site terms. The publishing account as the whole name is no hit, because it is the
  account that publishes.

CI checks out the full history (`fetch-depth: 0`), so `scripts/check.sh` checks the commits of every pull request.
GitHub's test merge commit carries the pull request author's no-reply address and GitHub's, so it passes.

### Consequences

* Good, because a commit with a personal address fails CI before it is merged, whichever machine made it.
* Good, because the address rule needs no private list.
* Bad, because a contributor without a no-reply address has to change `user.email` and rewrite the commit.
* Neutral, because commits that are already published are not checked again.

### Confirmation

Tests in `tests/test_check_neutral.py` cover accepted and rejected identities, a site term in a name, the
publishing-account exception, and a throwaway git repository in which only the commit with an own address is a hit.
CI runs `bash scripts/check.sh` with the full history.
