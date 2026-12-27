"""Live Program-panel state and the diagnostics report, without hardware."""

import threading
import time
from types import SimpleNamespace

import pytest

import atem_diagnostics
import atem_discovery
import atem_graphics
import atem_monitor
from test_discovery import FakeSwitcher


class Named:
    def __init__(self, name):
        self.name = name


def fake_pyatemmax_switcher(on_air=True, cleared_slot_2=True):
    """Looks like PyATEMMax's state: 2 DSKs, 2 media players, 3 still slots."""
    stills = [
        SimpleNamespace(isUsed=True, fileName="Host"),
        # PyATEMMax keeps the old name of a cleared slot and only drops isUsed.
        SimpleNamespace(isUsed=not cleared_slot_2, fileName="Old guest"),
        SimpleNamespace(isUsed=True, fileName="Sponsor"),
    ]
    sources = {
        "mediaPlayer1": SimpleNamespace(type=Named("still"), stillIndex=2, clipIndex=0),
        "mediaPlayer2": SimpleNamespace(type=Named("still"), stillIndex=1, clipIndex=0),
    }
    keyers = [
        SimpleNamespace(onAir=on_air, fillSource=Named("mediaPlayer1")),
        SimpleNamespace(onAir=False, fillSource=Named("mediaPlayer2")),
    ]
    switcher = SimpleNamespace(
        mediaPlayer=SimpleNamespace(stillBanks=3, stillFile=stills, source=sources),
        downstreamKeyer=keyers,
        connected=False,
        _lastContact=time.time(),
        atemcg_init_complete=threading.Event(),
        disconnect=lambda: None,
    )
    switcher.atemcg_init_complete.set()
    return switcher


def test_program_state_names_the_still_each_keyer_shows():
    state = atem_graphics.read_program_state(fake_pyatemmax_switcher(), dsk_count=2, player_count=2)

    assert state["dsks"][0] == {
        "index": 1, "onAir": True, "inTransition": False, "fill": "mediaPlayer1", "mediaPlayer": 1, "slot": 3, "name": "Sponsor",
    }
    # DSK 2 shows media player 2, which points at a cleared slot: no stale name.
    assert state["dsks"][1]["slot"] == 2
    assert state["dsks"][1]["name"] is None
    assert [still["name"] for still in state["stills"]] == ["Host", None, "Sponsor"]


def test_monitor_reports_live_state_and_stops(monkeypatch):
    switcher = fake_pyatemmax_switcher()
    stopped = []
    switcher.disconnect = lambda: stopped.append(True)
    monkeypatch.setattr(atem_monitor, "start_switcher", lambda ip, level: switcher)
    monkeypatch.setattr(atem_monitor.atem_discovery, "read_switcher_info",
                        lambda ip: {"model": "ATEM Television Studio HD", "dsks": 2, "mediaPlayers": 2, "stillSlots": 3})

    first = atem_monitor.program_state("192.0.2.10")
    deadline = time.monotonic() + 2
    while first["status"] == "connecting" and time.monotonic() < deadline:
        time.sleep(0.02)
        first = atem_monitor.program_state("192.0.2.10")

    assert first["live"] is True
    assert first["model"] == "ATEM Television Studio HD"
    assert [k["index"] for k in first["dsks"]] == [1, 2]
    assert first["dsks"][0]["name"] == "Sponsor"

    # Asking about another switcher closes the first connection.
    monkeypatch.setattr(atem_monitor, "start_switcher", lambda ip, level: fake_pyatemmax_switcher())
    atem_monitor.program_state("192.0.2.11")
    assert stopped == [True]
    atem_monitor.stop_all()


def test_counts_come_from_the_live_connection_when_the_probe_is_refused():
    switcher = fake_pyatemmax_switcher()
    switcher.atemModel = "ATEM Television Studio HD"
    switcher.atemcg_dsk_indexes, switcher.atemcg_player_indexes = {0, 1}, {0, 1}
    monitor = atem_monitor.SwitcherMonitor.__new__(atem_monitor.SwitcherMonitor)
    # A "fully booked" switcher answers the handshake without saying anything.
    monitor.counts = {"model": None, "dsks": None, "mediaPlayers": None, "stillSlots": None}
    monitor.ip, monitor.switcher, monitor._lock = "192.0.2.13", switcher, threading.Lock()

    state = monitor.snapshot()

    assert state["counts"] == {"dsks": 2, "mediaPlayers": 2, "stillSlots": 3}
    assert state["model"] == "ATEM Television Studio HD"
    assert len(state["dsks"]) == len(state["mediaPlayers"]) == 2


