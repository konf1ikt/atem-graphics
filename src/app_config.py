"""Saved switchers and UI preferences, kept in a small JSON file per user.

The file lives with the app rather than in browser storage because the UI's
origin includes its port, which changes whenever the default port is busy; a
browser would then forget everything.

Location (override with the ATEM_CG_CONFIG_DIR environment variable):
- Windows: %APPDATA%\\ATEM Graphics\\config.json
- macOS:   ~/Library/Application Support/ATEM Graphics/config.json
- Linux:   $XDG_CONFIG_HOME/atem-graphics/config.json (~/.config by default)
"""

from __future__ import annotations

import ipaddress
import json
import logging
import os
import re
import sys
import threading
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

CONFIG_LOCK = threading.Lock()
MAX_SWITCHERS = 64
HOSTNAME_PATTERN = re.compile(r'^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$')

DEFAULT_SETTINGS: dict[str, Any] = {
    'lastIp': '',
    'keepAlpha': True,
    'debug': False,
    'outputDir': '',
    'lastFileDir': '',
    'startSlot': 1,
    'stillSlot': 1,
    'mediaPlayer': 1,
    'dsk': 1,
    'theme': '',
    'transition': 'cut',
    'fadeMs': 1000,
    # Key that takes the graphic on and off air, e.g. 'F9' or 'Ctrl+KeyG' ('': none)
    'airHotkey': '',
    # Lower-third library and Planning Center
    'libraryDir': '',
    'templatePath': '',
    'fontPath': '',
    'pcoServiceType': '',
    'pcoLeaderColumn': 'Leader',
    'groups': 'Choir, Band',
    # Remote control from other devices on the network (see remote_access.py)
    'remoteEnabled': False,
    'remotePort': 8080,
}

# Settings a remote device may not change: they decide whether it can connect.
LOCAL_ONLY_SETTINGS = {'remoteEnabled', 'remotePort'}
REMOTE_PORT_RANGE = (1024, 65535)

MAX_LEADER_CHOICES = 2000

TRANSITIONS = {'cut', 'fade'}
FADE_MS_RANGE = (100, 10000)

THEMES = ('dark', 'light', 'control')


def config_dir() -> Path:
    override = os.environ.get('ATEM_CG_CONFIG_DIR')
    if override:
        return Path(override).expanduser()
    if sys.platform == 'win32':
        base = os.environ.get('APPDATA')
        return (Path(base) if base else Path.home() / 'AppData' / 'Roaming') / 'ATEM Graphics'
    if sys.platform == 'darwin':
        return Path.home() / 'Library' / 'Application Support' / 'ATEM Graphics'
    base = os.environ.get('XDG_CONFIG_HOME')
    return (Path(base) if base else Path.home() / '.config') / 'atem-graphics'


def config_path() -> Path:
    return config_dir() / 'config.json'


def valid_address(value: str) -> bool:
    """An IPv4/IPv6 address or a hostname."""

    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return bool(HOSTNAME_PATTERN.match(value))


def _clean_text(value: Any, limit: int = 64) -> str:
    return str(value or '').strip()[:limit]


def clean_switchers(raw: Any) -> list[dict[str, str]]:
    """Validate a switcher list; drop bad entries and duplicate addresses."""

    if not isinstance(raw, list):
        raise ValueError('switchers must be a list')
    cleaned: list[dict[str, str]] = []
    seen: set[str] = set()
    for entry in raw[:MAX_SWITCHERS]:
        if not isinstance(entry, dict):
            continue
        ip = _clean_text(entry.get('ip'), 253)
        if not ip or not valid_address(ip) or ip in seen:
            continue
        seen.add(ip)
        model = _clean_text(entry.get('model'))
        name = _clean_text(entry.get('name')) or model or ip
        cleaned.append({'name': name, 'ip': ip, 'model': model})
    return cleaned


