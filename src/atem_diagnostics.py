"""A read-only diagnostics report for one switcher.

Run it once per ATEM model and attach the text to a test issue: it records
what the app depends on (handshake timing, firmware protocol version, how
many keyers, media players and still slots the switcher reports, and how
both connection libraries behave), so a problem on a model nobody here has
can be fixed from the report. Nothing on the switcher is changed.
"""

from __future__ import annotations

import logging
import platform
import socket
import sys
import time
from datetime import datetime
from importlib import metadata
from typing import Callable

import atem_discovery
from atem_graphics import (
    _close_pyatem_connection,
    _pump,
    connect_atem,
    disconnect_atem,
    read_program_state,
)

PACKAGES = ('PyATEMMax', 'pyatem', 'psd-tools', 'pillow', 'pywebview')


def _package_versions() -> str:
    versions = []
    for name in PACKAGES:
        try:
            versions.append(f'{name} {metadata.version(name)}')
        except metadata.PackageNotFoundError:
            versions.append(f'{name} (not installed)')
    return ', '.join(versions)


def _section(lines: list[str], findings: list[str], title: str, body: Callable[[list[str], list[str]], None]) -> None:
    lines.append('')
    lines.append(f'== {title} ==')
    try:
        body(lines, findings)
    except Exception as exc:  # one failing section must not lose the rest
        lines.append(f'FAILED: {type(exc).__name__}: {exc}')
        findings.append(f'{title} failed: {exc}')


