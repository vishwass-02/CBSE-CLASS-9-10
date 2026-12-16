#!/bin/sh
# Mac and Linux
cd "$(dirname "$0")" || exit 1
if [ ! -f .venv/ready ]; then
  echo "First start: installing. This takes a few minutes."
  python3 -m venv .venv && .venv/bin/python -m pip install -q -r requirements.txt && { .venv/bin/python -m pip install -q -r requirements-scans.txt && .venv/bin/python -m pip install -q --no-deps 'rapidocr>=3.0' || echo 'The scan reader did not install. Papers with real text will still work.'; touch .venv/ready; } || { echo "Setup failed. Check that Python 3.10 or newer is installed and you are online."; exit 1; }
fi
exec .venv/bin/python app.py
