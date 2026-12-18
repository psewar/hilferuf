#!/bin/bash
# Runs the same checks as CI: ruff lint, ruff format check, pytest, and the check for personal and site
# information (ADR-0004) over all files and over the commits of this branch.
# Creates .venv (Python 3.14, uv) on first use. Run from anywhere: bash scripts/check.sh
set -u
cd "$(dirname "$0")/.." || exit 2
UV="${UV:-$(command -v uv || echo "$HOME/.local/bin/uv")}"
[ -x "$UV" ] || { echo "uv not found; install it first (https://docs.astral.sh/uv/)"; exit 2; }
VENV="${HILFERUF_VENV:-.venv}"
if [ ! -x "$VENV/bin/python" ]; then
  "$UV" venv --quiet --python 3.14 "$VENV" || exit 2
fi
"$UV" pip install --quiet --python "$VENV/bin/python" --group test || exit 2
rc=0
"$VENV/bin/python" tools/check_neutral.py
n=$?
[ "$n" -eq 2 ] && exit 2  # no site term list: the tool said how to go on
[ "$n" -ne 0 ] && rc=1
# Whose commits they are (ADR-0006): CI names the author of the pull request or the account that pushed in
# NEUTRAL_COMMITS_BY; a local run checks them as the maintainer's. CI names the commit before a push in
# NEUTRAL_PUSH_BEFORE; a push is checked on the branch's own line, without the commits GitHub made itself.
commits() {
  if [ -n "${NEUTRAL_COMMITS_BY+set}" ]; then set -- "$@" --by "$NEUTRAL_COMMITS_BY"; fi
  "$VENV/bin/python" tools/check_neutral.py --commits "$@"
}
if [ -n "${NEUTRAL_PUSH_BEFORE:-}" ] && [ "$NEUTRAL_PUSH_BEFORE" != 0000000000000000000000000000000000000000 ]; then
  commits "$NEUTRAL_PUSH_BEFORE..HEAD" --push || rc=1
elif git rev-parse --verify --quiet origin/main >/dev/null; then
  commits origin/main..HEAD || rc=1
else
  echo "check_neutral: no origin/main in this checkout, commits not checked"
fi
"$VENV/bin/ruff" check . || rc=1
"$VENV/bin/ruff" format --check . || rc=1
"$VENV/bin/python" -m pytest -q "$@" || rc=1
if [ "$rc" -eq 0 ]; then echo "check: all passed"; else echo "check: FAILED"; fi
[ "$rc" -eq 0 ]
