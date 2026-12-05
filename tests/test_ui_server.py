"""Local UI server: request origin checks and port fallback."""

import http.client
import json
import socket
from types import SimpleNamespace

import ui


def post(port, path="/api/run", headers=None, host=None):
    """POST a request that is harmless if accepted: it names a PSD that does not exist."""
    body = json.dumps({"action": "prepare", "psd": "/nonexistent/x.psd"}).encode()
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    connection.putrequest("POST", path, skip_host=host is not None)
    if host is not None:
        connection.putheader("Host", host)
    for key, value in {"Content-Type": "application/json", **(headers or {})}.items():
        connection.putheader(key, value)
    connection.putheader("Content-Length", str(len(body)))
    connection.endheaders(body)
    response = connection.getresponse()
    payload = json.loads(response.read())
    connection.close()
    return response.status, payload


GOOD = {ui.API_HEADER_NAME: ui.API_HEADER_VALUE}


def test_post_without_the_app_header_is_refused(server_port):
    # What a web page on another site can send without a CORS preflight.
    status, payload = post(server_port, headers={"Content-Type": "text/plain", "Origin": "http://evil.example"})
    assert status == 403
    assert "Forbidden" in payload["error"]


def test_post_with_a_foreign_origin_is_refused(server_port):
    status, _ = post(server_port, headers={**GOOD, "Origin": "http://evil.example"})
    assert status == 403


def test_post_with_a_null_origin_is_refused(server_port):
    status, _ = post(server_port, headers={**GOOD, "Origin": "null"})
    assert status == 403


def test_post_with_a_foreign_host_is_refused(server_port):
    # DNS rebinding: the browser thinks it is talking to evil.example, which resolves to 127.0.0.1.
    status, _ = post(server_port, headers=GOOD, host=f"evil.example:{server_port}")
    assert status == 403


def test_wrong_header_value_is_refused(server_port):
    status, _ = post(server_port, headers={ui.API_HEADER_NAME: "0"})
    assert status == 403


def test_file_picker_endpoint_is_protected_too(server_port):
    status, _ = post(server_port, path="/api/browse-file")
    assert status == 403


def test_request_from_the_apps_own_page_is_processed(server_port):
    status, payload = post(
        server_port,
        headers={**GOOD, "Origin": f"http://127.0.0.1:{server_port}"},
        host=f"127.0.0.1:{server_port}",
    )
    # 400 with this message means it reached the handler and failed on the fake PSD path.
    assert status == 400
    assert payload["error"] == "File not found: /nonexistent/x.psd"


def test_localhost_name_is_accepted_as_well(server_port):
    status, payload = post(
        server_port,
        headers={**GOOD, "Origin": f"http://localhost:{server_port}"},
        host=f"localhost:{server_port}",
    )
    assert status == 400
    assert "File not found" in payload["error"]


def test_page_sends_the_header_on_every_request(server_port):
    connection = http.client.HTTPConnection("127.0.0.1", server_port, timeout=10)
    connection.request("GET", "/")
    response = connection.getresponse()
    html = response.read().decode()
    connection.close()

    assert response.status == 200
    assert "__API_HEADER" not in html  # placeholders were filled in
    assert f"'{ui.API_HEADER_NAME}': '{ui.API_HEADER_VALUE}'" in html
    # All requests go through one helper that always sends the shared header set,
    # so no request can be added without it.
    assert html.count("fetch(") == 1
    assert "headers: { ...API_HEADERS" in html


def test_busy_port_falls_through_to_the_next_one():
    blocker = socket.socket()
    blocker.bind(("127.0.0.1", 0))
    blocker.listen()
    busy_port = blocker.getsockname()[1]
    try:
        server, port = ui._create_ui_server(busy_port)
        try:
            assert port != busy_port
            assert server.server_address[1] == port
        finally:
            server.server_close()
    finally:
        blocker.close()


def test_port_fallback_uses_the_platform_errno(monkeypatch):
    # Windows reports "address already in use" as 10048, not Linux's 98.
    attempts = []

    class FakeServer:
        def __init__(self, address, handler):
            attempts.append(address[1])
            if len(attempts) == 1:
                raise OSError(10048, "Only one usage of each socket address is normally permitted")
            self.server_address = address

    monkeypatch.setattr(ui, "errno", SimpleNamespace(EADDRINUSE=10048))
    monkeypatch.setattr(ui, "ThreadingHTTPServer", FakeServer)

    _, port = ui._create_ui_server(8000)

    assert attempts == [8000, 8001]
    assert port == 8001
