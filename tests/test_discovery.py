"""Network scan for ATEM switchers, against a fake switcher on localhost."""

import socket
import struct
import threading

import pytest

import atem_discovery


class FakeSwitcher:
    """Answers the ATEM handshake and then sends a state packet with a product name."""

    # _top exactly as an ATEM Mini Pro (protocol 2.32) sends it: 1 DSK, 1 media player.
    MINI_PRO_TOPOLOGY = bytes.fromhex("01 13 01 02 00 01 01 00 0a 01 00 00 00 00 00 01 00 00 01 00 00 00 01 01 01 00 00 00")

    def __init__(self, product_name="ATEM Mini Extreme ISO", dsks=1, players=1, topology=MINI_PRO_TOPOLOGY):
        self.product_name = product_name.encode()
        self.dsks = dsks
        self.players = players
        self.topology = topology
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(0.2)
        self.port = self.sock.getsockname()[1]
        self.running = True
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def serve(self):
        while self.running:
            try:
                data, address = self.sock.recvfrom(2048)
            except (socket.timeout, OSError):
                continue
            flags = data[0] >> 3
            if flags & atem_discovery.FLAG_SYN:
                reply = atem_discovery._packet(atem_discovery.FLAG_SYN, 0x53AB, data=bytes([0x02, 0, 0, 0, 0, 0, 0, 0]))
                self.sock.sendto(reply, address)
            elif flags & atem_discovery.FLAG_ACK and struct.unpack_from(">H", data, 4)[0] == 0:
                pin = struct.pack(">HH4s40sB3x", 52, 0, b"_pin", self.product_name, 0x0F)
                version = struct.pack(">HH4sHH", 12, 0, b"_ver", 2, 32)
                topology = struct.pack(">HH4s", 8 + len(self.topology), 0, b"_top") + self.topology
                media_pool = struct.pack(">HH4sBB2x", 12, 0, b"_mpl", 20, 0)
                # One state record per keyer / media player, index first, as the switcher sends them.
                keyers = b"".join(struct.pack(">HH4sB11x", 20, 0, b"DskS", i) for i in range(self.dsks))
                players = b"".join(struct.pack(">HH4sBBBx", 12, 0, b"MPCE", i, 1, 0) for i in range(self.players))
                done = struct.pack(">HH4sB3x", 12, 0, b"InCm", 1)
                state = atem_discovery._packet(
                    atem_discovery.FLAG_RELIABLE, 0x8001,
                    data=version + pin + topology + media_pool + keyers + players + done)
                self.sock.sendto(state, address)

    def close(self):
        self.running = False
        self.thread.join(timeout=1)
        self.sock.close()


@pytest.fixture
def fake_switcher(monkeypatch):
    switcher = FakeSwitcher()
    monkeypatch.setattr(atem_discovery, "ATEM_PORT", switcher.port)
    yield switcher
    switcher.close()


def test_scan_finds_the_switcher_and_reads_its_name(fake_switcher):
    result = atem_discovery.scan_for_switchers(atem_discovery.parse_networks("127.0.0.1/32"), wait=0.5)
    assert result["networks"] == ["127.0.0.1/32"]
    assert result["switchers"] == [{
        "ip": "127.0.0.1", "model": "ATEM Mini Extreme ISO", "dsks": 1, "mediaPlayers": 1, "stillSlots": 20,
    }]


def test_probe_reports_online_switcher(fake_switcher):
    assert atem_discovery.probe_switcher("127.0.0.1", timeout=1) == {
        "ip": "127.0.0.1", "online": True, "model": "ATEM Mini Extreme ISO",
        "dsks": 1, "mediaPlayers": 1, "stillSlots": 20,
    }


def test_counts_come_from_per_keyer_and_per_player_records(monkeypatch):
    # A Television Studio HD has 2 DSKs and 2 media players. Give it a _top in a
    # layout this code does not know (the Mini Pro's bytes say 1 and 1): the
    # DskS/MPCE records must win, so DSK 2 and media player 2 are not hidden.
    switcher = FakeSwitcher("ATEM Television Studio HD", dsks=2, players=2)
    monkeypatch.setattr(atem_discovery, "ATEM_PORT", switcher.port)
    try:
        info = atem_discovery.probe_switcher("127.0.0.1", timeout=1)
    finally:
        switcher.close()
    assert (info["model"], info["dsks"], info["mediaPlayers"], info["stillSlots"]) == ("ATEM Television Studio HD", 2, 2, 20)


def test_topology_is_the_fallback_without_per_unit_records(monkeypatch):
    switcher = FakeSwitcher(dsks=0, players=0)
    monkeypatch.setattr(atem_discovery, "ATEM_PORT", switcher.port)
    try:
        info = atem_discovery.probe_switcher("127.0.0.1", timeout=1)
    finally:
        switcher.close()
    assert (info["dsks"], info["mediaPlayers"]) == (1, 1)


def test_probe_reports_silence_as_offline(monkeypatch):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as idle:
        idle.bind(("127.0.0.1", 0))  # bound but never answers
        monkeypatch.setattr(atem_discovery, "ATEM_PORT", idle.getsockname()[1])
        assert atem_discovery.probe_switcher("127.0.0.1", timeout=0.4)["online"] is False


def test_parse_networks_widens_bare_addresses_and_rejects_huge_ranges():
    assert [str(n) for n in atem_discovery.parse_networks("192.168.10.7, 10.0.0.0/30")] == ["192.168.10.0/24", "10.0.0.0/30"]
    with pytest.raises(ValueError, match="too large"):
        atem_discovery.parse_networks("10.0.0.0/8")
    with pytest.raises(ValueError):
        atem_discovery.parse_networks("not-a-network")


def test_unfamiliar_topology_counts_are_not_trusted():
    assert atem_discovery._parse_topology(bytes([1, 20, 1, 2, 0, 1])) == {"dsks": 1, "mediaPlayers": 1}
    assert atem_discovery._parse_topology(bytes([1, 20, 0, 2, 0, 9])) == {}
    assert atem_discovery._parse_topology(b"\x01") == {}


def test_local_networks_skip_loopback():
    assert all(not network.network_address.is_loopback for network in atem_discovery.local_networks())


def _post_probe(port, body):
    import http.client
    import json

    import ui

    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    connection.request("POST", "/api/probe", json.dumps(body),
                       {"Content-Type": "application/json", ui.API_HEADER_NAME: ui.API_HEADER_VALUE})
    response = connection.getresponse()
    data = json.loads(response.read())
    connection.close()
    return response.status, data


def test_quick_probe_only_sends_a_handshake_packet(fake_switcher, server_port, monkeypatch):
    # The page re-checks saved switchers with this every 20 s; it must not open a session.
    def no_session(*args, **kwargs):
        raise AssertionError("a quick probe must not read the switcher's info")

    monkeypatch.setattr(atem_discovery, "read_switcher_info", no_session)
    assert _post_probe(server_port, {"ip": "127.0.0.1", "quick": True}) == (200, {"ip": "127.0.0.1", "online": True})


def test_quick_probe_reports_silence_as_offline(server_port, monkeypatch):
    silent = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    silent.bind(("127.0.0.1", 0))
    monkeypatch.setattr(atem_discovery, "ATEM_PORT", silent.getsockname()[1])
    try:
        assert _post_probe(server_port, {"ip": "127.0.0.1", "quick": True})[1]["online"] is False
    finally:
        silent.close()
