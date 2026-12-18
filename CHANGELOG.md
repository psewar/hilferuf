# Changelog

## 0.1.0 (unreleased)

- First version: speech-to-text entity that always returns the trigger word and appends details from a wrapped engine.
- Repository: check for personal and site information in files and commit messages (ADR-0004); ADRs name a role
  instead of a person.
- `tools/check_neutral.py`: a version pin (`tool@v1.9.0`), a GitHub address and a loopback address are no e-mail
  addresses; `--commits` refuses a revision that looks like an option instead of passing it to `git log`.
- `tools/check_neutral.py --commits` also checks author and committer: only GitHub no-reply addresses, no site
  term in the name (ADR-0005). CI checks out the full history, so it checks the commits of every pull request.
- `tools/check_neutral.py --commits` holds only the maintainer's commits to GitHub no-reply addresses (ADR-0006):
  `--by` names the account that brought the commits, someone else's keep their identity, also in a `Signed-off-by:`
  line; `--push` checks a push without the merges and squashes GitHub committed. CI passes the pull request author or
  the account that pushed, and now also checks pushes to `main`.
