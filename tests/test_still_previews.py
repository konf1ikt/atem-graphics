"""Previews of the still slots, and closing transfer connections, without hardware."""

import socket
import struct
import threading
import time
from types import SimpleNamespace

import pytest
from PIL import Image

import atem_graphics
import still_previews
from test_ui_features import request

HASH_A, HASH_B = "a" * 32, "b" * 32


@pytest.fixture(autouse=True)
def fresh_fetcher():
    still_previews._failure.clear()
    still_previews.resume()
    yield
    still_previews.pause(wait=5)
    still_previews.resume()


def wait_for_worker():
    still_previews._worker.join(5)


class FakeAtem:
    """Accepts (or refuses) one UDP session and records what the client sends."""

    def __init__(self, accept=True):
        self.accept = accept
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(0.05)
        self.port = self.sock.getsockname()[1]
        self.received = []
        self.running = True
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        peer, sequence, established, last = None, 0, False, 0
        while self.running:
            try:
                data, peer = self.sock.recvfrom(4096)
                self.received.append((time.monotonic(), data))
                if (data[0] >> 3) & 2 and data[12] == 1:
                    code = 2 if self.accept else 3
                    self.sock.sendto(struct.pack(">HHH2xHH", (2 << 11) | 20, 0x1337, 0, 0, 0) + bytes([code, 0, 0, 1, 0, 0, 0, 0]), peer)
                elif self.accept:
                    established = True
            except socket.timeout:
                pass
            if established and time.monotonic() - last > 0.05:
                last = time.monotonic()
                sequence += 1
                body = struct.pack(">H2x4s4x", 12, b"InCm") if sequence == 2 else b""
                self.sock.sendto(struct.pack(">HHH2xHH", (1 << 11) | (12 + len(body)), 0x8001, 0, 0, sequence) + body, peer)

    def close(self):
        self.running = False


def connect(port):
    from pyatem.protocol import AtemProtocol

    connection = AtemProtocol("127.0.0.1")
    connection.transport.port = port
    ready = []
    connection.on("connected", lambda *_: ready.append(True))
    connection.connect()
    deadline = time.monotonic() + 3
    while not ready and time.monotonic() < deadline:
        atem_graphics._pump(connection, wait=0.1)
    return connection, bool(ready)


def test_closing_a_transfer_connection_frees_the_place_on_the_switcher():
    pytest.importorskip("pyatem")
    fake = FakeAtem()
    connection, ready = connect(fake.port)
    assert ready

    atem_graphics._close_pyatem_connection(connection)
    closed = time.monotonic()
    time.sleep(0.5)
    fake.close()

    assert not connection.transport.thread.is_alive()
    last = fake.received[-1][1]
    assert (last[0] >> 3) & 2 and last[12] == 4  # "disconnect" is the last word
    assert last[2:4] == b"\x80\x01"
    assert not [when for when, _ in fake.received if when > closed + 0.1]


def test_a_switcher_that_refuses_does_not_block_forever():
    pytest.importorskip("pyatem")
    fake = FakeAtem(accept=False)
    started = time.monotonic()
    connection, ready = connect(fake.port)
    assert not ready
    assert time.monotonic() - started < 5
    atem_graphics._close_pyatem_connection(connection)
    fake.close()


def test_a_full_switcher_is_asked_again_until_a_place_is_free(monkeypatch):
    protocol = pytest.importorskip("pyatem.protocol")
    fake = FakeAtem(accept=False)
    opened = []

    class LocalProtocol(protocol.AtemProtocol):
        def __init__(self, ip):
            super().__init__(ip)
            self.transport.port = fake.port
            self.mixerstate["video-mode"] = SimpleNamespace(get_resolution=lambda: (2, 1))
            opened.append(self)
            if len(opened) == 3:
                fake.accept = True

    monkeypatch.setattr(protocol, "AtemProtocol", LocalProtocol)
    atem_graphics.download_stills("127.0.0.1", [1], lambda *_: None, connect_timeout=6, attempt_timeout=0.3)
    fake.close()
    assert len(opened) >= 3
    assert not any(connection.transport.thread.is_alive() for connection in opened)