def clean_settings(raw: Any) -> dict[str, Any]:
    """Keep only known settings, coerced to the right type and range."""

    if not isinstance(raw, dict):
        raise ValueError('settings must be an object')
    cleaned: dict[str, Any] = {}
    for key, value in raw.items():
        if key not in DEFAULT_SETTINGS:
            continue
        default = DEFAULT_SETTINGS[key]
        if key == 'theme':
            if value in THEMES:
                cleaned[key] = value
            continue
        if key == 'transition':
            if value in TRANSITIONS:
                cleaned[key] = value
            continue
        if isinstance(default, bool):
            cleaned[key] = bool(value)
        elif isinstance(default, int):
            try:
                number = int(value)
            except (TypeError, ValueError):
                continue
            if key in ('mediaPlayer', 'dsk'):
                lower, upper = 1, 4
            elif key == 'fadeMs':
                lower, upper = FADE_MS_RANGE
            elif key == 'remotePort':
                lower, upper = REMOTE_PORT_RANGE
            else:
                lower, upper = 1, 9999
            cleaned[key] = min(max(number, lower), upper)
        else:
            cleaned[key] = _clean_text(value, 1024)
    return cleaned


def load_config() -> dict[str, Any]:
    config: dict[str, Any] = {'switchers': [], 'settings': dict(DEFAULT_SETTINGS), 'leaderChoices': {}}
    path = config_path()
    try:
        stored = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return config
    except (OSError, ValueError) as exc:
        logger.warning('Ignoring unreadable config %s: %s', path, exc)
        return config

    if isinstance(stored, dict):
        try:
            config['switchers'] = clean_switchers(stored.get('switchers', []))
        except ValueError:
            pass
        try:
            config['settings'].update(clean_settings(stored.get('settings', {})))
        except ValueError:
            pass
        try:
            config['leaderChoices'] = clean_leader_choices(stored.get('leaderChoices', {}))
        except ValueError:
            pass
    return config


def save_config(config: dict[str, Any]) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.json.tmp')
    temp.write_text(json.dumps(config, indent=2), encoding='utf-8')
    os.replace(temp, path)


def update_config(update: dict[str, Any]) -> dict[str, Any]:
    """Apply a partial update ({'switchers': [...]} replaces the list, 'settings' merges)."""

    with CONFIG_LOCK:
        config = load_config()
        if 'switchers' in update:
            config['switchers'] = clean_switchers(update['switchers'])
        if 'settings' in update:
            config['settings'].update(clean_settings(update['settings']))
        if 'leaderChoices' in update:
            # Merge: a key mapped to None forgets that choice.
            changes = update['leaderChoices']
            if not isinstance(changes, dict):
                raise ValueError('leaderChoices must be an object')
            merged = dict(config['leaderChoices'])
            for key, value in changes.items():
                if value is None:
                    merged.pop(str(key), None)
                else:
                    merged[str(key)] = value
            config['leaderChoices'] = clean_leader_choices(merged)
        save_config(config)
        return config


def clean_leader_choices(raw: Any) -> dict[str, dict[str, Any]]:
    """Remembered Planning Center leader -> library graphic choices.

    Keys are normalised leader texts; values are {'file': path relative to
    the library} or {'skip': True}.
    """

    if not isinstance(raw, dict):
        raise ValueError('leaderChoices must be an object')
    cleaned: dict[str, dict[str, Any]] = {}
    for key, value in list(raw.items())[:MAX_LEADER_CHOICES]:
        key = _clean_text(key, 200)
        if not key or not isinstance(value, dict):
            continue
        if value.get('skip') is True:
            cleaned[key] = {'skip': True}
        elif isinstance(value.get('file'), str) and value['file'].strip():
            cleaned[key] = {'file': _clean_text(value['file'], 1024)}
    return cleaned


# ------------------------------------------------------------ Planning Center
# The app ID and secret live in their own file, readable only by the user,
# and are never sent back to the page or written to the main config.

def credentials_path() -> Path:
    return config_dir() / 'pco-credentials.json'


def save_pco_credentials(app_id: str, secret: str) -> None:
    app_id, secret = str(app_id).strip(), str(secret).strip()
    if not app_id or not secret:
        raise ValueError('Enter both the application ID and the secret')
    if len(app_id) > 200 or len(secret) > 200 or any(ch.isspace() for ch in app_id + secret):
        raise ValueError('The application ID and secret must not contain spaces')
    path = credentials_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.json.tmp')
    # Create the file with owner-only permissions before writing the secret.
    descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as handle:
        json.dump({'appId': app_id, 'secret': secret}, handle)
    os.replace(temp, path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def load_pco_credentials() -> tuple[str, str] | None:
    try:
        data = json.loads(credentials_path().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    app_id, secret = str(data.get('appId') or ''), str(data.get('secret') or '')
    return (app_id, secret) if app_id and secret else None


def clear_pco_credentials() -> None:
    try:
        credentials_path().unlink()
    except FileNotFoundError:
        pass
