"""The on/off air toggle: the live connection, the switcher's real state, and confirmation."""

import threading
from types import SimpleNamespace

import pytest

import atem_graphics
import atem_monitor
import ui
from test_ui_features import request

PRESS = {"ip": "192.0.2.30", "mode": "toggle", "stillSlot": 9, "mediaPlayer": 1, "dsk": 2}


class LiveSwitcher:
    """A connection whose switcher does what it is told (unless ``deaf``)."""

    def __init__(self, on_air=False, fading=False, deaf=False):
        self.keyers = [SimpleNamespace(onAir=False, inTransition=False), SimpleNamespace(onAir=on_air, inTransition=fading)]
        self.downstreamKeyer = self.keyers
        self.source = SimpleNamespace(stillIndex=0)
        self.mediaPlayer = SimpleNamespace(stillBanks=20, source={"mediaPlayer1": self.source})
        self.deaf = deaf
        self.sent = []
        self.atemcg_jobs = self
        self.atemcg_video_mode = 26
        self._outBuf = SimpleNamespace(setU8=lambda offset, value: None)

    def put(self, job):  # the connection's thread, picking the job up at once
        future, work = job
        future.set_running_or_notify_cancel()
        try:
            future.set_result(work())
        except Exception as exc:
            future.set_exception(exc)

    def setMediaPlayerSourceStillIndex(self, player, index):
        self.sent.append(("still", index))
        if not self.deaf:
            self.source.stillIndex = index

    def setDownstreamKeyerOnAir(self, keyer, on):
        self.sent.append(("on air", keyer, on))
        if not self.deaf:
            self.keyers[keyer].onAir = on

    def _prepareCommandPacket(self, name, size):
        self.sent.append(name)
        self.keyers[1].inTransition = True

    def _finishCommandPacket(self):
        pass

    def __getattr__(self, name):
        if name.startswith("set"):
            return lambda *args: None
        raise AttributeError(name)


@pytest.fixture
def live(monkeypatch):
    def use(switcher):
        monkeypatch.setattr(atem_monitor, "live_switcher", lambda ip: switcher)
        monkeypatch.setattr(ui, "connect_atem", lambda *a, **k: pytest.fail("opened another connection"))
        return switcher

    return use


def test_the_same_press_goes_on_and_then_off(server_port, live):
    switcher = live(LiveSwitcher())
    status, data = request(server_port, "/api/air", PRESS)
    assert status == 200 and data["on"] is True, data
    assert switcher.sent == [("still", 8), ("on air", 1, True)]

    # Off, even though another slot is selected by now.
    status, data = request(server_port, "/api/air", {**PRESS, "stillSlot": 3})
    assert data["on"] is False
    assert switcher.sent[2:] == [("on air", 1, False)]


def test_switch_replaces_the_graphic_and_stays_on(server_port, live):
    switcher = live(LiveSwitcher(on_air=True))
    status, data = request(server_port, "/api/air", {**PRESS, "mode": "switch", "stillSlot": 3})
    assert status == 200 and data["on"] is True
    assert switcher.source.stillIndex == 2 and switcher.keyers[1].onAir


def test_a_press_during_a_fade_is_ignored(server_port, live):
    switcher = live(LiveSwitcher())
    fade = {**PRESS, "transition": "fade", "fadeMs": 1000}
    assert request(server_port, "/api/air", fade)[1]["done"] is True
    assert "DDsA" in switcher.sent
    before = list(switcher.sent)
    status, data = request(server_port, "/api/air", fade)
    assert status == 200 and data["done"] is False
    assert switcher.sent == before


def test_a_switcher_that_does_not_react_is_reported(server_port, live, monkeypatch):
    monkeypatch.setattr(ui, "AIR_CONFIRM_SECONDS", 0.05)
    live(LiveSwitcher(deaf=True))
    status, data = request(server_port, "/api/air", PRESS)
    assert status == 502
    assert "did not confirm" in data["error"]


def test_it_works_while_an_upload_is_running(server_port, live):
    live(LiveSwitcher())
    with ui.RUN_REQUEST_LOCK:
        assert request(server_port, "/api/air", PRESS)[1]["on"] is True


def test_without_a_live_connection_it_opens_one(server_port, monkeypatch):
    switcher, closed = LiveSwitcher(), []
    monkeypatch.setattr(atem_monitor, "live_switcher", lambda ip: None)
    monkeypatch.setattr(ui, "connect_atem", lambda *a, **k: switcher)
    monkeypatch.setattr(ui, "disconnect_atem", closed.append)
    assert request(server_port, "/api/air", PRESS)[1]["on"] is True
    assert closed == [switcher]


@pytest.mark.parametrize("change", [{"ip": ""}, {"mode": "on"}, {"dsk": 5}, {"stillSlot": "x"}, {"mediaPlayer": 0}])
def test_bad_presses_are_refused(server_port, live, change):
    switcher = live(LiveSwitcher())
    assert request(server_port, "/api/air", {**PRESS, **change})[0] == 400
    assert switcher.sent == []


def test_a_command_that_could_not_be_sent_in_time_is_never_sent_late(monkeypatch):
    class FakeATEMMax:
        def __init__(self):
            self._cmdHandlers = {}

        def setLogLevel(self, level):
            pass

        setSocketLogLevel = setLogLevel

        def connect(self, ip, connTimeout=5):
            pass

        def _runLoop(self):
            return True

    monkeypatch.setattr(atem_graphics.PyATEMMax, "ATEMMax", FakeATEMMax)
    switcher = atem_graphics.start_switcher("192.0.2.31")
    ran = []
    with pytest.raises(TimeoutError):  # nobody runs the connection's loop
        atem_graphics.run_on_connection(switcher, lambda: ran.append("late"), timeout=0.05)
    assert switcher._runLoop() is True
    assert ran == []

    # With the loop going, the work runs there and its result comes back.
    stop = threading.Event()

    def loop():
        while not stop.is_set():
            switcher._runLoop()
            stop.wait(0.005)

    thread = threading.Thread(target=loop)
    thread.start()
    try:
        assert atem_graphics.run_on_connection(switcher, threading.current_thread) is thread
        with pytest.raises(ValueError):
            atem_graphics.run_on_connection(switcher, lambda: int("x"))
    finally:
        stop.set()
        thread.join()


def test_the_hotkey_is_saved(server_port):
    request(server_port, "/api/config", {"update": {"settings": {"airHotkey": "Ctrl+KeyG"}}})
    assert request(server_port, "/api/config")[1]["settings"]["airHotkey"] == "Ctrl+KeyG"
