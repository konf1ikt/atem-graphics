"""Remote control: password, login, sessions and what a remote device may do."""

import http.client
import json
import os
import stat
import sys

import pytest

import app_config
import remote_access
import ui

PASSWORD = "correct horse battery"
HEADER = {ui.API_HEADER_NAME: ui.API_HEADER_VALUE}


def request(port, method="POST", path="/api/run", body=None, headers=None, host=None):
    """Send a request to 127.0.0.1:port; returns (status, headers, payload)."""
    data = b"" if body is None and method == "GET" else json.dumps(body or {}).encode()
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    connection.putrequest(method, path, skip_host=True)
    connection.putheader("Host", host or f"127.0.0.1:{port}")
    for key, value in {"Content-Type": "application/json", **(headers or {})}.items():
        connection.putheader(key, value)
    connection.putheader("Content-Length", str(len(data)))
    connection.endheaders(data)
    response = connection.getresponse()
    raw = response.read()
    connection.close()
    try:
        payload = json.loads(raw)
    except ValueError:
        payload = raw.decode("utf-8", "replace")
    return response.status, response.headers, payload


def harmless_run(port, headers=None, host=None):
    # Names a PSD that does not exist, so reaching the handler is harmless.
    return request(port, body={"action": "prepare", "psd": "/nonexistent/x.psd"}, headers=headers, host=host)


def login(port, password=PASSWORD):
    status, headers, payload = request(port, path="/api/login", body={"password": password}, headers=HEADER)
    cookie = headers.get("Set-Cookie", "")
    token = cookie.split(";", 1)[0] if cookie.startswith(remote_access.SESSION_COOKIE + "=") else None
    return status, payload, token


@pytest.fixture(autouse=True)
def clean_remote_state():
    remote_access.end_all_sessions()
    remote_access._FAILURES.clear()
    yield
    remote_access.listener.stop()
    remote_access._FAILURES.clear()


@pytest.fixture
def remote_port():
    """The remote-control listener on a free loopback port, with a password set."""
    remote_access.set_password(PASSWORD)
    remote_access.listener.start(ui.UiHTTPRequestHandler, 0, bind="127.0.0.1")
    return remote_access.listener.port


# ------------------------------------------------------------------ password

def test_password_is_stored_hashed_and_checked():
    assert not remote_access.has_password()
    remote_access.set_password(PASSWORD)
    assert remote_access.has_password()
    assert remote_access.check_password(PASSWORD)
    assert not remote_access.check_password("wrong password")
    assert PASSWORD not in remote_access.password_path().read_text()


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permissions")
def test_password_file_is_private():
    remote_access.set_password(PASSWORD)
    assert stat.S_IMODE(os.stat(remote_access.password_path()).st_mode) == 0o600


def test_short_password_is_refused():
    with pytest.raises(ValueError, match="at least 8"):
        remote_access.set_password("short")
    assert not remote_access.has_password()


def test_new_password_ends_every_session():
    remote_access.set_password(PASSWORD)
    token = remote_access.start_session("192.168.1.50")
    assert remote_access.session_valid(token)
    remote_access.set_password("another long password")
    assert not remote_access.session_valid(token)


def test_listener_will_not_start_without_a_password():
    with pytest.raises(ValueError, match="password"):
        remote_access.listener.start(ui.UiHTTPRequestHandler, 0, bind="127.0.0.1")
    assert not remote_access.listener.running


def test_cookie_parsing():
    assert remote_access.token_from_cookie("a=1; atemcg_session=abc; b=2") == "abc"
    assert remote_access.token_from_cookie("atemcg_session=") is None
    assert remote_access.token_from_cookie(None) is None


def test_remote_port_setting_is_clamped():
    assert app_config.clean_settings({"remotePort": 80})["remotePort"] == 1024
    assert app_config.clean_settings({"remotePort": 99999})["remotePort"] == 65535
    assert app_config.clean_settings({"remotePort": 8081})["remotePort"] == 8081


# ------------------------------------------------------------ remote listener

def test_remote_page_asks_for_a_login_first(remote_port):
    status, _, html = request(remote_port, method="GET", path="/")
    assert status == 200
    assert 'id="login"' in html
    assert "__API_HEADER" not in html
    assert "REMOTE" not in html  # the app itself is not served before login


def test_remote_api_needs_a_login(remote_port):
    status, _, payload = harmless_run(remote_port, headers=HEADER)
    assert status == 401
    assert payload["login"] is True


def test_wrong_password_is_refused(remote_port):
    status, payload, token = login(remote_port, "not the password")
    assert status == 401
    assert token is None
    assert payload["error"] == "Wrong password"


def test_repeated_wrong_passwords_are_throttled(remote_port):
    for _ in range(remote_access.MAX_FAILURES):
        assert login(remote_port, "not the password")[0] == 401
    status, payload, _ = login(remote_port)  # even the right password must wait
    assert status == 429
    assert "Try again" in payload["error"]


def test_login_gives_a_strict_http_only_cookie(remote_port):
    _, headers, _ = request(remote_port, path="/api/login", body={"password": PASSWORD}, headers=HEADER)
    cookie = headers["Set-Cookie"]
    assert cookie.startswith(remote_access.SESSION_COOKIE + "=")
    assert "HttpOnly" in cookie
    assert "SameSite=Strict" in cookie


