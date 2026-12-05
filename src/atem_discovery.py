"""Find ATEM switchers on the local network.

ATEM switchers have no discovery broadcast of their own, so a scan sends the
first packet of the ATEM UDP handshake (port 9910) to every address on the
local subnet and collects whoever answers. For each switcher that answers, a
second, short handshake reads the product name (the ``_pin`` field the
switcher sends right after connecting) so the UI can show "ATEM Mini Pro"
instead of a bare IP address.

Nothing here changes switcher state. Half-open handshakes simply time out on
the switcher after a few seconds.
"""

from __future__ import annotations

import ipaddress
import logging
import socket
import struct
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Iterable

logger = logging.getLogger(__name__)

ATEM_PORT = 9910

FLAG_RELIABLE = 0x01
FLAG_SYN = 0x02
FLAG_ACK = 0x10

# Largest network a scan will walk, to keep a typo like /8 from sending
# sixteen million packets.
MAX_SCAN_HOSTS = 1024


def _packet(flags: int, session: int, ack_number: int = 0, data: bytes = b'') -> bytes:
    """Build an ATEM UDP packet (12-byte header, then payload)."""

    length = 12 + len(data)
    return struct.pack('>HHH2xHH', (flags << 11) | length, session, ack_number, 0, 0) + data


# SYN with the "hello" payload every ATEM client opens with.
HELLO_SESSION = 0x53AB
HELLO_PACKET = _packet(FLAG_SYN, HELLO_SESSION, data=bytes([0x01, 0, 0, 0, 0, 0, 0, 0]))


def _flags(data: bytes) -> int:
    return data[0] >> 3 if data else 0


def _is_handshake_reply(data: bytes) -> bool:
    return len(data) >= 12 and bool(_flags(data) & FLAG_SYN)


def local_networks() -> list[ipaddress.IPv4Network]:
    """The /24 networks of this computer's IPv4 addresses (loopback and link-local excluded)."""

    addresses: set[str] = set()

    # The address the OS would use to reach the outside world. No packet is
    # sent: connect() on a UDP socket only picks a route.
    for probe_target in ('10.255.255.255', '192.168.255.255', '8.8.8.8'):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.connect((probe_target, 1))
                addresses.add(sock.getsockname()[0])
        except OSError:
            continue

    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            addresses.add(info[4][0])
    except OSError:
        pass

    networks: list[ipaddress.IPv4Network] = []
    for address in sorted(addresses):
        try:
            ip = ipaddress.IPv4Address(address)
        except ValueError:
            continue
        if ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast:
            continue
        network = ipaddress.IPv4Network(f'{ip}/24', strict=False)
        if network not in networks:
            networks.append(network)
    return networks


def parse_networks(text: str) -> list[ipaddress.IPv4Network]:
    """Parse a user-supplied subnet list such as "192.168.1.0/24, 10.0.0.5".

    A bare address is widened to its /24. Raises ValueError on bad input or a
    network larger than MAX_SCAN_HOSTS addresses.
    """

    networks: list[ipaddress.IPv4Network] = []
    for part in text.replace(';', ',').replace(' ', ',').split(','):
        part = part.strip()
        if not part:
            continue
        if '/' not in part:
            part = f'{part}/24'
        network = ipaddress.IPv4Network(part, strict=False)
        if network.num_addresses > MAX_SCAN_HOSTS:
            raise ValueError(f'{network} is too large to scan; use a /22 or smaller')
        networks.append(network)
    return networks


def _hosts(networks: Iterable[ipaddress.IPv4Network]) -> list[str]:
    seen: set[str] = set()
    hosts: list[str] = []
    for network in networks:
        candidates = list(network.hosts()) or [network.network_address]
        for host in candidates:
            text = str(host)
            if text not in seen:
                seen.add(text)
                hosts.append(text)
    if len(hosts) > MAX_SCAN_HOSTS:
        raise ValueError(f'Scan covers {len(hosts)} addresses; limit is {MAX_SCAN_HOSTS}')
    return hosts


