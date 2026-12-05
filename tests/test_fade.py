"""Cut vs fade for Take to air / Off air, with a fake PyATEMMax switcher."""

from types import SimpleNamespace

import pytest

import atem_graphics


class FakeOutBuf:
    def __init__(self, switcher):
        self.switcher = switcher

    def setU8(self, offset, value):
        self.switcher.packet_data[offset] = value


class FakeSwitcher:
    """Records PyATEMMax setter calls and raw commands (DDsA)."""

    def __init__(self, on_air=False, video_mode=26):
        self.calls = []
        self.commands = []
        self.downstreamKeyer = [SimpleNamespace(onAir=on_air), SimpleNamespace(onAir=False)]
        self.atemcg_video_mode = video_mode
        self._outBuf = FakeOutBuf(self)
        self.packet_data = {}

    def __getattr__(self, name):
        if name.startswith("set"):
            return lambda *args: self.calls.append((name, *args))
        raise AttributeError(name)

    def _prepareCommandPacket(self, command, length):
        self.packet = command
        self.packet_data = {}

    def _finishCommandPacket(self):
        self.commands.append((self.packet, dict(self.packet_data)))


@pytest.mark.parametrize("mode, fps", [(26, 30.0), (10, 25.0), (13, 59.94), (6, 25.0), (None, 30.0), (99, 30.0)])
def test_frame_rate_comes_from_the_video_mode(mode, fps):
    assert atem_graphics.switcher_fps(SimpleNamespace(atemcg_video_mode=mode)) == fps


def test_fade_length_is_clamped_to_what_the_switcher_takes():
    assert atem_graphics.fade_frames(1.0, 30) == 30
    assert atem_graphics.fade_frames(0.5, 25) == 12  # round half to even
    assert atem_graphics.fade_frames(0.01, 25) == 1
    assert atem_graphics.fade_frames(10, 59.94) == 250


def test_cut_on_air_sets_the_keyer_directly():
    switcher = FakeSwitcher()
    atem_graphics.put_media_player_on_dsk(switcher, 1, 1, on_air=True)
    assert ("setDownstreamKeyerOnAir", 0, True) in switcher.calls
    assert switcher.commands == []


def test_fade_on_air_sets_the_rate_and_runs_the_auto_transition():
    switcher = FakeSwitcher(on_air=False)
    atem_graphics.put_media_player_on_dsk(switcher, 2, 2, on_air=True, fade=30)
    assert ("setDownstreamKeyerFillSource", 1, "mediaPlayer2") in switcher.calls
    assert ("setDownstreamKeyerRate", 1, 30) in switcher.calls
    assert not any(call[0] == "setDownstreamKeyerOnAir" for call in switcher.calls)
    assert switcher.commands == [("DDsA", {0: 1})]  # DSK 2 is index 1


def test_fade_does_not_toggle_a_keyer_already_in_place():
    # The auto transition toggles; running it on an on-air keyer would take it off.
    on = FakeSwitcher(on_air=True)
    atem_graphics.put_media_player_on_dsk(on, 1, 1, on_air=True, fade=30)
    assert on.commands == []

    off = FakeSwitcher(on_air=False)
    atem_graphics.take_dsk_off_air(off, 1, fade=15)
    assert off.commands == []


def test_fade_off_air():
    switcher = FakeSwitcher(on_air=True)
    atem_graphics.take_dsk_off_air(switcher, 1, fade=15)
    assert ("setDownstreamKeyerRate", 0, 15) in switcher.calls
    assert switcher.commands == [("DDsA", {0: 0})]


def test_server_turns_seconds_into_frames(server_port, monkeypatch):
    import ui
    from test_ui_features import request

    monkeypatch.setattr(ui, "RUN_REQUEST_COOLDOWN_SECONDS", 0)
    switcher = FakeSwitcher(on_air=True, video_mode=10)  # 1080p25
    switcher.mediaPlayer = SimpleNamespace(stillBanks=20, source={}, stillFile=[])
    monkeypatch.setattr(ui, "connect_atem", lambda *a, **k: switcher)
    monkeypatch.setattr(ui, "describe_switcher", lambda s: {})
    monkeypatch.setattr(ui, "disconnect_atem", lambda s: None)

    status, data = request(server_port, "/api/run", {
        "action": "unload", "ip": "10.0.0.9", "dsk": 1, "transition": "fade", "fadeMs": 1500,
    })
    assert status == 200, data
    assert ("setDownstreamKeyerRate", 0, 38) in switcher.calls  # 1.5 s × 25 fps = 37.5 → 38
    assert switcher.commands == [("DDsA", {0: 0})]
    assert data["result"]["message"] == "DSK 1 is off air (fade, 1.5 s = 38 frames at 25 fps)."

    # Unknown transition names fall back to a cut.
    switcher.downstreamKeyer[0].onAir = True
    status, data = request(server_port, "/api/run", {"action": "unload", "ip": "10.0.0.9", "transition": "wipe"})
    assert ("setDownstreamKeyerOnAir", 0, False) in switcher.calls
    assert data["result"]["message"] == "DSK 1 is off air."


def test_transition_settings_are_validated(server_port):
    from test_ui_features import request

    request(server_port, "/api/config", {"update": {"settings": {"transition": "fade", "fadeMs": 50}}})
    _, data = request(server_port, "/api/config")
    assert (data["settings"]["transition"], data["settings"]["fadeMs"]) == ("fade", 100)
    request(server_port, "/api/config", {"update": {"settings": {"transition": "wipe", "fadeMs": 99999}}})
    _, data = request(server_port, "/api/config")
    assert (data["settings"]["transition"], data["settings"]["fadeMs"]) == ("fade", 10000)


def test_video_mode_is_read_after_pyatemmax_loads_it(monkeypatch):
    """PyATEMMax fills its input buffer inside the handler, then rejects code 26."""
    import PyATEMMax

    class Buffer:
        value = 0  # stale content from the previous record

        def getU8(self, offset):
            return self.value

    class FakeATEMMax:
        def __init__(self):
            self._inBuf = Buffer()
            self._cmdHandlers = {
                "InCm": {"callback": lambda command: None},
                "VidM": {"callback": self._handle_vidm},
            }

        def _handle_vidm(self, command):
            self._inBuf.value = 26  # _read2InBuf()
            raise ValueError("UNKNOWN ATEMVideoModeFormats 26")

        def setLogLevel(self, level):
            pass

        setSocketLogLevel = setLogLevel

        def connect(self, ip, connTimeout=5):
            try:  # PyATEMMax logs a warning for rejected records and carries on
                self._cmdHandlers["VidM"]["callback"]("VidM")
            except ValueError:
                pass

    monkeypatch.setattr(PyATEMMax, "ATEMMax", FakeATEMMax)
    switcher = atem_graphics.start_switcher("203.0.113.1")
    assert switcher.atemcg_video_mode == 26
    assert atem_graphics.switcher_fps(switcher) == 30.0