def test_logged_in_device_can_use_the_app(remote_port):
    status, _, token = login(remote_port)
    assert status == 200 and token
    host = f"192.168.1.240:{remote_port}"
    headers = {**HEADER, "Cookie": token, "Origin": f"http://{host}"}

    status, _, payload = harmless_run(remote_port, headers=headers, host=host)
    assert status == 400
    assert payload["error"] == "File not found: /nonexistent/x.psd"

    status, _, html = request(remote_port, method="GET", path="/", headers={"Cookie": token})
    assert status == 200
    assert "const REMOTE = true;" in html


def test_remote_login_still_needs_the_app_header(remote_port):
    status, _, _ = request(remote_port, path="/api/login", body={"password": PASSWORD})
    assert status == 403


def test_remote_request_from_another_site_is_refused(remote_port):
    _, _, token = login(remote_port)
    status, _, _ = harmless_run(remote_port, headers={**HEADER, "Cookie": token, "Origin": "http://evil.example"})
    assert status == 403


def test_logout_ends_the_session(remote_port):
    _, _, token = login(remote_port)
    status, headers, _ = request(remote_port, path="/api/logout", headers={**HEADER, "Cookie": token})
    assert status == 200
    assert "Max-Age=0" in headers["Set-Cookie"]
    assert harmless_run(remote_port, headers={**HEADER, "Cookie": token})[0] == 401


@pytest.mark.parametrize("path", ["/api/remote", "/api/browse-file"])
def test_local_only_routes_are_refused_remotely(remote_port, path):
    _, _, token = login(remote_port)
    status, _, payload = request(remote_port, path=path, body={"action": "disable"}, headers={**HEADER, "Cookie": token})
    assert status == 403
    assert "Only available on the computer" in payload["error"]
    assert remote_access.listener.running


def test_remote_device_cannot_change_remote_settings(remote_port):
    _, _, token = login(remote_port)
    body = {"update": {"settings": {"remoteEnabled": False, "remotePort": 9000, "stillSlot": 7}}}
    status, _, payload = request(remote_port, path="/api/config", body=body, headers={**HEADER, "Cookie": token})
    assert status == 200
    assert payload["settings"]["stillSlot"] == 7
    assert payload["settings"]["remotePort"] == 8080


def test_local_window_never_needs_a_login(server_port):
    status, _, html = request(server_port, method="GET", path="/")
    assert status == 200
    assert "const REMOTE = false;" in html


# ------------------------------------------------- managing it from this computer

def test_enabling_needs_a_password(server_port):
    status, _, payload = request(server_port, path="/api/remote", body={"action": "enable", "port": 18080}, headers=HEADER)
    assert status == 400
    assert "password" in payload["error"]
    assert not payload["running"]


def test_turn_remote_control_on_and_off(server_port):
    status, _, payload = request(server_port, path="/api/remote", body={"action": "set-password", "password": PASSWORD}, headers=HEADER)
    assert status == 200 and payload["hasPassword"]

    with socket_port() as free:
        status, _, payload = request(server_port, path="/api/remote", body={"action": "enable", "port": free}, headers=HEADER)
    assert status == 200, payload
    assert payload["running"] and payload["enabled"] and payload["port"] == free
    assert app_config.load_config()["settings"]["remotePort"] == free

    status, _, payload = request(server_port, path="/api/remote", body={"action": "disable"}, headers=HEADER)
    assert status == 200
    assert not payload["running"] and not payload["enabled"]


class socket_port:
    """A free TCP port (released on entry so the listener can take it)."""

    def __enter__(self):
        import socket

        with socket.socket() as probe:
            probe.bind(("0.0.0.0", 0))
            return probe.getsockname()[1]

    def __exit__(self, *exc):
        return False


# --------------------------------------------------------------- file browser

def test_list_dir_shows_folders_and_matching_files(server_port, tmp_path):
    (tmp_path / "Archive").mkdir()
    (tmp_path / ".hidden").mkdir()
    (tmp_path / "Book.otf").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("x")
    (tmp_path / "Name.psd").write_bytes(b"x")

    status, _, payload = request(server_port, path="/api/list-dir", body={"path": str(tmp_path), "kind": "font"}, headers=HEADER)
    assert status == 200
    assert payload["path"] == str(tmp_path.resolve())
    assert [d["name"] for d in payload["dirs"]] == ["Archive"]
    assert [f["name"] for f in payload["files"]] == ["Book.otf"]
    assert payload["parent"] == str(tmp_path.resolve().parent)
    assert payload["roots"][0]["name"] == "Home"

    status, _, payload = request(server_port, path="/api/list-dir", body={"path": str(tmp_path), "kind": "directory"}, headers=HEADER)
    assert payload["files"] == []


def test_list_dir_reports_a_missing_folder(server_port, tmp_path):
    status, _, payload = request(server_port, path="/api/list-dir", body={"path": str(tmp_path / "nope")}, headers=HEADER)
    assert status == 400
    assert "Cannot open" in payload["error"]
    assert payload["roots"]
