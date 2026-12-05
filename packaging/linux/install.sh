#!/usr/bin/env bash
# Install ATEM Graphics for the current user (no sudo needed).
#
#   ./install.sh            install or update
#   ./install.sh --remove   uninstall (saved switchers and settings are kept)
#
# Copies the app to ~/.local/share/atem-graphics, adds an "atem-graphics"
# command in ~/.local/bin and an entry with icon in the application menu.
set -euo pipefail

HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/atem-graphics"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$DATA_HOME/applications"
ICON_ROOT="$DATA_HOME/icons/hicolor"
DESKTOP_FILE="$APPS_DIR/atem-graphics.desktop"

refresh_caches() {
  command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
  command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t "$ICON_ROOT" >/dev/null 2>&1 || true
}

if [[ "${1:-}" == "--remove" || "${1:-}" == "--uninstall" ]]; then
  rm -rf "$APP_DIR"
  rm -f "$BIN_DIR/atem-graphics" "$DESKTOP_FILE" \
    "$ICON_ROOT/256x256/apps/atem-graphics.png" "$ICON_ROOT/512x512/apps/atem-graphics.png"
  refresh_caches
  echo "ATEM Graphics was removed. Saved switchers and settings in ~/.config/atem-graphics were kept."
  exit 0
fi

if [[ ! -x "$HERE/app/atem-graphics" ]]; then
  echo "Error: run this script from the extracted ATEM Graphics folder (app/atem-graphics is missing)." >&2
  exit 1
fi

echo "Installing ATEM Graphics to $APP_DIR"
rm -rf "$APP_DIR.new"
mkdir -p "$APP_DIR.new"
cp -a "$HERE/app/." "$APP_DIR.new/"
rm -rf "$APP_DIR"
mv "$APP_DIR.new" "$APP_DIR"

mkdir -p "$BIN_DIR" "$APPS_DIR" "$ICON_ROOT/256x256/apps" "$ICON_ROOT/512x512/apps"
ln -sf "$APP_DIR/atem-graphics" "$BIN_DIR/atem-graphics"
cp "$HERE/icons/atem-graphics.png" "$ICON_ROOT/256x256/apps/atem-graphics.png"
cp "$HERE/icons/atem-graphics-512.png" "$ICON_ROOT/512x512/apps/atem-graphics.png"

cat > "$DESKTOP_FILE" <<DESKTOP
[Desktop Entry]
Type=Application
Name=ATEM Graphics
Comment=Upload PSD lower-thirds to an ATEM switcher and put them on air
Exec="$APP_DIR/atem-graphics"
Icon=atem-graphics
Terminal=false
Categories=AudioVideo;Video;
StartupWMClass=atem-graphics
Actions=browser;

[Desktop Action browser]
Name=Open in web browser
Exec="$APP_DIR/atem-graphics" --web
DESKTOP

refresh_caches
echo
echo "Done. Start ATEM Graphics from your application menu, or run: atem-graphics"
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) echo "(Add $BIN_DIR to your PATH to use the atem-graphics command.)" ;;
esac
