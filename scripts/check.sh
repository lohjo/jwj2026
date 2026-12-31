#!/usr/bin/env bash
# Every check for SENTINEL, in one command. Run from anywhere:
#   bash scripts/check.sh
# Works on Linux CI and on Windows under Git Bash.
set -uo pipefail

cd "$(dirname "$0")/.."

# Prefer the project virtualenv, then an active one, then whatever is on PATH.
if [ -x ".venv/Scripts/python.exe" ]; then
  PY=".venv/Scripts/python.exe"
elif [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PY="python3"
else
  PY="python"
fi

# verify_hackathon.py prints box-drawing characters, which crash on a Windows
# console that defaults to cp1252.
export PYTHONIOENCODING=utf-8

failed=""

run() {
  local name="$1"
  shift
  echo ""
  echo "=== $name ==="
  if "$@"; then
    echo "--- $name: ok"
  else
    echo "--- $name: FAILED"
    failed="$failed $name"
  fi
}

run "compile" "$PY" -m compileall -q app.py agent.py config.py telegram_bot.py \
  verify_gcp.py verify_hackathon.py pipeline media research_agent db tests
run "tests" "$PY" -m pytest tests -q
run "repo invariants" "$PY" verify_hackathon.py

echo ""
if [ -n "$failed" ]; then
  echo "FAILED:$failed"
  echo ""
  echo "What to do:"
  echo "  compile          a module has a syntax error; read the traceback above."
  echo "  tests            run '$PY -m pytest tests -v' for the failing test name."
  echo "  repo invariants  verify_hackathon.py lists each failed check by name;"
  echo "                   each one names the file and the string it expected."
  exit 1
fi

echo "All checks passed."
