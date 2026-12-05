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
