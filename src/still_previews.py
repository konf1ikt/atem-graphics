"""Small previews of what is in each still slot, for the Still slots panel.

The switcher only hands out whole stills, so each one is downloaded once and
kept as a small PNG named after the hash the switcher reports for it. A still
is therefore fetched again only when a slot's contents change.

Downloads run in the background over one connection, which is given up as soon
as the user starts an action: a switcher has few connection places, and only
one program at a time can use its media pool.
"""

from __future__ import annotations

import base64
import io
import logging
import os
import re
import threading
import time
from pathlib import Path
from typing import Any

import app_config
from atem_graphics import download_stills

logger = logging.getLogger(__name__)

PREVIEW_SIZE = (320, 180)
MAX_CACHED = 500
RETRY_SECONDS = 5.0
HASH_PATTERN = re.compile(r'^[0-9a-f]{32}$')

_LOCK = threading.Lock()
_paused = False
_worker: threading.Thread | None = None
_stop = threading.Event()
_failure: dict[str, tuple[float, str]] = {}  # ip -> (when, message)


def cache_dir() -> Path:
    return app_config.config_dir() / 'still-previews'


def _cached(still_hash: str) -> str | None:
    try:
        data = (cache_dir() / f'{still_hash}.png').read_bytes()
    except OSError:
        return None
    return 'data:image/png;base64,' + base64.b64encode(data).decode('ascii')


def _store(still_hash: str, image: Any) -> None:
    image.thumbnail(PREVIEW_SIZE)
    buffer = io.BytesIO()
    image.save(buffer, format='PNG', optimize=True)
    folder = cache_dir()
    folder.mkdir(parents=True, exist_ok=True)
    temp = folder / f'{still_hash}.tmp'
    temp.write_bytes(buffer.getvalue())
    os.replace(temp, folder / f'{still_hash}.png')
    files = sorted(folder.glob('*.png'), key=lambda path: path.stat().st_mtime, reverse=True)
    for old in files[MAX_CACHED:]:
        old.unlink(missing_ok=True)


def _fetch(ip: str, missing: list[tuple[int, str]], stop: threading.Event) -> None:
    def save(_slot: int, still_hash: str, image: Any) -> None:
        if HASH_PATTERN.match(still_hash):
            _store(still_hash, image)

    try:
        download_stills(ip, [slot for slot, _hash in missing], save, stop.is_set)
        if not stop.is_set() and any(not (cache_dir() / f'{still_hash}.png').is_file() for _slot, still_hash in missing):
            # Wait before trying again instead of reconnecting every second.
            raise RuntimeError('The switcher did not send every still')
    except Exception as exc:
        if not stop.is_set():
            logger.info('Still previews from %s: %s', ip, exc)
            with _LOCK:
                _failure[ip] = (time.monotonic(), str(exc))


def previews(ip: str, wanted: list[tuple[int, str]]) -> dict[str, Any]:
    """Previews for (slot, hash) pairs; starts fetching the ones not cached yet.

    Returns {'previews': {hash: data URL}, 'pending': bool, 'error': str | None}.
    While 'pending' is true, asking again returns more of them.
    """

    global _worker, _stop
    found: dict[str, str] = {}
    missing: list[tuple[int, str]] = []
    for slot, still_hash in wanted:
        url = _cached(still_hash)
        if url:
            found[still_hash] = url
        else:
            missing.append((slot, still_hash))

    error = None
    with _LOCK:
        if missing and not _paused and not (_worker and _worker.is_alive()):
            failed_at, message = _failure.get(ip, (0.0, ''))
            if message and time.monotonic() - failed_at < RETRY_SECONDS:
                error = message
            else:
                _failure.pop(ip, None)
                _stop = threading.Event()
                _worker = threading.Thread(target=_fetch, args=(ip, missing, _stop), name='still-previews', daemon=True)
                _worker.start()
    return {'previews': found, 'pending': bool(missing) and error is None, 'error': error}


def pause(wait: float = 0.0) -> None:
    """Stop fetching until resume(); wait up to ``wait`` seconds for the connection to close."""

    global _paused
    with _LOCK:
        _paused = True
        worker = _worker
        _stop.set()
    if wait and worker is not None:
        worker.join(wait)


def resume() -> None:
    global _paused
    with _LOCK:
        _paused = False