def run_diagnostics(ip: str, app_build: str = '') -> tuple[str, dict[str, object]]:
    """Test the switcher at ``ip`` (read-only). Returns (report text, summary)."""

    lines: list[str] = []
    findings: list[str] = []
    summary: dict[str, object] = {'ip': ip, 'model': None}
    lines.append('ATEM Graphics diagnostics report')
    lines.append(f'Created:  {datetime.now().isoformat(timespec="seconds")}')
    lines.append(f'App:      build {app_build or "unknown"}')
    lines.append(f'System:   {platform.platform()}, Python {sys.version.split()[0]}')
    lines.append(f'Packages: {_package_versions()}')
    lines.append(f'Switcher: {ip}')
    lines.append('Only reads from the switcher; nothing on it was changed.')

    try:
        address = socket.gethostbyname(ip)
    except OSError as exc:
        lines.append(f'Could not resolve {ip}: {exc}')
        findings.append(f'The address {ip} could not be resolved.')
        return _finish(lines, findings), summary
    if address != ip:
        lines.append(f'Resolved: {address}')

    capture: dict[str, object] = {}

    def handshake(out: list[str], notes: list[str]) -> None:
        nonlocal capture
        result = atem_discovery.capture_initial_state(address, timeout=4.0)
        if result is None:
            out.append('No answer on UDP port 9910.')
            notes.append('The switcher did not answer on UDP 9910 (wrong address, powered off, or blocked by a firewall).')
            return
        capture = result
        records: dict[bytes, list[bytes]] = result['records']  # type: ignore[assignment]
        info = atem_discovery.switcher_info_from_capture(result)
        summary.update(info)
        out.append(f'Hello answered after:     {result["helloMs"]} ms')
        out.append(f'"Fully booked" replies:   {result["bookedReplies"]}')
        out.append(f'Initial state complete:   {result["initCompleteMs"]} ms ({result["packets"]} packets, {result["bytes"]} bytes)')
        if result.get('error'):
            out.append(f'Socket error:             {result["error"]}')
        for payload in records.get(b'_ver', [])[:1]:
            if len(payload) >= 4:
                major, minor = int.from_bytes(payload[0:2], 'big'), int.from_bytes(payload[2:4], 'big')
                out.append(f'Protocol version (_ver):  {major}.{minor}')
                summary['protocol'] = f'{major}.{minor}'
        out.append(f'Model (_pin):             {info["model"]}')
        for payload in records.get(b'VidM', [])[:1]:
            out.append(f'Video mode code (VidM):   {payload[0] if payload else "?"}')
        for payload in records.get(b'_mpl', [])[:1]:
            out.append(f'Media pool (_mpl):        {payload[0] if payload else "?"} still slots, {payload[1] if len(payload) > 1 else "?"} clips')
        dsk_indexes = sorted({p[0] for p in records.get(b'DskS', []) if p})
        player_indexes = sorted({p[0] for p in records.get(b'MPCE', []) if p})
        topology = {}
        for payload in records.get(b'_top', [])[:1]:
            topology = atem_discovery._parse_topology(payload)
            out.append(f'Topology raw (_top):      {payload.hex(" ")}')
        out.append(f'DSKs:                     {info["dsks"]} (DskS records for {[i + 1 for i in dsk_indexes]}; _top says {topology.get("dsks")})')
        out.append(f'Media players:            {info["mediaPlayers"]} (MPCE records for {[i + 1 for i in player_indexes]}; _top says {topology.get("mediaPlayers")})')
        commands: dict[str, int] = result['commands']  # type: ignore[assignment]
        out.append('Record types received:    ' + ', '.join(f'{name}×{count}' for name, count in sorted(commands.items())))

        if result['initCompleteMs'] is None:
            notes.append('The switcher never signalled "initialization complete" (InCm); the app would wait up to 10 s per action.')
        if result['bookedReplies']:
            notes.append(f'The switcher said "fully booked" {result["bookedReplies"]} time(s): other programs or recent sessions hold its connection places.')
        for key, indexes in (('dsks', dsk_indexes), ('mediaPlayers', player_indexes)):
            if indexes and topology.get(key) and topology[key] != max(indexes) + 1:
                notes.append(f'The _top record disagrees with the per-unit records about {key}; the app uses the per-unit records ({max(indexes) + 1}).')
        if not dsk_indexes or not player_indexes:
            notes.append('No per-keyer or per-player records were seen; DSK/media player counts fall back to _top and may be wrong.')

    _section(lines, findings, '1. Handshake and initial state', handshake)
    if not capture:
        return _finish(lines, findings), summary

    state: dict[str, object] = {}

    def control(out: list[str], notes: list[str]) -> None:
        nonlocal state
        for attempt in (1, 2):
            if attempt == 2:
                time.sleep(1.0)
            started = time.monotonic()
            switcher = connect_atem(address, timeout=10, log_level=logging.CRITICAL)
            elapsed = time.monotonic() - started
            try:
                ready_via = getattr(switcher, 'atemcg_ready_via', None)
                out.append(f'Connect {attempt}: ready in {elapsed:.2f} s (via {ready_via})')
                if elapsed > 1.5:
                    notes.append(f'Control connection {attempt} took {elapsed:.1f} s (Take to air / Off air wait this long).')
                if attempt == 1:
                    state = read_program_state(
                        switcher,
                        dsk_count=int(summary.get('dsks') or 4),
                        player_count=int(summary.get('mediaPlayers') or 4),
                    )
            finally:
                disconnect_atem(switcher)

    _section(lines, findings, '2. Control connection (PyATEMMax: Take to air, Off air)', control)

    def transfer(out: list[str], notes: list[str]) -> None:
        from pyatem.protocol import AtemProtocol

        connection = AtemProtocol(address)
        ready = {'done': False}
        connection.on('connected', lambda *_: ready.update(done=True))
        started = time.monotonic()
        connection.connect()
        try:
            while not ready['done'] and time.monotonic() - started < 10:
                _pump(connection)
            elapsed = time.monotonic() - started
            if not ready['done']:
                out.append('Did not finish connecting within 10 s.')
                notes.append('The transfer connection (uploads, downloads, Clear) did not finish connecting.')
                return
            out.append(f'Connected in:     {elapsed:.2f} s')
            mixer = connection.mixerstate
            out.append(f'Firmware:         {mixer.get("firmware-version")}')
            mode = mixer.get('video-mode')
            if mode is not None:
                try:
                    out.append(f'Video mode:       {mode!r}, resolution {mode.get_resolution()}')
                except Exception:
                    out.append(f'Video mode:       {mode!r}')
            slots = mixer.get('mediaplayer-slots')
            if slots is not None:
                out.append(f'Media pool:       {slots.stills} still slots, {slots.clips} clips')
            if elapsed > 2:
                notes.append(f'The transfer connection took {elapsed:.1f} s to connect.')
        finally:
            _close_pyatem_connection(connection)

    _section(lines, findings, '3. Transfer connection (pyatem: upload, download, Clear)', transfer)

    def current(out: list[str], notes: list[str]) -> None:
        if not state:
            out.append('Not available (the control connection failed).')
            return
        for keyer in state['dsks']:  # type: ignore[union-attr]
            source = f'media player {keyer["mediaPlayer"]}' if keyer['mediaPlayer'] else keyer['fill']
            shows = f', slot {keyer["slot"]} "{keyer["name"]}"' if keyer['slot'] else ''
            out.append(f'DSK {keyer["index"]}: {"ON AIR" if keyer["onAir"] else "off air"}, fill {source}{shows}')
        for player in state['mediaPlayers']:  # type: ignore[union-attr]
            shows = f' slot {player["slot"]} "{player["name"]}"' if player['slot'] else ''
            out.append(f'Media player {player["index"]}: {player["type"]}{shows}')
        stills = state['stills']  # type: ignore[assignment]
        used = [still for still in stills if still['used']]
        out.append(f'Still slots in use: {len(used)} of {len(stills)}')
        for still in stills:
            out.append(f'  {still["slot"]:>3}  {still["name"] if still["used"] else "(empty)"}')

    _section(lines, findings, '4. Current state', current)
    return _finish(lines, findings), summary


def _finish(lines: list[str], findings: list[str]) -> str:
    lines.append('')
    lines.append('== Findings ==')
    lines.extend(f'- {finding}' for finding in findings) if findings else lines.append('- Nothing unusual.')
    return '\n'.join(lines) + '\n'
