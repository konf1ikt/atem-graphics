"""Saved switchers, dropped-file staging, previews and batch convert/upload through the UI server."""

import http.client
import json
from urllib.parse import quote

import pytest
from PIL import Image

import ui


def request(port, path, body=None, headers=None, raw=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    payload = raw if raw is not None else json.dumps(body or {}).encode()
    all_headers = {ui.API_HEADER_NAME: ui.API_HEADER_VALUE, "Content-Type": "application/json", **(headers or {})}
    connection.request("POST", path, body=payload, headers=all_headers)
    response = connection.getresponse()
    data = json.loads(response.read())
    connection.close()
    return response.status, data


@pytest.fixture(autouse=True)
def no_cooldown(monkeypatch):
    monkeypatch.setattr(ui, "RUN_REQUEST_COOLDOWN_SECONDS", 0)
    monkeypatch.setattr(ui, "BATCH_UPLOAD_PAUSE_SECONDS", 0)


def png_bytes(color=(255, 0, 0, 128), size=(32, 18)):
    import io

    buffer = io.BytesIO()
    Image.new("RGBA", size, color).save(buffer, format="PNG")
    return buffer.getvalue()


def test_switchers_are_saved_and_cleaned(server_port, isolated_config):
    status, data = request(server_port, "/api/config")
    assert status == 200
    assert data["switchers"] == []
    assert data["settings"]["keepAlpha"] is True

    update = {
        "switchers": [
            {"name": "Studio A", "ip": "192.168.1.240", "model": "ATEM Mini Pro"},
            {"name": "Duplicate", "ip": "192.168.1.240"},
            {"name": "Bad", "ip": "not an address!"},
            {"ip": "atem-control.local"},
        ],
        "settings": {"lastIp": "192.168.1.240", "dsk": 9, "unknownKey": 1},
    }
    status, data = request(server_port, "/api/config", {"update": update})
    assert status == 200
    assert data["switchers"] == [
        {"name": "Studio A", "ip": "192.168.1.240", "model": "ATEM Mini Pro"},
        {"name": "atem-control.local", "ip": "atem-control.local", "model": ""},
    ]
    assert data["settings"]["dsk"] == 4  # clamped to the 1-4 range
    assert "unknownKey" not in data["settings"]

    stored = json.loads((isolated_config / "config.json").read_text())
    assert stored["switchers"][0]["name"] == "Studio A"
    assert stored["settings"]["lastIp"] == "192.168.1.240"


def test_dropped_file_is_staged_previewed_and_exported(server_port, tmp_path):
    status, staged = request(
        server_port, "/api/stage", raw=png_bytes(),
        headers={"Content-Type": "application/octet-stream", "X-Filename": quote("../../Lower Third.png")},
    )
    assert status == 200
    assert staged["name"] == "Lower Third.png"  # directory parts are stripped
    assert ui.is_staged(ui.Path(staged["path"]))

    status, thumb = request(server_port, "/api/thumbnail", {"path": staged["path"]})
    assert status == 200
    assert thumb["dataUrl"].startswith("data:image/png;base64,")
    assert (thumb["width"], thumb["height"]) == (32, 18)

    out = tmp_path / "exports"
    status, data = request(server_port, "/api/run", {
        "action": "convert", "outputDir": str(out), "items": [{"path": staged["path"], "slot": 1}],
    })
    assert status == 200, data
    item = data["result"]["items"][0]
    assert item["status"] == "done"
    assert ui.Path(item["pngPath"]) == out / "Lower Third.png"
    with Image.open(item["pngPath"]) as image:
        assert image.mode == "RGBA"


def test_stage_refuses_unsupported_files(server_port):
    status, data = request(
        server_port, "/api/stage", raw=b"MZ",
        headers={"Content-Type": "application/octet-stream", "X-Filename": "setup.exe"},
    )
    assert status == 400
    assert "Unsupported" in data["error"]


def test_list_folder_returns_supported_images_in_name_order(server_port, tmp_path):
    for name in ("b.png", "A.psd", "notes.txt", "c.JPG"):
        (tmp_path / name).write_bytes(b"x")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "nested.png").write_bytes(b"x")

    status, data = request(server_port, "/api/list-folder", {"path": str(tmp_path)})
    assert status == 200
    assert [entry["name"] for entry in data["files"]] == ["A.psd", "b.png", "c.JPG"]


def test_batch_upload_uses_consecutive_slots_and_one_connection(server_port, tmp_path, monkeypatch):
    sources = []
    for name in ("one.png", "two.png", "three.png"):
        path = tmp_path / name
        path.write_bytes(png_bytes())
        sources.append(path)

    connections = []
    uploads = []

    class FakeProtocol:
        def __init__(self, ip):
            self.ip = ip
            connections.append(self)

        def connect(self):
            pass

    def fake_upload(ip, png_path, slot, connection=None, **_):
        if png_path.stem == "two":
            raise RuntimeError("switcher said no")
        uploads.append((ip, png_path.name, slot, connection))

    monkeypatch.setattr(ui, "AtemProtocol", FakeProtocol)
    monkeypatch.setattr(ui, "upload_still", fake_upload)
    monkeypatch.setattr(ui, "_close_pyatem_connection", lambda connection: None)

    items = [{"path": str(path), "slot": 5 + index} for index, path in enumerate(sources)]
    status, data = request(server_port, "/api/run", {"action": "upload", "ip": "10.0.0.9", "items": items})

    assert status == 200, data
    assert len(connections) == 1
    assert [(slot, name) for _, name, slot, _ in uploads] == [(5, "one.png"), (7, "three.png")]
    assert all(connection is connections[0] for *_, connection in uploads)
    result = data["result"]
    assert [item["status"] for item in result["items"]] == ["done", "failed", "done"]
    assert result["items"][1]["error"] == "switcher said no"
    assert "2 of 3" in result["message"] and "1 failed" in result["message"]

    status, job = request(server_port, "/api/progress")
    assert job["running"] is False
    assert [item["status"] for item in job["items"]] == ["done", "failed", "done"]


