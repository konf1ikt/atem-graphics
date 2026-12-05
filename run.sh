#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ ! -d .venv ]]; then
  python -m venv .venv
  "$SCRIPT_DIR/.venv/bin/pip" install -r requirements.txt
fi

PYTHON="$SCRIPT_DIR/.venv/bin/python"

if [[ ! -x "$PYTHON" ]]; then
  echo "Error: Python virtual environment is missing at .venv/bin/python" >&2
  exit 1
fi

if [[ ! -f requirements.txt ]]; then
  echo "Error: requirements.txt not found" >&2
  exit 1
fi

usage() {
  echo "Usage: ./run.sh <mode> [args...]"
  echo
  echo "Modes:"
  echo "  web       Run local browser UI (args passed to src/ui.py)"
  echo "  desktop   Run native desktop UI (args passed to src/ui.py; --desktop is forced)"
  echo "  cli       Run CLI tool (args passed to src/main.py)"
  echo
  echo "Examples:"
  echo "  ./run.sh web --port 8000"
  echo "  ./run.sh desktop --port 8000"
  echo "  ./run.sh cli --ip 192.168.1.240 --psd lower-third.psd --still-slot 1 --upload"
}

choose_mode_interactive() {
  local mode=""

  if [[ -n "${DISPLAY:-}" ]] && command -v zenity >/dev/null 2>&1; then
    mode="$(zenity --list \
      --title="ATEM Graphics Launcher" \
      --text="Select launch mode" \
      --column="Mode" web desktop cli \
      --height=260 --width=360 2>/dev/null || true)"
    if [[ -n "$mode" ]]; then
      printf '%s\n' "$mode"
      return 0
    fi
  fi

  echo "Select launch mode:"
  echo "  1) web"
  echo "  2) desktop"
  echo "  3) cli"
  echo "  4) help"
  printf "Choice [1-4]: "
  read -r choice
  case "$choice" in
    1) mode="web" ;;
    2) mode="desktop" ;;
    3) mode="cli" ;;
    4) mode="help" ;;
    *)
      echo "Error: invalid selection" >&2
      return 1
      ;;
  esac

  printf '%s\n' "$mode"
}

collect_cli_args() {
  local cli_line=""

  if [[ -n "${DISPLAY:-}" ]] && command -v zenity >/dev/null 2>&1; then
    cli_line="$(zenity --entry \
      --title="ATEM CLI Arguments" \
      --text="Enter CLI args for src/main.py (for example: --ip 192.168.1.240 --still-slot 1)" \
      --entry-text="" 2>/dev/null || true)"
  else
    echo "Enter CLI args for src/main.py (leave blank to see --help):"
    read -r cli_line
  fi

  if [[ -z "$cli_line" ]]; then
    printf '%s\n' "--help"
    return 0
  fi

  printf '%s\n' "$cli_line"
}

if [[ $# -lt 1 ]]; then
  MODE="$(choose_mode_interactive)" || exit 1
else
  MODE="$1"
  shift
fi

# If CLI mode is chosen interactively, gather optional arguments.
if [[ "$MODE" == "cli" && $# -eq 0 ]]; then
  CLI_LINE="$(collect_cli_args)"
  # shellcheck disable=SC2206
  CLI_ARGS=( $CLI_LINE )
  set -- "${CLI_ARGS[@]}"
fi

case "$MODE" in
  web)
    exec "$PYTHON" src/ui.py "$@"
    ;;
  desktop)
    exec "$PYTHON" src/ui.py --desktop "$@"
    ;;
  cli)
    exec "$PYTHON" src/main.py "$@"
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    echo "Error: unknown mode '$MODE'" >&2
    usage
    exit 1
    ;;
esac
