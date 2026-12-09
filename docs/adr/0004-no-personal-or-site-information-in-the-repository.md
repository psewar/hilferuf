---
status: accepted
date: 2026-12-09
decision-makers: maintainer
---

# No personal or site information in the repository, enforced by a check

## Context and Problem Statement

The repository is public. It is written while the integration runs in one real installation, so texts, examples and
commit messages easily pick up names of people, host names, addresses, devices and stories of what happened there.
Each of them tells strangers something about the people and the infrastructure behind the project, and a list of
forbidden words inside the repository would give the same information away.

## Decision Drivers

* Nothing in the repository, its commits or its pull request texts may identify people or allow conclusions about the
  installation it was developed on.
* The check has to run without anyone remembering to do it.
* The list of forbidden words is itself private.

## Considered Options

* Rely on careful writing and review.
* A check in the repository with generic rules plus a list of site terms kept outside the repository.
* Keep the repository private.

## Decision Outcome

Chosen option: "A check with generic rules plus an outside list", because rules in a text are the weakest protection
and a private repository defeats the purpose of sharing the integration.

`tools/check_neutral.py` checks every tracked file, commit messages (`--commits`) and any text (`--text`, for pull
request descriptions). Generic rules (private addresses, foreign host names, e-mail addresses, paths outside the
repository, operations-log wording) live in the code. Site terms (people, hosts, domains, devices) are read from
`~/.config/neutral/*.txt` or `$NEUTRAL_SITE_TERMS`; without a list the check refuses unless a reason for running the
generic rules only is given. Decisions name a role ("maintainer"), never a person; the publishing account is allowed
where it is the publishing location (URLs, code owner, copyright line).

Removing personal or site information from an accepted ADR is an editorial correction, like fixing a typo: the
decision itself does not change, so it needs no superseding ADR.

### Consequences

* Good, because `scripts/check.sh` runs the check with the other checks, locally with the full list.
* Good, because the list never enters the repository.
* Bad, because CI only runs the generic rules (it has no list); the full check depends on the maintainer's machine.
* Bad, because a list can only find what it names; new kinds of information still need attention.

### Confirmation

`bash scripts/check.sh` fails on any hit. Tests in `tests/test_check_neutral.py` cover each generic rule, the site
terms and the publishing-account exception.