def test_previews_are_fetched_once_and_then_come_from_the_cache(server_port, monkeypatch):
    fetched = []

    def download(ip, slots, on_still, should_stop):
        fetched.append(slots)
        for slot, still_hash in ((1, HASH_A), (4, HASH_B)):
            on_still(slot, still_hash, Image.new("RGBA", (1920, 1080), (255, 0, 0, 128)))

    monkeypatch.setattr(still_previews, "download_stills", download)
    body = {"ip": "192.0.2.20", "slots": [{"slot": 1, "hash": HASH_A}, {"slot": 4, "hash": HASH_B}]}

    status, data = request(server_port, "/api/still-previews", body)
    assert status == 200 and data["pending"] is True
    wait_for_worker()
    status, data = request(server_port, "/api/still-previews", body)

    assert data["pending"] is False and data["error"] is None
    assert set(data["previews"]) == {HASH_A, HASH_B}
    assert data["previews"][HASH_A].startswith("data:image/png;base64,")
    assert fetched == [[1, 4]]
    with Image.open(still_previews.cache_dir() / f"{HASH_A}.png") as image:
        assert image.size == (320, 180)


def test_a_failed_fetch_is_reported_and_not_retried_at_once(monkeypatch):
    calls = []

    def refuse(*args):
        calls.append(args)
        raise TimeoutError("no free connection places")

    monkeypatch.setattr(still_previews, "download_stills", refuse)
    still_previews.previews("192.0.2.21", [(1, HASH_A)])
    wait_for_worker()
    again = still_previews.previews("192.0.2.21", [(1, HASH_A)])
    assert again == {"previews": {}, "pending": False, "error": "no free connection places"}
    assert len(calls) == 1


def test_an_action_stops_the_fetch_first(monkeypatch):
    def slow(ip, slots, on_still, should_stop):
        while not should_stop():
            time.sleep(0.01)

    monkeypatch.setattr(still_previews, "download_stills", slow)
    still_previews.previews("192.0.2.22", [(1, HASH_A)])
    worker = still_previews._worker
    assert worker.is_alive()

    still_previews.pause(wait=5)
    assert not worker.is_alive()
    # Nothing starts while the action runs.
    assert still_previews.previews("192.0.2.22", [(1, HASH_A)])["pending"] is True
    assert still_previews._worker is worker


@pytest.mark.parametrize("slots", [[{"slot": 1, "hash": "../../etc/passwd"}], [{"slot": 0, "hash": HASH_A}], [{"hash": HASH_A}], ["x"]])
def test_bad_preview_requests_are_refused(server_port, slots):
    status, _ = request(server_port, "/api/still-previews", {"ip": "192.0.2.23", "slots": slots})
    assert status == 400


def test_download_stills_skips_empty_slots(monkeypatch):
    protocol = pytest.importorskip("pyatem.protocol")
    media = pytest.importorskip("pyatem.media")
    closed = []

    class FakeProtocol:
        def __init__(self, ip):
            self.callbacks = {}
            info = lambda used, digest: SimpleNamespace(is_used=used, hash=bytes.fromhex(digest))
            self.mixerstate = {
                "video-mode": SimpleNamespace(get_resolution=lambda: (2, 1)),
                "mediaplayer-file-info": {0: info(True, HASH_A), 1: info(False, HASH_B), 2: info(True, HASH_B)},
            }

        def on(self, event, callback):
            self.callbacks[event] = callback

        def connect(self):
            pass

        def loop(self):
            self.callbacks["connected"]()

        def download(self, store, index):
            self.callbacks["download-done"](store, index, b"\0" * 8)

    monkeypatch.setattr(protocol, "AtemProtocol", FakeProtocol)
    monkeypatch.setattr(media, "atem_to_rgb", lambda data, width, height: data)
    monkeypatch.setattr(atem_graphics, "_close_pyatem_connection", closed.append)
    stills = []
    atem_graphics.download_stills("192.0.2.24", [1, 2, 3], lambda slot, digest, image: stills.append((slot, digest, image.size)))
    assert stills == [(1, HASH_A, (2, 1)), (3, HASH_B, (2, 1))]
    assert len(closed) == 1


def test_start_switcher_records_still_hashes(monkeypatch):
    monkeypatch.setattr(atem_graphics.PyATEMMax.ATEMMax, "connect", lambda *a, **k: None)
    switcher = atem_graphics.start_switcher("192.0.2.25")
    record = bytes([0, 0, 0, 6, 1]) + bytes.fromhex(HASH_A) + bytes([0, 0, 0])
    monkeypatch.setattr(switcher._inBuf, "getU8", lambda offset: record[offset])
    try:
        switcher._cmdHandlers["MPfe"]["callback"]("MPfe")
    except Exception:
        pass  # no real packet behind it
    assert switcher.atemcg_still_hashes == {6: HASH_A}


def test_the_page_script_declares_each_name_once():
    # A second top-level declaration is a syntax error that stops the whole page.
    import collections
    import re

    import ui_page

    names = re.findall(r"^    (?:const|let|var|(?:async )?function) (\w+)", ui_page.HTML_PAGE, re.M)
    assert [name for name, count in collections.Counter(names).items() if count > 1] == []
