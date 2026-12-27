#!/usr/bin/env bash
# Build the self-contained Linux release: a folder with the frozen app,
# icons and install.sh, packed as ATEMGraphics-<version>-linux-x86_64.tar.gz.
#
#   scripts/build-linux.sh [version]
#
# Uses $PYTHON (default .venv/bin/python), which needs requirements.txt and
# PyInstaller installed:  .venv/bin/pip install -r requirements.txt PyInstaller==6.22.3
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
VERSION="${1:-dev}"
PYTHON="${PYTHON:-.venv/bin/python}"
NAME="ATEMGraphics-${VERSION}-linux-x86_64"
OUT="dist/release"

rm -rf build/atem-graphics dist/atem-graphics "$OUT/$NAME" "$OUT/$NAME.tar.gz"

# The build date and commit the app shows next to its name.
"$PYTHON" src/build_info.py

"$PYTHON" -m PyInstaller --noconfirm --clean --name atem-graphics \
  --paths src \
  --add-data "assets/icon:assets/icon" \
  --collect-all webview \
  --hidden-import PySide6.QtWebEngineWidgets \
  --hidden-import PySide6.QtWebEngineCore \
  --hidden-import PySide6.QtWebChannel \
  --hidden-import PySide6.QtNetwork \
  --hidden-import PySide6.QtPrintSupport \
  --exclude-module webview.platforms.gtk \
  --exclude-module webview.platforms.cef \
  --exclude-module webview.platforms.winforms \
  --exclude-module webview.platforms.edgechromium \
  --exclude-module webview.platforms.mshtml \
  --exclude-module webview.platforms.cocoa \
  --exclude-module webview.platforms.android \
  --exclude-module PySide6.Qt3DCore --exclude-module PySide6.QtQuick3D \
  --exclude-module PySide6.QtCharts --exclude-module PySide6.QtDataVisualization \
  --exclude-module PySide6.QtGraphs --exclude-module PySide6.QtMultimedia \
  --exclude-module PySide6.QtPdf --exclude-module PySide6.QtBluetooth \
  --exclude-module tkinter.test \
  src/app_main.py

mkdir -p "$OUT/$NAME/icons"
cp -a dist/atem-graphics "$OUT/$NAME/app"
cp assets/icon/atem-graphics.png assets/icon/atem-graphics-512.png "$OUT/$NAME/icons/"
cp packaging/linux/install.sh packaging/linux/README.txt "$OUT/$NAME/"
chmod +x "$OUT/$NAME/install.sh" "$OUT/$NAME/app/atem-graphics"

tar -C "$OUT" -czf "$OUT/$NAME.tar.gz" "$NAME"
echo "Built $OUT/$NAME.tar.gz ($(du -h "$OUT/$NAME.tar.gz" | cut -f1))"