def test_start_switcher_records_which_keyers_and_players_exist(monkeypatch):
    monkeypatch.setattr(atem_graphics.PyATEMMax.ATEMMax, "connect", lambda *a, **k: None)
    switcher = atem_graphics.start_switcher("192.0.2.14")
    for record in ("DskS", "MPCE"):
        for index in (0, 1):
            monkeypatch.setattr(switcher._inBuf, "getU8", lambda offset, index=index: index if offset == 0 else 0)
            try:
                switcher._cmdHandlers[record]["callback"](record)
            except Exception:
                pass  # no real packet behind it; only the index matters here

    assert switcher.atemcg_dsk_indexes == {0, 1}
    assert switcher.atemcg_player_indexes == {0, 1}


def test_stale_connection_is_reported_as_lost(monkeypatch):
    switcher = fake_pyatemmax_switcher()
    switcher._lastContact = time.time() - 10
    monitor = atem_monitor.SwitcherMonitor.__new__(atem_monitor.SwitcherMonitor)
    monitor.ip, monitor.counts, monitor.switcher = "192.0.2.12", {}, switcher
    monitor._lock = threading.Lock()
    assert monitor.snapshot()["status"] == "lost"


class FakeTransfer:
    """Stands in for pyatem's AtemProtocol in the transfer-connection section."""

    def __init__(self, ip):
        self.callbacks = {}
        self.mixerstate = {
            "firmware-version": "<firmware-version 2.30>",
            "mediaplayer-slots": SimpleNamespace(stills=20, clips=0),
        }

    def on(self, event, callback):
        self.callbacks.setdefault(event, []).append(callback)

    def connect(self):
        for callback in self.callbacks.get("connected", []):
            callback()

    def loop(self):
        pass


def test_diagnostics_report_for_a_television_studio_hd(monkeypatch):
    # The Mini Pro's _top bytes say 1 DSK / 1 media player; the records say 2 and 2.
    fake = FakeSwitcher("ATEM Television Studio HD", dsks=2, players=2)
    monkeypatch.setattr(atem_discovery, "ATEM_PORT", fake.port)
    control = fake_pyatemmax_switcher(on_air=False)
    control.atemcg_ready_via = "InCm"
    monkeypatch.setattr(atem_diagnostics, "connect_atem", lambda *a, **k: control)
    monkeypatch.setattr(atem_diagnostics, "disconnect_atem", lambda switcher: None)
    monkeypatch.setattr(atem_diagnostics, "_close_pyatem_connection", lambda connection: None)
    monkeypatch.setattr(atem_diagnostics.time, "sleep", lambda seconds: None)
    import pyatem.protocol
    monkeypatch.setattr(pyatem.protocol, "AtemProtocol", FakeTransfer)
    try:
        report, summary = atem_diagnostics.run_diagnostics("127.0.0.1", "test-build")
    finally:
        fake.close()

    assert summary["model"] == "ATEM Television Studio HD"
    assert (summary["dsks"], summary["mediaPlayers"], summary["protocol"]) == (2, 2, "2.32")
    assert "Protocol version (_ver):  2.32" in report
    assert "DSKs:                     2 (DskS records for [1, 2]; _top says 1)" in report
    assert "Connect 1: ready in" in report and "(via InCm)" in report
    assert "DSK 1: off air, fill media player 1, slot 3 \"Sponsor\"" in report
    assert "    2  (empty)" in report
    assert "_top record disagrees with the per-unit records about dsks" in report
    assert "nothing on it was changed" in report


def test_diagnostics_report_when_nothing_answers(monkeypatch):
    monkeypatch.setattr(atem_discovery, "capture_initial_state", lambda ip, timeout: None)
    report, summary = atem_diagnostics.run_diagnostics("127.0.0.1")
    assert "No answer on UDP port 9910." in report
    assert "did not answer on UDP 9910" in report
    assert summary["model"] is None
