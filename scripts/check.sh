#!/bin/bash
# The checks to pass before work is called done: the unit tests and the dashboard
# tests. People, CI and the cloud Stop hook (.claude/hooks/on-stop.sh) run this file.
# It needs no model, no Docker and no secrets. The Docker, wheel and website checks
# are slower or ask the network, so only CI runs them (.github/workflows/ci.yml).
cd "$(dirname "$0")/.." || exit 2

# Set PYTHON to use another one than python3. If it has no pytest, a copy that does
# is kept outside the repo, one per Python version.
python="${PYTHON:-python3}"
if ! "$python" -c 'import pytest' 2>/dev/null; then
  version="$("$python" -c 'import sys; print("%d.%d" % sys.version_info[:2])')" || exit 2
  venv="${XDG_CACHE_HOME:-$HOME/.cache}/dirtywork-check/$version"
  if ! "$venv/bin/python" -c 'import pytest' 2>/dev/null; then
    "$python" -m venv --clear "$venv" && "$venv/bin/python" -m pip install -q pytest || exit 2
  fi
  python="$venv/bin/python"
fi

# Run both even if the first fails. Short output: the hook shows only the last 80 lines.
failed=""
"$python" -m pytest -q --tb=short || failed="$failed unit-tests"
node --test --test-reporter=dot tests/dashboard_*.test.cjs || failed="$failed dashboard-tests"

if [ -n "$failed" ]; then
  echo "check.sh: FAILED:$failed"
  exit 1
fi
echo "check.sh: all checks passed"
