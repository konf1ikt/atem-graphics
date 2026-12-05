## What's new in {{VERSION}}

- **Remote control.** Run the app from a phone, tablet or another computer on the same network. Set a password and turn it on in *Settings → Remote control*, then open the address it shows on the other device. Remote devices get the whole app; graphics you add come from that device, and folders in Settings are browsed on the computer running the app.
- **Downloads to remote devices.** Exported PNGs, downloaded stills and diagnostics reports download straight to the remote device (several PNGs as one zip), with a download button on each graphic to fetch it again.
- **Switcher connection status.** The selected switcher's dot turns red within a few seconds of it dropping off the network and green again when it is back, with a note in the activity log. Other saved switchers are re-checked while the switcher list is open.
- **Dark theme by default**, whatever the computer's light or dark setting. A theme you pick is still remembered.
- **Readable names on phones.** Graphic names in the list wrap instead of being cut off on narrow screens.
- **Load plan timings.** The activity log shows how long the library, Planning Center and matching each took, to tell a slow network from a library that had to be read again.
- **Simpler launcher (running from source).** `./run.sh` now just opens the app; `./run.sh --web` uses the browser. The command-line tool is `src/main.py`.

**Good to know when updating:** the default *Groups to leave out* is now "Choir, Band". If you never changed this setting, check it in *Settings → Planning Center* and type your own list once. On Windows, the firewall asks about ATEM Graphics the first time remote control starts; allow it on private networks only.

## Download

| System | File | How to install |
| --- | --- | --- |
| **Windows 10/11** (64-bit) | `ATEMGraphics-{{VERSION}}-windows-setup.exe` | Download and double-click. It installs for your user (no admin needed) and adds ATEM Graphics to the Start menu. |
| **Linux** (x86-64) | `ATEMGraphics-{{VERSION}}-linux-x86_64.tar.gz` | Extract it, then run `./install.sh` in the extracted folder. It adds ATEM Graphics to your application menu (no sudo needed). You can also run `./app/atem-graphics` without installing. |

Neither download needs Python or anything else installed.

**Windows:** SmartScreen may say "Windows protected your PC" because the installer is not code-signed. Click **More info → Run anyway**. To uninstall, use *Settings → Apps*.

**Linux:** to uninstall, run `./install.sh --remove`. If the app cannot open its own window, it opens in your web browser instead.

On both systems the switcher must be reachable on UDP port 9910. Saved switchers and settings survive updates and uninstalls.

Prefer working from source? Clone the repository and follow the README.
