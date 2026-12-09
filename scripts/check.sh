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
if git rev-parse --verify --quiet origin/main >/dev/null; then
  "$VENV/bin/python" tools/check_neutral.py --commits origin/main..HEAD || rc=1
else
  echo "check_neutral: no origin/main in this checkout, commit messages not checked"
fi
"$VENV/bin/ruff" check . || rc=1
"$VENV/bin/ruff" format --check . || rc=1
"$VENV/bin/python" -m pytest -q "$@" || rc=1
if [ "$rc" -eq 0 ]; then echo "check: all passed"; else echo "check: FAILED"; fi
[ "$rc" -eq 0 ]
