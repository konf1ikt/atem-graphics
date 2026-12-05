#!/usr/bin/env bash
# Start ATEM Graphics from this folder: the app window, or the browser if no
# window can be opened. Sets up .venv with the requirements on first use.
#
#   ./run.sh                     open the app
#   ./run.sh --web               use the browser instead of a window
#   ./run.sh --remote            also allow remote control (see README)
#   ./run.sh --help              all options
#
# The command-line tool is src/main.py (.venv/bin/python src/main.py --help).
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON="$SCRIPT_DIR/.venv/bin/python"

if [[ ! -x "$PYTHON" ]]; then
  echo "Setting up the Python environment in .venv (first run only)..."
  python -m venv .venv
  "$SCRIPT_DIR/.venv/bin/pip" install -r requirements.txt
fi

# Menu entries made by older versions of scripts/install-linux-menu.sh run
# "run.sh desktop"; the window is the default now.
if [[ "${1:-}" == "desktop" ]]; then
  shift
fi

exec "$PYTHON" src/app_main.py "$@"
