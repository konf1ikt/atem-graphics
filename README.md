<img src="assets/icon/atem-graphics-512.png" alt="ATEM Graphics icon" width="96" align="right" />

# ATEM Graphics

A small local tool for getting Photoshop lower-thirds onto a Blackmagic ATEM
switcher. It converts a PSD to a transparent PNG, uploads it to a media-pool
still slot, and takes it to air through a downstream keyer (DSK). It runs as a
browser UI, a native desktop window, or a command-line tool.

Slot, media player and DSK numbers are one-based and match ATEM Software
Control.

## Download

**Most people should download a ready-made build from the
[Releases page](https://github.com/konf1ikt/atem-graphics/releases/latest).** Neither
download needs Python, Git or anything else installed.

| System | Download | Install |
| --- | --- | --- |
| Windows 10/11 (64-bit) | `ATEMGraphics-<version>-windows-setup.exe` | Double-click it and follow the steps. It installs for your user without an admin prompt and adds a Start-menu entry. Uninstall from *Settings → Apps*. |
| Linux (x86-64) | `ATEMGraphics-<version>-linux-x86_64.tar.gz` | Extract it and run `./install.sh` in the extracted folder to add it to your application menu (no sudo). Or run `./app/atem-graphics` without installing. Uninstall with `./install.sh --remove`. |

Windows SmartScreen may warn that the installer is from an unknown publisher,
because it is not code-signed: click **More info → Run anyway**.

The rest of this README is for running from source (cloning the repository)
and for building the downloads yourself.

## What it does

- Flattens a PSD to a lossless RGBA PNG, keeping transparency.
- Converts and uploads artwork to media-pool still slots: drag in PSDs,
  images or whole folders and they go into consecutive slots.
- Finds ATEM switchers on the local network and remembers them by name.
- Downloads a still from the media pool as a transparent PNG.
- Clears a still slot (empties it, like Clear in ATEM Software Control).
- Points a media player at an existing still, routes its fill/key pair to a DSK
  and puts it on air.
- Takes the DSK off air without deleting the still, so the graphic can be reused.

## Requirements

- Python 3.12 (the Windows build uses 3.12; the tests also pass on 3.13).
- An ATEM switcher reachable on your network. The ATEM protocol uses UDP port
  9910, so make sure no firewall blocks it.
- For the Windows build only: the `py` launcher and Git (see
  [Windows app](#windows-app)).

## Setup (Linux and macOS)

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

`./run.sh` creates the virtual environment and installs the requirements for
you on first use, so this step is optional.

### Linux notes (CachyOS/Arch)

Native file and folder dialogs use tkinter (or zenity if it is installed):

```bash
sudo pacman -S tk
```

If desktop mode reports Qt xcb/wayland plugin problems:

```bash
sudo pacman -S qt6-wayland xcb-util-cursor
```

To add ATEM Graphics, with its icon, to your application menu (per-user, no
sudo; the entry launches `./run.sh` from this folder):

```bash
./scripts/install-linux-menu.sh            # install
./scripts/install-linux-menu.sh --remove   # uninstall
```

## Running it

```bash
./run.sh                 # the app in its own window (the browser if no window can open)
./run.sh --web           # the app in your web browser
./run.sh --remote        # also allow remote control (see below)
./run.sh --help          # all options
```

`./run.sh` takes the same options as the packaged Linux app. You can also
start the UI server directly:

```bash
.venv/bin/python src/ui.py                # browser, http://127.0.0.1:8000
.venv/bin/python src/ui.py --desktop      # native window
.venv/bin/python src/ui.py --no-browser   # do not open a browser tab
```

The command-line tool is `src/main.py`; see [Command line](#command-line).

If the chosen port is busy, the UI tries the next nine ports and prints the
address it ended up on.

## Using the UI

The window has three parts: the **switcher picker** in the top bar, the
**Graphics** list on the left and the **Program** controls on the right. An
activity log sits at the bottom; click it to see past results and their logs.

### Choosing a switcher

Click the switcher button in the top bar.

- **Scan** looks for ATEM switchers on your local network (every /24 the
  computer has an address on) by sending the first packet of the ATEM
  handshake to UDP port 9910. Switchers that answer are listed with their
  model name. To scan another subnet, type it in the box first, for example
  `192.168.10.0/24` (several can be separated by commas; up to 1024
  addresses).
- **Save** keeps a switcher in the list by name and address; click the pencil
  to rename it, the bin to forget it, and the refresh icon to check that it
  answers. You can also add one by typing its address.
- The dot next to a switcher shows whether it answered: green online, red not
  responding. The selected switcher's dot follows the app's live connection
  to it, so it turns red within a few seconds of the switcher dropping off the
  network (or not finishing its connection within 8 seconds) and green again
  when it is back; both are noted in the activity log. While the switcher
  list is open, the other saved switchers are checked every 20 seconds with a
  single handshake packet, so the check does not take up one of the
  switcher's connection places.

Saved switchers, the last switcher used and the other settings are kept in a
small JSON file (shown under Settings), so they survive restarts and port
changes:

| System | Location |
| --- | --- |
| Windows | `%APPDATA%\ATEM Graphics\config.json` |
| macOS | `~/Library/Application Support/ATEM Graphics/config.json` |
| Linux | `~/.config/atem-graphics/config.json` |

Set `ATEM_CG_CONFIG_DIR` to use another folder.

### Adding graphics

Drag PSD files, images or whole folders anywhere onto the window, or use
**Add files** / **Add folder**. PSD, PSB, PNG, JPG, TIFF, BMP and WebP are
accepted. A folder adds the supported files directly inside it (not
subfolders), sorted by name. Each file gets a preview and is assigned to a
still slot in list order, starting at **First still slot**.

- **Upload** converts each file and uploads it to its slot over a single
  switcher connection. One failed file does not stop the rest; its error is
  shown on its row. Uploaded rows get a play button that takes that slot to
  air.
- **Export PNG** only writes the flattened PNGs; no switcher is needed.

Converted PNGs go to the folder set under **Settings → Save PNGs to**. When
that is empty, a PSD's PNG is written next to the PSD; dropped files (which
the browser hands over without a path) are exported to your Downloads folder.

### This week's leaders (Planning Center)

The **Service** panel reads a plan from Planning Center Online and lines up a
lower third for each person in its **Leader** column.

Set it up once in **Settings**:

1. **Library folder:** the folder of lower-third PSDs. Each PSD is indexed by
   the name inside it (file names like `RIO.psd` or `QUINN T.psd` are not
   enough), and the index is cached, so only new or changed files are read
   again.
2. **Font:** the font file the lower thirds use (for example
   `AvenirLTStd-Book.otf`). It is only needed for creating new ones and is not
   part of this repository.
3. **Template** (optional): a name lower third to copy the layout from. When
   empty, the app picks a typical one from the library.
4. **Planning Center:** an application ID and secret from a Personal Access
   Token (api.planningcenteronline.com → Personal Access Tokens). **Save and
   test** checks them before storing them in a file only your user account
   can read; they are never shown again or written to the main settings.
5. **Leader column** and **Groups to leave out** (Choir, Praise Team, …) can
   be changed if your plans use other names.

Then pick the service type and a date (or leave the date empty for the next
plan) and click **Load plan**. The service type list next to **Load plan** has
every service type in your Planning Center account, and the app remembers the
one you used last. **All service types** loads every plan on that date (or, with
no date, on the next date any service type has a plan), for example both a
9:00 and an 11:00 service, and merges their leaders. Each leader is listed
once, in service order, with the items they lead:

| Status | Meaning |
| --- | --- |
| Found | One graphic in the library has this name |
| Confirm | Likely graphics, for example "Pastor Dana" → "Rev. DANA REYES" or "Pat M" → "PAT MORENO": click the right one |
| Chosen | You picked this graphic before; the choice is remembered for next time |
| Missing | Nothing in the library: **Create** one |
| Skipped | You chose to leave this leader out (also remembered) |

**Change** searches the library. **Create** on a leader's row suggests text in the library's
style ("Lindqvist family" → "The LINDQVIST FAMILY") with a live preview; it is
drawn from the template with the bar and green line sized to the name, at
1920×1080, and saved as a PNG in the library's `generated` folder (**Add files** opens the
library, so it is one folder down). **Split**
turns a cell like "Robin Hale, Theo & Mara and kids" into one row per
person. **Add to Graphics** puts the ticked lower thirds into the Graphics list
in service order, ready to upload to consecutive still slots.

**Create** at the top of the Service panel is always there, with or without a
plan or Planning Center: type the name (and an optional second line), check
the preview, then **Save to library**, or **Save and add to Graphics** to put
it straight into the Graphics list. It needs the library folder and font set
in Settings, like any new lower third.

### Program controls

The top of the Program panel shows, live, what the selected DSK is doing: on
air or ready, and the name and slot of the still it shows, plus any other DSK
that is on air. The Still slot field shows the name of the selected slot. The
app keeps one connection open to the selected switcher for this, so changes
made on the switcher's own buttons or in ATEM Software Control show up too.

| Control | What it does |
| --- | --- |
| Still slot | The media-pool slot to work with (1-based) |
| Media player, Downstream keyer | Which media player and DSK to use; only the ones the switcher has are offered |
| Take to air / Take off air | One button for both, like the DSK's own button on the switcher. Off air, it selects the still on the media player and puts the DSK on air; on air (red), it takes the DSK off and leaves the still in the media pool. It goes by the switcher's real state when you press it, and is ignored while a fade is running |
| Switch to slot | While a graphic is on air: replaces it with the selected slot |
| Transition: Cut / Fade | Cut switches the DSK instantly. Fade mixes it on or off over the time you set (in seconds; the app converts it to frames for the switcher's video mode). A fade changes the DSK's rate setting on the switcher, as setting it in ATEM Software Control would |
| Download | Saves the still as `atem-still-<slot>.png` in the PNG folder (Downloads by default) |
| Clear slot | Empties the slot in the media pool, like Clear in ATEM Software Control (click twice to confirm) |

### Still slots

The **Still slots** panel shows a small preview and the name of what is in
every slot, and marks a slot that is on air. Click one, or move with the arrow
keys, to make it the slot the Program panel works with; nothing changes on the switcher until you use a
button there. The app downloads each still once, in the background, and keeps
the small preview in `still-previews` in its settings folder.

**Settings** (gear icon) has **Keep transparency** (on by default), **Detailed
logs** for debug output, the PNG folder, and **On/off air key**: a key that does
the same as the Take to air button while the app's window is in front.

The theme button next to it opens a menu: dark (the default), light, or a high-contrast control-room theme.
The app remembers the choice.

**Run diagnostics** (in Settings) tests the selected switcher without
changing anything on it and saves a text report: model, firmware protocol
version, video mode, how many DSKs, media players and still slots it reports,
connection timings, and what is on air. Attach it when reporting a problem
with a switcher model. From the command line:
`.venv/bin/python src/main.py --ip 192.168.1.240 --diagnose`.

### Artwork size

Uploaded images must match the switcher's video resolution. As a convenience,
1280x720 artwork is scaled up to a 1920x1080 switcher; any other mismatch is
rejected with an error that shows both sizes.

### Remote control

A phone, tablet or another computer on the same network can control the app
while it runs on the computer connected to the switcher.

1. In **Settings > Remote control**, type a password (at least 8 characters)
   and press **Set**.
2. Turn on **Allow remote control**. Settings shows the address to open on
   the other device, for example `http://192.168.1.50:8080`. Change the port
   there if 8080 is taken.
3. Open that address on the other device and log in with the password.

A remote device gets the whole UI. A few things work differently there:

- **Add files** and **Add folder** take graphics from the remote device and
  copy them to the app's computer.
- The folder and file buttons in Settings (PNG folder, library, font,
  template) browse the app's computer, not the remote device.
- Exported PNGs, downloaded stills and diagnostics reports download to the
  remote device as soon as they are ready; several exported PNGs come as one
  zip. Each graphic in the list also gets a download button, and the activity
  log keeps a link, for 12 hours or until the app restarts. If **Save PNGs
  to** is set, the files are also saved in that folder on the app's computer;
  otherwise the app's computer keeps only a temporary copy.
- Turning remote control on or off, its password and its port can only be
  changed on the app's computer. **Log out all remote devices** signs every
  device out; setting a new password or restarting the app does too.

Without the window (for example on a computer that only runs the app), set
the password from a terminal and start with `--remote`:

```bash
.venv/bin/python src/ui.py --set-remote-password
.venv/bin/python src/ui.py --no-browser --remote --remote-port 8080
```

The packaged Linux app takes the same options (`atem-graphics --web
--remote`); on Windows use the Settings switch. `--remote` turns remote
control on for that run only; the Settings switch turns it on every time the
app starts.

On Windows, the firewall asks whether to allow ATEM Graphics on the network
the first time remote control starts. Allow it on private networks only.

### Security

The app's own window and browser tab use a server that listens on
`127.0.0.1` only. It rejects any request that did not come from its own page
(checked with a custom header and the `Host` and `Origin` headers), so a
website open in the same browser cannot send commands to your switcher
through it.

Remote control adds a second listener on every network interface, and only
while it is turned on. Every request to it needs a login: the password is
stored as a salted PBKDF2 hash in `remote-password.json` next to
`config.json`, readable only by your user account, and a login gives the
device a session cookie (`HttpOnly`, `SameSite=Strict`) that lasts 14 days or
until the app restarts. Five wrong passwords from one address within five
minutes lock that address out for the rest of those five minutes. Requests
still need the custom header and an `Origin` matching the address, so other
websites cannot use a logged-in device either.

The connection is plain HTTP, so someone who can watch the network traffic
could read the password. Use remote control on a network you trust, not on
public Wi-Fi. A logged-in device can do everything the app can, including
browsing folders on the app's computer.

## Command line

```bash
.venv/bin/python src/main.py --ip 192.168.1.240 [options]
```

| Option | Meaning |
| --- | --- |
| `--ip` | Switcher IP address (required) |
| `--psd` | PSD file to flatten |
| `--out` | Output PNG path (defaults to the PSD name with `.png`) |
| `--no-alpha` | Drop the alpha channel |
| `--upload` | Upload `--psd` to `--still-slot` |
| `--still-slot` | Still slot to upload to or load (1-based) |
| `--media-player` | Media player for `--still-slot` (default 1) |
| `--dsk` | Downstream keyer (default 1) |
| `--off-air` | Take the selected DSK off air |
| `--download-slot` | Download this still slot to `--out` |
| `--timeout` | Connection timeout in seconds (default 10) |
| `--debug` | Verbose logging |

Examples:

```bash
# Convert a PSD only
.venv/bin/python src/main.py --ip 192.168.1.240 --psd lower-third.psd

# Convert and upload into still slot 1
.venv/bin/python src/main.py --ip 192.168.1.240 --psd lower-third.psd --still-slot 1 --upload

# Take still slot 1 to air on media player 1 / DSK 1
.venv/bin/python src/main.py --ip 192.168.1.240 --still-slot 1

# Download still slot 1
.venv/bin/python src/main.py --ip 192.168.1.240 --download-slot 1 --out still-1.png

# Take the DSK off air
.venv/bin/python src/main.py --ip 192.168.1.240 --off-air
```

Batch upload and clearing a slot are available in the UI only.

## Windows app

The standalone build bundles Python, so the target PC does not need it. The
installer from the Releases page is the easiest way to get it; it copies the
app to `%LOCALAPPDATA%\Programs\ATEM Graphics` (or Program Files when
installed for all users) and adds Start-menu and optional desktop shortcuts.
Running a newer installer upgrades in place. The Microsoft WebView2 Runtime must be installed for the window to open. It
ships with current Windows 11 and recent Windows 10 updates, but may be missing
on older or managed machines.

### Building on Windows

Install 64-bit Python 3.12 (with the `py` launcher) and Git, then run:

```bat
build-windows.bat
```

It creates `.venv-windows`, installs `requirements-windows.txt`, builds pyatem
(see below), and packages the app with PyInstaller into `dist\ATEMGraphics`.
Git is needed because the script uses `git apply` for the pyatem patch.

To turn that folder into an installer, install [Inno Setup 6](https://jrsoftware.org/isinfo.php)
and run:

```bat
"%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" /DAppVersion=1.0.0 packaging\windows\atem-graphics.iss
```

The installer is written to `dist\release`.

## Linux app

`scripts/build-linux.sh` freezes the app with PyInstaller, including Qt
WebEngine for the desktop window, and packs it with `packaging/linux/install.sh`
into `dist/release/ATEMGraphics-<version>-linux-x86_64.tar.gz`:

```bash
.venv/bin/pip install -r requirements.txt PyInstaller==6.22.3
scripts/build-linux.sh 1.0.0
```

The packaged app (`atem-graphics`) opens its own window, falling back to the
web browser if no window can be created. `atem-graphics --web` always uses the
browser, and `atem-graphics --cli ...` runs the command-line tool. Build on
the oldest Linux you want to support: the result needs that glibc version or
newer (the release build uses Ubuntu 22.04).

## Releases

The **Build and release** workflow (`.github/workflows/build.yml`) builds the
Windows installer and the Linux package on every push to `main` and `test` and
keeps them as workflow artifacts (Actions tab → the run → Artifacts). A
version tag also publishes a GitHub Release with both files attached. Either
push a tag:

```bash
git tag v1.1.0
git push origin v1.1.0
```

or, on GitHub, open **Releases → Draft a new release**, type a new tag such as
`v1.1.0`, pick the branch to release, and click **Publish release**. The
files appear on the release when the build finishes (about ten minutes). The
release text comes from `packaging/release-notes.md` unless you write your
own. The Windows
executable has to be built on Windows; PyInstaller cannot cross-compile it
from Linux.

### Why pyatem is patched

pyatem 0.10.0 only ships as source and does not compile with the MSVC
toolchain. The build downloads it, applies `patches/pyatem-windows-msvc.patch`,
checks the result with `scripts/verify_pyatem_windows_patch.py`, and installs
the wheel it builds. Keep the patch file's line endings as LF: Windows
checkouts convert text files to CRLF by default, which makes `git apply` fail,
so `.gitattributes` pins `*.patch` to LF.

## How still transfer works

PyATEMMax controls the media player and downstream keyer, but its pinned
release has no media transfer. The app therefore uses OpenSwitcher's `pyatem`
for uploads and downloads. It follows the documented ATEM procedure: lock the
frame store, convert RGBA to ATEM's 10-bit YCbCrA format, send it RLE-compressed
with flow control, and confirm the transfer hash before reporting success. See
the [OpenSwitcher media protocol](https://docs.openswitcher.org/media.html).

## Development

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest tests
```

The tests need no hardware: a fake switcher stands in for the ATEM and a local
test server stands in for the UI.

| Requirements file | Used for |
| --- | --- |
| `requirements.txt` | Running the app on Linux and macOS |
| `requirements-dev.txt` | The above plus `pytest` |
| `requirements-windows.txt` | The Windows build (pyatem is built from the patched source) |

### Project layout

```text
src/main.py              command-line interface
src/ui.py                local web UI server and desktop launcher
src/ui_page.py           the UI page (HTML, CSS and JavaScript, all inline)
src/atem_discovery.py    network scan and switcher probe (UDP 9910)
src/app_config.py        saved switchers and settings (config.json)
src/remote_access.py     remote control: password, logins and the network listener
src/pco.py               Planning Center plans and their leaders
src/l3_library.py        lower-third library index, matching and new graphics
src/lower_third.py       draws a lower third from a template PSD
src/build_info.py        the build date and commit shown next to the app's name
src/still_previews.py    small previews of the stills in the switcher's media pool
src/atem_graphics.py     PSD conversion and switcher control
src/windows_app.py       entry point for the frozen Windows app
src/app_main.py          entry point for the packaged Linux app
packaging/               Windows installer script, Linux install.sh, release notes
tests/                   pytest suite
assets/icon/             app icon: .ico for Windows, PNGs for everything else
patches/, scripts/       pyatem MSVC patch, its verification script, icon generator,
                         and the Linux menu-entry installer
run.sh                   launcher: sets up .venv, then opens the app
build-windows.bat        Windows build script (scripts/build-linux.sh for Linux)
```

### App icon

The icon is a dark video-frame tile with camera safe-area marks, a red "on
air" tally light and a two-tier lower-third banner. It appears on the Windows
`.exe` (Explorer and taskbar), on the desktop window, on the browser tab of
the web UI, and in the Linux application menu.

It is drawn by `scripts/make_icon.py` (Pillow only), which writes
`assets/icon/atem-graphics.ico` (seven sizes from 16 to 256 px) and the 256 and
512 px PNGs. To change the design, edit the script and run:

```bash
.venv/bin/python scripts/make_icon.py
```

Small sizes deliberately drop the fine detail so the banner and tally light
stay readable. The Windows build embeds the `.ico` with PyInstaller's
`--icon` and bundles the `assets/icon` folder so the running app can load it.

To run the app on another Linux or macOS machine, copy the repository folder
and run `./run.sh`; it sets up its own virtualenv on first use.

## Troubleshooting

- **"valid ColorMode" or "Unable to parse PSD"**: the file is not a real
  Photoshop PSD, is damaged, or uses an unsupported colour mode. Re-export it
  from Photoshop.
- **Cannot connect, or only a partial handshake**: check the IP address, that
  the PC and switcher are on the same network, and that UDP 9910 is not
  blocked. A warning about the full handshake usually points to network
  settings or an unsupported firmware version.
- **"Image resolution ... does not match ATEM resolution"**: re-export the
  artwork at the switcher's video resolution.
- **"Path picker unavailable" on Linux**: the app falls back to the
  browser's own file picker; install the Tk runtime or zenity for native
  dialogs. Dragging files onto the window always works.
- **A remote device cannot open the address**: check that both devices are on
  the same network, that remote control shows **On** in Settings, and that
  the computer's firewall allows the remote-control port (8080 by default).
  Some guest Wi-Fi networks keep devices from reaching each other.
- **Scan finds nothing**: the computer and the switcher must be on the same
  subnet, or type the switcher's subnet into the scan box. Firewalls that
  block outgoing or incoming UDP 9910 also hide switchers. You can always add
  a switcher by address.

## Credits

Built on [PyATEMMax](https://github.com/clvLabs/PyATEMMax) and OpenSwitcher's
[pyatem](https://docs.openswitcher.org/).
