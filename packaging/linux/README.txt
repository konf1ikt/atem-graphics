ATEM Graphics for Linux (x86-64)
================================

Everything the app needs is in this folder; Python does not need to be installed.

Install (adds it to your application menu, no sudo):

    ./install.sh

Or run it straight from this folder without installing:

    ./app/atem-graphics          # opens in its own window
    ./app/atem-graphics --web    # opens in your web browser instead

Uninstall:

    ./install.sh --remove

Notes
- If the window cannot open (for example on a minimal desktop without the
  needed graphics libraries), the app opens in your web browser instead.
- Native file dialogs use tkinter or zenity if installed; otherwise the
  browser's picker is used. Dragging files onto the window always works.
- The switcher must be reachable on UDP port 9910.
- Saved switchers and settings: ~/.config/atem-graphics/config.json

Project page: https://github.com/konf1ikt/atem-graphics
