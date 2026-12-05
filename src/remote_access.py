"""Remote control: the password, login sessions and the LAN listener.

The normal UI server only listens on 127.0.0.1. Remote control adds a second
listener on every network interface (a fixed port, 8080 by default) so a
phone, tablet or another computer can open the UI. Every request to that
listener needs a session cookie, which the login page hands out for the right
password. The app's own window and browser tab keep using the loopback server
and never need to log in.

The password is stored as a salted PBKDF2 hash in its own file, readable only
by the user, next to config.json. Sessions live in memory: restarting the app
or changing the password logs every remote device out.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import secrets
import socket
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import app_config

logger = logging.getLogger(__name__)

DEFAULT_PORT = 8080
BIND_ADDRESS = '0.0.0.0'
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 256
PBKDF2_ITERATIONS = 310_000
SESSION_COOKIE = 'atemcg_session'
SESSION_SECONDS = 14 * 24 * 3600
MAX_SESSIONS = 200

# Failed logins: after MAX_FAILURES from one address within FAILURE_WINDOW
# seconds, that address must wait until the oldest failure leaves the window.
MAX_FAILURES = 5
FAILURE_WINDOW = 300


# ------------------------------------------------------------------ password

def password_path() -> Path:
    return app_config.config_dir() / 'remote-password.json'


def _derive(password: str, salt: bytes, iterations: int) -> bytes:
    return hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, iterations)


def has_password() -> bool:
    return _load_password() is not None


def _load_password() -> dict[str, Any] | None:
    try:
        data = json.loads(password_path().read_text(encoding='utf-8'))
        salt = bytes.fromhex(data['salt'])
        digest = bytes.fromhex(data['hash'])
        iterations = int(data['iterations'])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not salt or not digest or iterations < 1:
        return None
    return {'salt': salt, 'hash': digest, 'iterations': iterations}


def set_password(password: str) -> None:
    """Store a new password and log out every remote device."""

    password = str(password or '')
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f'Use at least {MIN_PASSWORD_LENGTH} characters for the remote password')
    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError('That password is too long')
    salt = secrets.token_bytes(16)
    record = {
        'salt': salt.hex(),
        'hash': _derive(password, salt, PBKDF2_ITERATIONS).hex(),
        'iterations': PBKDF2_ITERATIONS,
    }
    path = password_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.json.tmp')
    descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as handle:
        json.dump(record, handle)
    os.replace(temp, path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    end_all_sessions()


def clear_password() -> None:
    try:
        password_path().unlink()
    except FileNotFoundError:
        pass
    end_all_sessions()


def check_password(password: str) -> bool:
    stored = _load_password()
    if stored is None or not isinstance(password, str) or len(password) > MAX_PASSWORD_LENGTH:
        return False
    return hmac.compare_digest(_derive(password, stored['salt'], stored['iterations']), stored['hash'])


# ------------------------------------------------------------------ sessions

_SESSIONS: dict[str, dict[str, Any]] = {}
_SESSION_LOCK = threading.Lock()


def start_session(client: str) -> str:
    token = secrets.token_urlsafe(32)
    now = time.time()
    with _SESSION_LOCK:
        expired = [key for key, value in _SESSIONS.items() if value['expires'] <= now]
        for key in expired:
            del _SESSIONS[key]
        if len(_SESSIONS) >= MAX_SESSIONS:
            oldest = min(_SESSIONS, key=lambda key: _SESSIONS[key]['expires'])
            del _SESSIONS[oldest]
        _SESSIONS[token] = {'client': client, 'expires': now + SESSION_SECONDS}
    return token


def session_valid(token: str | None) -> bool:
    if not token:
        return False
    with _SESSION_LOCK:
        session = _SESSIONS.get(token)
        if session is None:
            return False
        if session['expires'] <= time.time():
            del _SESSIONS[token]
            return False
        return True


def end_session(token: str | None) -> None:
    if token:
        with _SESSION_LOCK:
            _SESSIONS.pop(token, None)


def end_all_sessions() -> None:
    with _SESSION_LOCK:
        _SESSIONS.clear()


def session_count() -> int:
    now = time.time()
    with _SESSION_LOCK:
        return sum(1 for value in _SESSIONS.values() if value['expires'] > now)


def token_from_cookie(header: str | None) -> str | None:
    """The session token from a Cookie header, if there is one."""

    for part in (header or '').split(';'):
        name, _, value = part.strip().partition('=')
        if name == SESSION_COOKIE and value:
            return value
    return None


def session_cookie(token: str, max_age: int = SESSION_SECONDS) -> str:
    return f'{SESSION_COOKIE}={token}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Strict'


def expired_cookie() -> str:
    return session_cookie('', 0)


# ----------------------------------------------------------- login throttle

_FAILURES: dict[str, list[float]] = {}
_FAILURE_LOCK = threading.Lock()


def _recent_failures(client: str, now: float) -> list[float]:
    failures = [stamp for stamp in _FAILURES.get(client, []) if now - stamp < FAILURE_WINDOW]
    if failures:
        _FAILURES[client] = failures
    else:
        _FAILURES.pop(client, None)
    return failures


def login_wait_seconds(client: str) -> int:
    """How long ``client`` must wait before trying again (0 when it may try now)."""

    now = time.time()
    with _FAILURE_LOCK:
        failures = _recent_failures(client, now)
        if len(failures) < MAX_FAILURES:
            return 0
        return max(1, int(failures[-MAX_FAILURES] + FAILURE_WINDOW - now) + 1)


def record_failure(client: str) -> None:
    now = time.time()
    with _FAILURE_LOCK:
        _recent_failures(client, now)
        _FAILURES.setdefault(client, []).append(now)


def clear_failures(client: str) -> None:
    with _FAILURE_LOCK:
        _FAILURES.pop(client, None)


# ------------------------------------------------------------------ network

def lan_addresses() -> list[str]:
    """This computer's IPv4 addresses that other devices can reach, best guess first."""

    found: list[str] = []
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Connecting a UDP socket sends nothing; it only picks the interface
        # the default route would use.
        probe.connect(('192.0.2.1', 9))
        found.append(probe.getsockname()[0])
    except OSError:
        pass
    finally:
        probe.close()
    try:
        found.extend(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    addresses: list[str] = []
    for address in found:
        if address not in addresses and not address.startswith(('127.', '0.', '169.254.')):
            addresses.append(address)
    return addresses


class RemoteHTTPServer(ThreadingHTTPServer):
    """The LAN listener. Its handler sees ``server.remote`` and requires a login."""

    remote = True
    daemon_threads = True


class RemoteListener:
    """Starts and stops the LAN listener while the app runs."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._server: RemoteHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.error = ''

    @property
    def port(self) -> int | None:
        return self._server.server_address[1] if self._server is not None else None

    @property
    def running(self) -> bool:
        return self._server is not None

    def start(self, handler: type, port: int, bind: str = BIND_ADDRESS) -> None:
        """Listen on ``bind``:``port``, restarting if already listening elsewhere."""

        if not has_password():
            raise ValueError('Set a remote password first')
        with self._lock:
            if self._server is not None and self._server.server_address[1] == port:
                return
            self._stop_locked()
            try:
                server = RemoteHTTPServer((bind, port), handler)
            except OSError as exc:
                self.error = f'Could not listen on port {port}: {exc.strerror or exc}'
                raise RuntimeError(self.error) from exc
            self.error = ''
            self._server = server
            self._thread = threading.Thread(target=server.serve_forever, name='atem-remote-server', daemon=True)
            self._thread.start()
        logger.info('Remote control listening on %s:%d', bind, server.server_address[1])

    def stop(self) -> None:
        with self._lock:
            self._stop_locked()
        end_all_sessions()

    def _stop_locked(self) -> None:
        server, thread = self._server, self._thread
        self._server = self._thread = None
        if server is not None:
            server.shutdown()
            server.server_close()
            logger.info('Remote control stopped')
        if thread is not None:
            thread.join(timeout=2)

    def status(self) -> dict[str, Any]:
        port = self.port
        return {
            'running': port is not None,
            'port': port,
            'urls': [f'http://{address}:{port}' for address in lan_addresses()] if port else [],
            'error': self.error,
            'hasPassword': has_password(),
            'sessions': session_count(),
        }


listener = RemoteListener()