def test_upload_needs_a_switcher_address(server_port, tmp_path):
    path = tmp_path / "x.png"
    path.write_bytes(png_bytes())
    status, data = request(server_port, "/api/run", {"action": "upload", "items": [{"path": str(path), "slot": 1}]})
    assert status == 400
    assert data["error"] == "ATEM IP is required"


@pytest.mark.parametrize("path", ["/api/config", "/api/scan", "/api/probe", "/api/stage", "/api/thumbnail", "/api/list-folder", "/api/progress", "/api/program-state"])
def test_new_endpoints_are_protected(server_port, path):
    connection = http.client.HTTPConnection("127.0.0.1", server_port, timeout=10)
    connection.request("POST", path, body=b"{}", headers={"Content-Type": "text/plain"})
    response = connection.getresponse()
    response.read()
    connection.close()
    assert response.status == 403


def test_add_files_picker_reopens_in_the_last_folder(server_port, tmp_path, monkeypatch):
    first = tmp_path / "shows" / "monday"
    first.mkdir(parents=True)
    calls = []
    picks = iter([{"paths": [str(first / "a.psd"), str(first / "b.psd")]}, {"cancelled": True}])

    def fake_browse(self, kind, suggested_path="", title=""):
        calls.append((kind, suggested_path))
        return next(picks)

    monkeypatch.setattr(ui.UiHTTPRequestHandler, "_browse_path", fake_browse)

    request(server_port, "/api/browse-file", {"kind": "files"})
    request(server_port, "/api/browse-file", {"kind": "files"})
    assert calls == [("files", ""), ("files", str(first))]

    # Saving other settings from the page must not forget the folder.
    request(server_port, "/api/config", {"update": {"settings": {"dsk": 2}}})
    status, data = request(server_port, "/api/config")
    assert data["settings"]["lastFileDir"] == str(first)


def test_add_files_picker_opens_the_library(server_port, tmp_path, monkeypatch):
    library, elsewhere = tmp_path / "library", tmp_path / "elsewhere"
    library.mkdir()
    elsewhere.mkdir()
    calls = []

    def fake_browse(self, kind, suggested_path="", title=""):
        calls.append(suggested_path)
        return {"paths": [str(elsewhere / "a.psd")]}

    monkeypatch.setattr(ui.UiHTTPRequestHandler, "_browse_path", fake_browse)
    request(server_port, "/api/config", {"update": {"settings": {"libraryDir": str(library)}}})

    request(server_port, "/api/browse-file", {"kind": "files"})
    request(server_port, "/api/browse-file", {"kind": "files"})
    assert calls == [str(library), str(library)]

    # A library that is gone (an unplugged drive): the last used folder.
    library.rmdir()
    request(server_port, "/api/browse-file", {"kind": "files"})
    assert calls[-1] == str(elsewhere)


def test_program_state_endpoint_returns_the_monitor_snapshot(server_port, monkeypatch):
    import atem_monitor

    monkeypatch.setattr(atem_monitor, "program_state", lambda ip: {"ip": ip, "live": True, "dsks": []})
    status, data = request(server_port, "/api/program-state", {"ip": "127.0.0.1"})
    assert status == 200
    assert data == {"ip": "127.0.0.1", "live": True, "dsks": []}

    status, data = request(server_port, "/api/program-state", {"ip": "not an address!"})
    assert status == 400


def test_diagnose_action_saves_the_report(server_port, tmp_path, monkeypatch):
    monkeypatch.setattr(ui, "run_diagnostics", lambda ip, build: ("REPORT\n== Findings ==\n- Nothing unusual.\n", {"model": "ATEM Mini Pro"}))
    status, data = request(server_port, "/api/run", {"action": "diagnose", "ip": "10.0.0.9", "outputDir": str(tmp_path)})
    assert status == 200, data
    path = ui.Path(data["result"]["reportPath"])
    assert path.parent == tmp_path and path.name.startswith("atem-diagnostics-atem-mini-pro-")
    assert path.read_text() == "REPORT\n== Findings ==\n- Nothing unusual.\n"
    assert data["logs"][0] == "REPORT"


def test_theme_choice_is_saved_and_unknown_themes_are_ignored(server_port):
    request(server_port, "/api/config", {"update": {"settings": {"theme": "control"}}})
    _, data = request(server_port, "/api/config")
    assert data["settings"]["theme"] == "control"

    # A bad value must not overwrite the saved theme.
    request(server_port, "/api/config", {"update": {"settings": {"theme": "<script>"}}})
    _, data = request(server_port, "/api/config")
    assert data["settings"]["theme"] == "control"