def find_responding_hosts(hosts: list[str], wait: float = 1.5) -> list[str]:
    """Send one handshake packet to each host and return the ones that answered like an ATEM."""

    found: list[str] = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setblocking(False)
        for index, host in enumerate(hosts):
            try:
                sock.sendto(HELLO_PACKET, (host, ATEM_PORT))
            except OSError:
                # Unreachable network, permission problems on broadcast
                # addresses and similar: skip the host.
                continue
            if index % 64 == 63:
                time.sleep(0.01)  # do not flood small switches/Wi-Fi

        deadline = time.monotonic() + wait
        while time.monotonic() < deadline:
            try:
                data, (address, port) = sock.recvfrom(2048)
            except BlockingIOError:
                time.sleep(0.02)
                continue
            except OSError:
                # e.g. Windows reports ICMP port-unreachable as a recv error.
                continue
            if port == ATEM_PORT and _is_handshake_reply(data) and address not in found:
                found.append(address)
    return found


def _commands(data: bytes):
    """Yield (name, payload) for each command in an ATEM packet's payload."""

    offset = 12
    while offset + 8 <= len(data):
        length = struct.unpack_from('>H', data, offset)[0]
        if length < 8 or offset + length > len(data):
            return
        yield data[offset + 4:offset + 8], data[offset + 8:offset + length]
        offset += length


def _parse_topology(payload: bytes) -> dict[str, int]:
    """Downstream keyer and media player counts from a ``_top`` record.

    Only a fallback: the ``_top`` byte layout differs between firmware
    versions. This is pyatem's layout, checked on an ATEM Mini Pro (protocol
    2.32). Counts outside 1-4 mean an unfamiliar layout and are ignored.
    """

    counts: dict[str, int] = {}
    if len(payload) >= 6:
        for key, offset in (('dsks', 2), ('mediaPlayers', 5)):
            if 1 <= payload[offset] <= 4:
                counts[key] = payload[offset]
    return counts


# Records kept whole by capture_initial_state(); everything else is only counted.
KEPT_RECORDS = {b'_ver', b'_pin', b'_top', b'_mpl', b'DskS', b'MPCE', b'VidM', b'InCm'}


def capture_initial_state(ip: str, timeout: float = 2.0) -> dict[str, object] | None:
    """Handshake with one switcher and record the initial state it sends.

    Returns None if nothing answered. Otherwise a dict with timings in ms
    ('helloMs', 'initCompleteMs'), 'bookedReplies' (times the switcher said it
    had no free session), 'packets', 'bytes', 'commands' (record name ->
    count) and 'records' (name -> list of payloads, for KEPT_RECORDS).
    """

    started = time.monotonic()
    capture: dict[str, object] = {
        'helloMs': None, 'initCompleteMs': None, 'bookedReplies': 0,
        'packets': 0, 'bytes': 0, 'commands': {}, 'records': {},
    }
    commands: dict[str, int] = capture['commands']  # type: ignore[assignment]
    records: dict[bytes, list[bytes]] = capture['records']  # type: ignore[assignment]
    answered = False
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(0.25)
            sock.sendto(HELLO_PACKET, (ip, ATEM_PORT))
            deadline = started + timeout
            handshake_done = False
            while time.monotonic() < deadline:
                try:
                    data, (address, _port) = sock.recvfrom(4096)
                except socket.timeout:
                    if not handshake_done:
                        sock.sendto(HELLO_PACKET, (ip, ATEM_PORT))
                    continue
                if address != ip or len(data) < 12:
                    continue
                answered = True
                capture['packets'] += 1  # type: ignore[operator]
                capture['bytes'] += len(data)  # type: ignore[operator]

                flags = _flags(data)
                session = struct.unpack_from('>H', data, 2)[0]
                if flags & FLAG_SYN:
                    if capture['helloMs'] is None:
                        capture['helloMs'] = round((time.monotonic() - started) * 1000, 1)
                    if len(data) > 12 and data[12] == 0x03:
                        # "Fully booked": no free session yet. Old sessions
                        # free up within a few seconds, so ask again shortly.
                        capture['bookedReplies'] += 1  # type: ignore[operator]
                        time.sleep(0.3)
                        sock.sendto(HELLO_PACKET, (ip, ATEM_PORT))
                        continue
                    if not handshake_done:
                        sock.sendto(_packet(FLAG_ACK, HELLO_SESSION), (ip, ATEM_PORT))
                        handshake_done = True
                    continue

                if flags & FLAG_RELIABLE:
                    sequence = struct.unpack_from('>H', data, 10)[0]
                    sock.sendto(_packet(FLAG_ACK, session, ack_number=sequence), (ip, ATEM_PORT))

                finished = False
                for name, payload in _commands(data):
                    text = name.decode('latin-1')
                    commands[text] = commands.get(text, 0) + 1
                    if name in KEPT_RECORDS:
                        records.setdefault(name, []).append(payload)
                    if name == b'InCm':
                        finished = True
                # InCm ends the initial state, so every record has arrived.
                if finished:
                    capture['initCompleteMs'] = round((time.monotonic() - started) * 1000, 1)
                    break
    except OSError as exc:
        logger.debug('Capturing state from %s failed: %s', ip, exc)
        capture['error'] = str(exc)
    return capture if answered else None


