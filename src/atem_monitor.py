"""A live connection to the selected switcher, for the Program panel.

The panel asks about once a second what is on air. Opening a new switcher
session for each question would be slow and would use up the switcher's few
session places (an ATEM Mini Pro answers "fully booked" after a handful of
quick reconnects). So one connection per selected switcher stays open, and
PyATEMMax keeps its state current as the switcher reports changes, including
ones made on the switcher's own buttons or in ATEM Software Control.

The connection is closed when another switcher is selected, or when the page
has not asked for 30 seconds (the window was closed).
"""

from __future__ import annotations

import logging
import threading
import time

import atem_discovery
from atem_graphics import read_program_state, start_switcher

logger = logging.getLogger(__name__)

IDLE_SECONDS = 30.0
# The switcher sends state many times a second; this long without any
# packet means the connection is gone (PyATEMMax reconnects by itself).
STALE_SECONDS = 2.5


class SwitcherMonitor:
    def __init__(self, ip: str) -> None:
        self.ip = ip
        self.last_poll = time.monotonic()
        self.counts: dict[str, object] = {}
        self.switcher = None
        self.stopped = False
        self._lock = threading.Lock()
        threading.Thread(target=self._start, name=f'atem-monitor-{ip}', daemon=True).start()

    def _start(self) -> None:
        # The capabilities are read once, with a short handshake of their own,
        # because PyATEMMax's topology parsing does not fit current firmware.
        info = atem_discovery.read_switcher_info(self.ip) or {}
        switcher = start_switcher(self.ip, logging.CRITICAL)
        with self._lock:
            self.counts = info
            if self.stopped:
                switcher.disconnect()
            else:
                self.switcher = switcher
        logger.info('Watching %s for the Program panel', self.ip)

    def snapshot(self) -> dict[str, object]:
        self.last_poll = time.monotonic()
        with self._lock:
            switcher = self.switcher
            counts = dict(self.counts)
        result: dict[str, object] = {'ip': self.ip, 'model': counts.get('model'), 'live': False}
        if switcher is None:
            result['status'] = 'connecting'
            return result

        last_contact = getattr(switcher, '_lastContact', 0) or 0
        ready = switcher.atemcg_init_complete.is_set() or switcher.connected
        if not ready or time.time() - last_contact > STALE_SECONDS:
            result['status'] = 'connecting' if not ready else 'lost'
            return result

        result['status'] = 'live'
        result['live'] = True
        result.update(read_program_state(
            switcher,
            dsk_count=int(counts.get('dsks') or 4),
            player_count=int(counts.get('mediaPlayers') or 4),
        ))
        return result

    def stop(self) -> None:
        with self._lock:
            self.stopped = True
            switcher, self.switcher = self.switcher, None
        if switcher is not None:
            try:
                switcher.disconnect()
            except Exception:
                pass
            logger.info('Stopped watching %s', self.ip)


_MONITORS: dict[str, SwitcherMonitor] = {}
_REGISTRY_LOCK = threading.Lock()
_REAPER_STARTED = False


def _reap_idle() -> None:
    while True:
        time.sleep(5)
        with _REGISTRY_LOCK:
            idle = [ip for ip, monitor in _MONITORS.items() if time.monotonic() - monitor.last_poll > IDLE_SECONDS]
            stopping = [_MONITORS.pop(ip) for ip in idle]
        for monitor in stopping:
            monitor.stop()


def program_state(ip: str) -> dict[str, object]:
    """Live Program-panel state for ``ip``; starts watching it if needed.

    Only one switcher is watched at a time: asking about another stops the
    previous connection.
    """

    global _REAPER_STARTED
    with _REGISTRY_LOCK:
        if not _REAPER_STARTED:
            threading.Thread(target=_reap_idle, name='atem-monitor-reaper', daemon=True).start()
            _REAPER_STARTED = True
        stopping = [monitor for other, monitor in _MONITORS.items() if other != ip]
        for monitor in stopping:
            del _MONITORS[monitor.ip]
        monitor = _MONITORS.get(ip)
        if monitor is None:
            monitor = _MONITORS[ip] = SwitcherMonitor(ip)
    for old in stopping:
        old.stop()
    return monitor.snapshot()


def stop_all() -> None:
    with _REGISTRY_LOCK:
        monitors = list(_MONITORS.values())
        _MONITORS.clear()
    for monitor in monitors:
        monitor.stop()
