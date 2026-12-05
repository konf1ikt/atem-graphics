#!/usr/bin/env bash
# Add ATEM Graphics to the Linux application menu with its icon.
#
#   ./scripts/install-linux-menu.sh            install
#   ./scripts/install-linux-menu.sh --remove   uninstall
#
# Installs per-user files only (under ~/.local/share), so no sudo is needed.
# The menu entry launches ./run.sh desktop from this repository, so keep the
# repository where it is, or run this script again after moving it.
set -euo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APPS_DIR="$DATA_HOME/applications"
ICON_ROOT="$DATA_HOME/icons/hicolor"
DESKTOP_FILE="$APPS_DIR/atem-graphics.desktop"

refresh_caches() {
  command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
  command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t "$ICON_ROOT" >/dev/null 2>&1 || true
}

if [[ "${1:-}" == "--remove" ]]; then
  rm -f "$DESKTOP_FILE" \
    "$ICON_ROOT/256x256/apps/atem-graphics.png" \
    "$ICON_ROOT/512x512/apps/atem-graphics.png"
  refresh_caches
  echo "Removed the ATEM Graphics menu entry."
  exit 0
fi

for icon in atem-graphics.png atem-graphics-512.png; do
  if [[ ! -f "$REPO_DIR/assets/icon/$icon" ]]; then
    echo "Error: $REPO_DIR/assets/icon/$icon is missing (run scripts/make_icon.py)" >&2
    exit 1
  fi
done

mkdir -p "$APPS_DIR" "$ICON_ROOT/256x256/apps" "$ICON_ROOT/512x512/apps"
cp "$REPO_DIR/assets/icon/atem-graphics.png" "$ICON_ROOT/256x256/apps/atem-graphics.png"
cp "$REPO_DIR/assets/icon/atem-graphics-512.png" "$ICON_ROOT/512x512/apps/atem-graphics.png"

cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=ATEM Graphics
Comment=Convert PSD lower-thirds and put them on air through an ATEM switcher
Exec="$REPO_DIR/run.sh" desktop
Icon=atem-graphics
Terminal=false
Categories=AudioVideo;Video;
EOF

refresh_caches
echo "Installed the ATEM Graphics menu entry: $DESKTOP_FILE"