def switcher_info_from_capture(capture: dict[str, object]) -> dict[str, object]:
    """Model and capabilities from a capture_initial_state() result.

    DSK and media player counts come from counting the per-keyer ``DskS`` and
    per-player ``MPCE`` state records the switcher sends for each one it has
    (first byte: zero-based index). That works on any model and firmware;
    the ``_top`` counts are used only if those records are missing.
    """

    records: dict[bytes, list[bytes]] = capture.get('records', {})  # type: ignore[assignment]
    info: dict[str, object] = {'model': None, 'dsks': None, 'mediaPlayers': None, 'stillSlots': None}
    for payload in records.get(b'_pin', []):
        if len(payload) >= 40:
            info['model'] = payload[:40].split(b'\0', 1)[0].decode('utf-8', 'replace').strip() or None
    for payload in records.get(b'_mpl', []):
        if payload:
            info['stillSlots'] = payload[0] or None
    topology: dict[str, int] = {}
    for payload in records.get(b'_top', []):
        topology = _parse_topology(payload)
    for key, name in (('dsks', b'DskS'), ('mediaPlayers', b'MPCE')):
        indexes = {payload[0] for payload in records.get(name, []) if payload}
        info[key] = (max(indexes) + 1) if indexes else topology.get(key)
    return info


def read_switcher_info(ip: str, timeout: float = 2.0) -> dict[str, object] | None:
    """Handshake with one switcher and read what it says about itself.

    Returns {'model', 'dsks', 'mediaPlayers', 'stillSlots'} (values None when
    not reported), or None if the switcher did not answer.
    """

    capture = capture_initial_state(ip, timeout=timeout)
    return switcher_info_from_capture(capture) if capture is not None else None


def read_product_name(ip: str, timeout: float = 2.0) -> str | None:
    """Complete a handshake with one switcher and return its product name, or None."""

    info = read_switcher_info(ip, timeout=timeout)
    return info['model'] if info else None  # type: ignore[return-value]


def probe_switcher(ip: str, timeout: float = 2.0) -> dict[str, object]:
    """Check whether an ATEM answers at ``ip``, with its model and capabilities if it does."""

    info = read_switcher_info(ip, timeout=timeout)
    if info is not None:
        return {'ip': ip, 'online': True, **info}
    online = bool(find_responding_hosts([ip], wait=min(timeout, 1.0)))
    return {'ip': ip, 'online': online, 'model': None, 'dsks': None, 'mediaPlayers': None, 'stillSlots': None}


def scan_for_switchers(
    networks: list[ipaddress.IPv4Network] | None = None,
    wait: float = 1.5,
) -> dict[str, object]:
    """Scan the given (or local) networks; return {'networks': [...], 'switchers': [...]}."""

    if networks is None:
        networks = local_networks()
    if not networks:
        raise RuntimeError('No local IPv4 network found to scan. Enter a subnet such as 192.168.1.0/24.')

    hosts = _hosts(networks)
    logger.info('Scanning %d addresses on %s for ATEM switchers', len(hosts), ', '.join(map(str, networks)))
    responders = find_responding_hosts(hosts, wait=wait)

    switchers: list[dict[str, object]] = []
    if responders:
        with ThreadPoolExecutor(max_workers=min(8, len(responders))) as pool:
            infos = list(pool.map(read_switcher_info, responders))
        for ip, info in zip(responders, infos):
            switchers.append({'ip': ip, 'model': None, 'dsks': None, 'mediaPlayers': None, 'stillSlots': None, **(info or {})})

    switchers.sort(key=lambda item: tuple(int(part) for part in str(item['ip']).split('.')))
    logger.info('Scan found %d switcher(s)', len(switchers))
    return {'networks': [str(network) for network in networks], 'switchers': switchers}
