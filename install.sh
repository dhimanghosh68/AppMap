#!/usr/bin/env bash
set -euo pipefail

APP_NAME="appmap"
INSTALL_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/appmap"
VENV_DIR="$INSTALL_ROOT/venv"
BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
APP_BIN="$BIN_DIR/appmap"

usage() {
    cat <<USAGE
AppMap Linux installer

Usage:
  ./install.sh              Install or upgrade AppMap
  ./install.sh --uninstall  Remove the AppMap installation

Installation:
  Virtual environment: $VENV_DIR
  Command:              $APP_BIN
USAGE
}

fail() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

uninstall() {
    rm -rf "$INSTALL_ROOT"
    rm -f "$APP_BIN"

    printf '\nAppMap has been uninstalled.\n'

    if [ -d "$BIN_DIR" ] && [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
        printf 'Note: %s is not currently in PATH.\n' "$BIN_DIR"
    fi
}

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
    usage
    exit 0
fi

if [[ "${1:-}" == "--uninstall" ]]; then
    uninstall
    exit 0
fi

if [[ $# -ne 0 ]]; then
    usage >&2
    exit 2
fi

command -v python3 >/dev/null 2>&1 ||
    fail "python3 is required."

PYTHON="$(command -v python3)"

python_version="$("$PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"

if ! "$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)'; then
    fail "Python 3.10 or newer is required; found Python $python_version."
fi

"$PYTHON" -m venv --help >/dev/null 2>&1 ||
    fail "Python venv support is unavailable. Install your distribution's python3-venv package."

mkdir -p "$INSTALL_ROOT" "$BIN_DIR"

printf 'Installing AppMap...\n'
printf '  Python: %s\n' "$PYTHON"
printf '  Environment: %s\n' "$VENV_DIR"
printf '  Command: %s\n' "$APP_BIN"

if [ ! -x "$VENV_DIR/bin/python" ]; then
    rm -rf "$VENV_DIR"
    "$PYTHON" -m venv "$VENV_DIR"
fi

"$VENV_DIR/bin/python" -m pip install --upgrade pip >/dev/null
"$VENV_DIR/bin/python" -m pip install --upgrade .

ln -sfn "$VENV_DIR/bin/appmap" "$APP_BIN"

printf '\nAppMap installed successfully.\n'
printf 'Run:\n'
printf '  %s --help\n' "$APP_BIN"

case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *)
        printf '\n%s is not currently in PATH.\n' "$BIN_DIR"
        printf 'For the current shell, run:\n'
        printf '  export PATH="%s:$PATH"\n' "$BIN_DIR"
        ;;
esac
