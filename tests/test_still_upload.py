"""Still-slot upload and clear behaviour, using a fake switcher (no hardware)."""

from types import SimpleNamespace

import pytest
from PIL import Image

import atem_graphics
from pyatem import media


class FakeVideoMode:
    def __init__(self, resolution):
        self._resolution = resolution

    def get_resolution(self):
        return self._resolution


class FakeAtemProtocol:
    """Stands in for pyatem's AtemProtocol: records uploads and confirms them at once."""

    resolution = (1920, 1080)
    stills = 20
    instances: list["FakeAtemProtocol"] = []

    def __init__(self, ip):
        self.ip = ip
        self.uploads = []
        self.commands = []
        self.callbacks = {}
        self.transfer_requested = False
        self.connected = False
        self.mixerstate = {
            "video-mode": FakeVideoMode(self.resolution),
            "mediaplayer-slots": SimpleNamespace(stills=self.stills),
        }
        self.transport = SimpleNamespace(
            thread=SimpleNamespace(is_alive=lambda: False),
            sock=SimpleNamespace(fileno=lambda: -1),
            state="closed",
        )
        FakeAtemProtocol.instances.append(self)

    def on(self, event, callback):
        self.callbacks.setdefault(event, []).append(callback)
        return callback

    def off(self, event, callback):
        if callback in self.callbacks.get(event, []):
            self.callbacks[event].remove(callback)

    def connect(self):
        # A real switcher raises "connected" after its initial state dump (InCm).
        for callback in list(self.callbacks.get("connected", [])):
            callback()

    def loop(self):
        pass

    def send_commands(self, commands):
        """Record commands; answer CSTL the way a switcher does (slot reported unused)."""
        for command in commands:
            raw = command.get_command()
            self.commands.append(raw)
            if raw[4:8] == b"CSTL":
                index = raw[8]
                info = SimpleNamespace(type=0, index=index, is_used=False)
                for callback in list(self.callbacks.get(f"change:mediaplayer-file-info:{index}", [])):
                    callback(info)

    def upload(self, store, slot, data, name=None, compress=True):
        self.uploads.append({"store": store, "slot": slot, "data": data, "name": name})
        for callback in list(self.callbacks.get("upload-done", [])):
            callback(store, slot)


@pytest.fixture
def fake_atem(monkeypatch):
    import pyatem.protocol

    FakeAtemProtocol.instances = []
    monkeypatch.setattr(pyatem.protocol, "AtemProtocol", FakeAtemProtocol)
    return FakeAtemProtocol


def only_upload():
    assert len(FakeAtemProtocol.instances) == 1
    uploads = FakeAtemProtocol.instances[0].uploads
    assert len(uploads) == 1
    return uploads[0]


def test_clear_still_slot_sends_cstl_for_that_slot_only(fake_atem):
    atem_graphics.clear_still_slot("203.0.113.1", 20, timeout=5)

    switcher = FakeAtemProtocol.instances[0]
    # 8-byte header (length 12, padding, name), then the zero-based index as one byte.
    # A u16 index here cleared slot 1 instead of slot 20 on a real ATEM Mini Pro.
    assert switcher.commands == [bytes([0, 12, 0, 0]) + b"CSTL" + bytes([19, 0, 0, 0])]
    assert switcher.uploads == []


def test_clear_still_slot_beyond_the_switcher_is_reported(fake_atem):
    with pytest.raises(RuntimeError, match="between 1 and 20"):
        atem_graphics.clear_still_slot("203.0.113.1", 21, timeout=5)

    assert FakeAtemProtocol.instances[0].commands == []


def test_blank_still_slot_sends_transparent_frame_at_switcher_resolution(fake_atem):
    atem_graphics.blank_still_slot("203.0.113.1", 3, timeout=5)

    upload = only_upload()
    assert (upload["store"], upload["slot"]) == (0, 2)  # slot 3 is index 2 on the wire
    assert upload["name"] == "blank-slot-3"
    assert upload["data"] == media.rgb_to_atem(bytes(1920 * 1080 * 4), 1920, 1080)


def test_blank_still_slot_follows_a_non_1080p_switcher(fake_atem, monkeypatch):
    monkeypatch.setattr(FakeAtemProtocol, "resolution", (1280, 720))

    atem_graphics.blank_still_slot("203.0.113.1", 1, timeout=5)

    assert only_upload()["data"] == media.rgb_to_atem(bytes(1280 * 720 * 4), 1280, 720)


def test_blank_still_slot_beyond_the_switcher_is_reported(fake_atem):
    with pytest.raises(RuntimeError, match="between 1 and 20"):
        atem_graphics.blank_still_slot("203.0.113.1", 21, timeout=5)

    assert FakeAtemProtocol.instances[0].uploads == []


def test_upload_still_needs_an_image_unless_blank():
    with pytest.raises(ValueError, match="image_path is required"):
        atem_graphics.upload_still("203.0.113.1", None, 1)


def test_wrong_size_artwork_is_still_rejected(fake_atem, tmp_path):
    tiny = tmp_path / "tiny.png"
    Image.new("RGBA", (1, 1), (0, 0, 0, 0)).save(tiny)

    with pytest.raises(ValueError, match="does not match ATEM resolution"):
        atem_graphics.upload_still("203.0.113.1", tiny, 1, timeout=5)

    assert FakeAtemProtocol.instances[0].uploads == []


def test_connect_returns_as_soon_as_the_switcher_sends_incm(monkeypatch):
    """PyATEMMax never sets `connected` on current firmware; InCm must end the wait."""
    import time

    import PyATEMMax

    class FakeSwitcher:
        def __init__(self):
            self.connected = False
            self.switcherAlive = False
            self._cmdHandlers = {"InCm": {"callback": lambda command: None}}

        def setLogLevel(self, level):
            pass

        setSocketLogLevel = setLogLevel

        def connect(self, ip, connTimeout=5):
            self.switcherAlive = True
            self._cmdHandlers["InCm"]["callback"]("InCm")  # state dump finished at once

        def disconnect(self):
            pass

    monkeypatch.setattr(PyATEMMax, "ATEMMax", FakeSwitcher)
    started = time.monotonic()
    switcher = atem_graphics.connect_atem("203.0.113.1", timeout=10)
    assert isinstance(switcher, FakeSwitcher)
    assert time.monotonic() - started < 1


def test_pyatemmax_noise_about_unparsed_records_is_dropped(caplog):
    """Hundreds of these per connection buried the activity log."""
    import logging

    caplog.set_level(logging.DEBUG)
    manager = logging.getLogger("ATEMConnectionManager")
    manager.warning("Received UNKNOWN command: [%s]", "AROP")
    manager.warning("Wrong value for ATEMVideoSources: [9001] (<class 'int'>) - processing [InPr]")
    manager.warning("UNKNOWN ATEMVideoModeFormats 26 - processing [VidM]")
    logging.getLogger("ATEMMax").warning("UNKNOWN lens feature (7)")
    manager.warning("Switcher seems to be fully booked, trying to reconnect")

    messages = [record.getMessage() for record in caplog.records]
    assert messages == ["Switcher seems to be fully booked, trying to reconnect"]
