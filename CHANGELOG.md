# Changelog

## 0.1.0 (unreleased)

- First version: speech-to-text entity that always returns the trigger word and appends details from a wrapped engine.
- Repository: check for personal and site information in files and commit messages (ADR-0004); ADRs name a role
  instead of a person.
- `tools/check_neutral.py`: a version pin (`tool@v1.9.0`), a GitHub address and a loopback address are no e-mail
  addresses; `--commits` refuses a revision that looks like an option instead of passing it to `git log`.
