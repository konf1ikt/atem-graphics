"""Planning Center leaders, library matching, and the Service endpoints (no network, no real PSDs)."""

import datetime as dt
import io
import json
import os
import stat
import sys

import pytest
from PIL import Image, PngImagePlugin

import app_config
import l3_library
import pco
import ui
from test_ui_features import request


def note(note_id, column, content):
    return {"type": "ItemNote", "id": note_id, "attributes": {"category_name": column, "content": content}}


def item(sequence, title, *note_ids):
    return {"type": "Item", "id": f"i{sequence}", "attributes": {"title": title, "sequence": sequence},
            "relationships": {"item_notes": {"data": [{"type": "ItemNote", "id": n} for n in note_ids]}}}


PLAN_ITEMS = {
    "data": [
        item(3, "Prayer of Confession", "n3"),
        item(1, "Welcome", "n1", "n1a"),
        item(2, "Opening Hymn", "n2"),
        item(4, "Message", "n4"),
        item(5, "Candle Lighting", "n5"),
        item(6, "Benediction", "n6"),
    ],
    "included": [
        note("n1", "Leader", "Pastor Dana"),
        note("n1a", "Audio", "Handheld 2"),
        note("n2", "Leader", "Choir"),
        note("n3", "Leader", "Lee  Harmon"),
        note("n4", "Leader", "pastor dana"),
        note("n5", "Leader", "Robin Hale, Theo & Mara and kids"),
        note("n6", "leader", "Pastor Dana"),
    ],
}


def test_leaders_are_listed_once_in_service_order_without_groups():
    result = pco.leaders_from_plan(PLAN_ITEMS, "Leader", pco.parse_groups("Choir, Praise Team"))
    assert [(l["leader"], l["items"]) for l in result["leaders"]] == [
        ("Pastor Dana", ["Welcome", "Message", "Benediction"]),
        ("Lee Harmon", ["Prayer of Confession"]),
        ("Robin Hale, Theo & Mara and kids", ["Candle Lighting"]),
    ]
    assert result["groups"] == ["Choir"]
    assert result["leaders"][0]["key"] == "pastor dana"


def test_client_maps_errors_and_never_sends_credentials_elsewhere(monkeypatch):
    import urllib.error

    client = pco.Client("id", "secret")
    with pytest.raises(pco.PCOError, match="outside its API"):
        client.get("https://example.com/steal")

    def refuse(request, timeout):
        assert request.get_header("Authorization").startswith("Basic ")
        raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, None)

    monkeypatch.setattr(pco.urllib.request, "urlopen", refuse)
    with pytest.raises(pco.PCOError, match="refused the application ID or secret"):
        pco.service_types(client)


LIBRARY = [
    {"file": "AVERY COLLINS.psd", "lines": ["AVERY COLLINS"]},
    {"file": "REV DANA.psd", "lines": ["Rev. DANA REYES"]},
    {"file": "DANA PRICE.psd", "lines": ["DANA PRICE"]},
    {"file": "Pat moreno.psd", "lines": ["PAT MORENO"]},
    {"file": "MORGAN B.psd", "lines": ["MORGAN BLAKE"]},
    {"file": "sam.psd", "lines": ["SAM OKAFOR", "Personnel Elder"]},
    {"file": "SAM OKAFOR.psd", "lines": ["SAM OKAFOR"]},
    {"file": "ANA AND LUIS.psd", "lines": ["ANA & LUIS FERREIRA"]},
    {"file": "NOOR HADAD.psd", "lines": ["NOOR HADDAD"]},
]


@pytest.mark.parametrize("leader, status, first", [
    ("Avery Collins", "matched", "AVERY COLLINS.psd"),
    ("Morgan Blake", "matched", "MORGAN B.psd"),            # name read from inside the file
    ("Sam Okafor", "matched", "SAM OKAFOR.psd"),            # plain graphic before one with a role line
    ("Ana and Luis Ferreira", "matched", "ANA AND LUIS.psd"),
    ("Pastor Dana", "check", "REV DANA.psd"),              # titled graphics for "Pastor"
    ("Pat M", "check", "Pat moreno.psd"),              # first name + last initial
    ("Noor Hadad", "check", "NOOR HADAD.psd"),     # near misspelling
    ("Lindqvist family", "missing", None),
])
def test_matching(leader, status, first):
    result = l3_library.match(LIBRARY, leader)
    assert result["status"] == status
    assert (result["candidates"] or [None])[0] == first


def test_dana_solo_offers_both_danas():
    assert set(l3_library.match(LIBRARY, "Dana solo")["candidates"]) == {"REV DANA.psd", "DANA PRICE.psd"}


@pytest.mark.parametrize("leader, text", [
    ("Lindqvist family", "The LINDQVIST FAMILY"),
    ("Theo and Mara Hale", "THEO & MARA HALE"),
    ("Pastor Dana Reyes", "Pastor DANA REYES"),
    ("Ludwig von Stein", "LUDWIG von STEIN"),
])
def test_suggested_text_follows_the_library_style(leader, text):
    assert l3_library.suggest_text(leader) == text


def write_png(path, lines=None):
    info = PngImagePlugin.PngInfo()
    if lines:
        info.add_text(l3_library.PNG_TEXT_KEY, json.dumps(lines))
    Image.new("RGBA", (64, 36), (0, 0, 0, 255)).save(path, pnginfo=info)


def make_library(folder, monkeypatch, calls=None):
    """Two 'PSDs' (text supplied by a stub), an exported PNG twin, and a generated PNG."""
    texts = {"JO.psd": ["JO NAKAMURA"], "LEE HARMON.psd": ["LEE HARMON"]}
    for name in texts:
        (folder / name).write_bytes(b"8BPS stub")
    write_png(folder / "JO.png")                       # export next to its PSD: listed once
    (folder / "generated").mkdir()
    write_png(folder / "generated" / "The LINDQVIST FAMILY.png", ["The LINDQVIST FAMILY"])
    (folder / ".hidden").mkdir()
    write_png(folder / ".hidden" / "skip.png")

    def fake_lines(path):
        if calls is not None:
            calls.append(path.name)
        return texts[path.name]

    monkeypatch.setattr(l3_library, "_psd_lines", fake_lines)


def test_index_reads_text_and_caches_it(tmp_path, monkeypatch):
    library, calls = tmp_path / "l3", []
    library.mkdir()
    make_library(library, monkeypatch, calls)
    cache = tmp_path / "index.json"

    entries = l3_library.build_index(library, cache)
    assert [(e["file"], e["text"], e["generated"]) for e in entries] == [
        ("generated/The LINDQVIST FAMILY.png", "The LINDQVIST FAMILY", True),
        ("JO.psd", "JO NAKAMURA", False),
        ("LEE HARMON.psd", "LEE HARMON", False),
    ]
    assert sorted(calls) == ["JO.psd", "LEE HARMON.psd"]

    calls.clear()
    l3_library.build_index(library, cache)
    assert calls == []  # unchanged files come from the cache
    os.utime(library / "JO.psd", ns=(1, 1))
    l3_library.build_index(library, cache)
    assert calls == ["JO.psd"]


def test_credentials_are_kept_private(isolated_config):
    app_config.save_pco_credentials("abc123def456ghi789jk", "s3cret-value-0123456789")
    path = app_config.credentials_path()
    if sys.platform != "win32":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert app_config.load_pco_credentials() == ("abc123def456ghi789jk", "s3cret-value-0123456789")
    assert "s3cret" not in json.dumps(app_config.load_config())
    app_config.clear_pco_credentials()
    assert app_config.load_pco_credentials() is None


@pytest.fixture
def service_setup(server_port, tmp_path, monkeypatch):
    library = tmp_path / "l3"
    library.mkdir()
    make_library(library, monkeypatch)
    app_config.update_config({"settings": {"libraryDir": str(library), "groups": "Choir"}})
    app_config.save_pco_credentials("abc123def456ghi789jk", "s3cret-value-0123456789")
    items = {
        "data": [item(1, "Welcome", "a"), item(2, "Reading", "b"), item(3, "Anthem", "c"),
                 item(4, "Prayer", "d"), item(5, "Invitations", "e")],
        "included": [note("a", "Leader", "Jo Nakamura"), note("b", "Leader", "Lee Harmon"),
                     note("c", "Leader", "Choir"), note("d", "Leader", "Lindqvist Family"),
                     note("e", "Leader", "Newcomer Person")],
    }
    monkeypatch.setattr(pco, "find_service_type", lambda client, wanted: {"id": "1", "name": "Sunday"})
    monkeypatch.setattr(pco, "find_plan", lambda client, st, date: {"id": "9", "attributes": {"sort_date": "2026-12-06T10:00:00Z", "title": "Advent 2"}})
    monkeypatch.setattr(pco, "plan_items", lambda client, st, plan: items)
    return server_port, library


def test_service_lists_leaders_with_their_graphics(service_setup):
    port, library = service_setup
    status, data = request(port, "/api/service", {"date": "2026-12-06"})
    assert status == 200, data
    assert data["plan"]["date"] == "2026-12-06" and data["plan"]["title"] == "Advent 2"
    assert data["groups"] == ["Choir"]
    rows = {row["leader"]: row for row in data["leaders"]}
    assert list(rows) == ["Jo Nakamura", "Lee Harmon", "Lindqvist Family", "Newcomer Person"]
    assert rows["Jo Nakamura"]["status"] == "matched"
    assert rows["Jo Nakamura"]["file"]["file"] == "JO.psd"
    assert rows["Lindqvist Family"]["status"] == "matched"     # the generated PNG
    assert rows["Newcomer Person"]["status"] == "missing"
    assert rows["Newcomer Person"]["suggestion"] == "NEWCOMER PERSON"

    # Remember choices: a different graphic for Lee, and skip the newcomer.
    assert request(port, "/api/leader-choice", {"key": "lee harmon", "file": "JO.psd"})[0] == 200
    assert request(port, "/api/leader-choice", {"key": "newcomer person", "skip": True})[0] == 200
    assert request(port, "/api/leader-choice", {"key": "x", "file": "../../etc/passwd"})[0] == 400
    rows = {row["leader"]: row for row in request(port, "/api/service", {})[1]["leaders"]}
    assert (rows["Lee Harmon"]["status"], rows["Lee Harmon"]["file"]["file"]) == ("chosen", "JO.psd")
    assert rows["Newcomer Person"]["status"] == "skipped"


def test_service_reports_where_the_time_went(service_setup):
    port, _ = service_setup
    first = request(port, "/api/service", {})[1]["timings"]
    assert first[0].startswith("Library: ") and "read again" in first[0]
    assert first[1].startswith("Planning Center: ")
    assert first[-1].startswith("Total: ")
    # The second load reads every graphic from the cache.
    assert "all from the cache" in request(port, "/api/service", {})[1]["timings"][0]


def test_client_counts_requests_and_the_slowest(monkeypatch):
    class Reply:
        def __enter__(self):
            return io.BytesIO(b'{"data": []}')

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(pco.urllib.request, "urlopen", lambda request, timeout: Reply())
    client = pco.Client("id", "secret")
    client.get(f"{pco.API}/service_types")
    client.get(f"{pco.API}/service_types")
    assert client.requests == 2
    assert client.slowest >= 0


def test_service_needs_credentials(server_port):
    status, data = request(server_port, "/api/service", {})
    assert status == 400 and "Planning Center" in data["error"]


def test_credentials_are_tested_before_saving(server_port, monkeypatch):
    monkeypatch.setattr(pco, "service_types", lambda client: (_ for _ in ()).throw(pco.PCOError("refused")))
    status, data = request(server_port, "/api/pco/credentials", {"appId": "a" * 20, "secret": "b" * 20})
    assert status == 400 and data["error"] == "refused"
    assert app_config.load_pco_credentials() is None

    monkeypatch.setattr(pco, "service_types", lambda client: [{"id": "1", "name": "Sunday Worship"}])
    status, data = request(server_port, "/api/pco/credentials", {"appId": "a" * 20, "secret": "b" * 20})
    assert status == 200 and data == {"configured": True, "serviceTypes": [{"id": "1", "name": "Sunday Worship"}]}
    status, data = request(server_port, "/api/pco/status", {})
    assert data == {"configured": True}
    assert "b" * 20 not in json.dumps(data)


def test_create_draws_saves_indexes_and_remembers(service_setup, monkeypatch, tmp_path):
    import lower_third
    from test_lower_third import FONT, template

    if not FONT.is_file():
        pytest.skip("needs the DejaVu Sans font")
    port, library = service_setup
    (tmp_path / "font.otf").write_bytes(b"x")
    (library / "JO.psd").touch()
    app_config.update_config({"settings": {"fontPath": str(tmp_path / "font.otf"), "templatePath": "JO.psd"}})
    monkeypatch.setattr(lower_third, "load_template", lambda psd, font: template())

    status, data = request(port, "/api/l3/preview", {"lines": ["NEWCOMER PERSON"]})
    assert status == 200 and data["dataUrl"].startswith("data:image/png;base64,")

    status, data = request(port, "/api/l3/create", {"lines": ["NEWCOMER PERSON"], "key": "newcomer person"})
    assert status == 200, data
    assert data["entry"]["file"] == "generated/NEWCOMER PERSON.png"
    with Image.open(library / "generated" / "NEWCOMER PERSON.png") as image:
        assert image.size == (1920, 1080)
        assert json.loads(image.text[l3_library.PNG_TEXT_KEY]) == ["NEWCOMER PERSON"]
    rows = {row["leader"]: row for row in request(port, "/api/service", {})[1]["leaders"]}
    assert rows["Newcomer Person"]["status"] == "chosen"

    # An earlier PNG is not replaced.
    _, again = request(port, "/api/l3/create", {"lines": ["NEWCOMER PERSON"]})
    assert again["entry"]["file"] == "generated/NEWCOMER PERSON (2).png"


@pytest.mark.parametrize("path", ["/api/service", "/api/library", "/api/leader-choice", "/api/l3/create", "/api/pco/credentials"])
def test_service_endpoints_are_protected(server_port, path):
    import http.client

    connection = http.client.HTTPConnection("127.0.0.1", server_port, timeout=10)
    connection.request("POST", path, body=b"{}", headers={"Content-Type": "text/plain"})
    response = connection.getresponse()
    response.read()
    assert response.status == 403


def test_default_template_prefers_a_typical_line_gap(monkeypatch):
    import lower_third
    from types import SimpleNamespace

    gaps = {"/l/A.psd": 2, "/l/B.psd": 9}
    monkeypatch.setattr(lower_third, "load_template", lambda path, font: SimpleNamespace(line_gap=gaps[str(path)]))
    entries = [{"file": "A.psd", "path": "/l/A.psd", "lines": ["AVERY"], "generated": False},
               {"file": "B.psd", "path": "/l/B.psd", "lines": ["LEE"], "generated": False}]
    assert str(l3_library.default_template(entries, "font.otf")) == "/l/B.psd"
    gaps["/l/B.psd"] = 30
    assert str(l3_library.default_template(entries, "font.otf")) == "/l/A.psd"  # none typical: first usable


# ------------------------------------------------------- several service types

def plan(plan_id, sort_date):
    return {"id": plan_id, "attributes": {"sort_date": sort_date, "title": f"Plan {plan_id}"}}


TYPES = [{"id": "1", "name": "Sunday 9:00"}, {"id": "2", "name": "Sunday 11:00"}, {"id": "3", "name": "Wednesday"}]


def test_leaders_from_several_plans_are_listed_once_in_order():
    early = {"data": [item(1, "Welcome", "a"), item(2, "Reading", "b")],
             "included": [note("a", "Leader", "Jo Nakamura"), note("b", "Leader", "Lee Harmon")]}
    late = {"data": [item(1, "Welcome", "c"), item(2, "Anthem", "d")],
            "included": [note("c", "Leader", "Robin Hale"), note("d", "Leader", "Jo Nakamura")]}
    found = pco.leaders_from_plans([early, late])
    assert [row["leader"] for row in found["leaders"]] == ["Jo Nakamura", "Lee Harmon", "Robin Hale"]
    assert found["leaders"][0]["items"] == ["Welcome", "Anthem"]


def test_all_types_on_a_date_collects_each_types_plans_in_time_order(monkeypatch):
    on_date = {"1": [plan("p9", "2026-12-06T09:00:00Z")], "2": [plan("p11", "2026-12-06T11:00:00Z")], "3": []}
    monkeypatch.setattr(pco, "plans_on", lambda client, type_id, date: on_date[type_id])
    pairs = pco.find_plans_all_types(None, list(reversed(TYPES)), dt.date(2026, 12, 6))
    assert [(t["name"], p["id"]) for t, p in pairs] == [("Sunday 9:00", "p9"), ("Sunday 11:00", "p11")]


def test_all_types_without_a_date_uses_the_next_date_with_any_plan(monkeypatch):
    upcoming = {"1": plan("p9", "2026-12-13T09:00:00Z"), "2": plan("p11", "2026-12-13T11:00:00Z"),
                "3": plan("wed", "2026-12-09T19:00:00Z")}
    monkeypatch.setattr(pco, "next_plan", lambda client, type_id: upcoming[type_id])
    pairs = pco.find_plans_all_types(None, TYPES, None)
    assert [p["id"] for _, p in pairs] == ["wed"]


def test_all_types_with_no_plan_says_so(monkeypatch):
    monkeypatch.setattr(pco, "plans_on", lambda client, type_id, date: [])
    with pytest.raises(pco.PCOError, match="any service type"):
        pco.find_plans_all_types(None, TYPES, dt.date(2026, 12, 6))


def test_service_can_load_every_service_type_at_once(service_setup, monkeypatch):
    port, _ = service_setup
    monkeypatch.setattr(pco, "service_types", lambda client: TYPES)
    monkeypatch.setattr(pco, "plans_on", lambda client, type_id, date: {
        "1": [plan("p9", "2026-12-06T09:00:00Z")], "2": [plan("p11", "2026-12-06T11:00:00Z")], "3": []}[type_id])
    plan_items = {
        "p9": {"data": [item(1, "Welcome", "a")], "included": [note("a", "Leader", "Jo Nakamura")]},
        "p11": {"data": [item(1, "Welcome", "b"), item(2, "Message", "c")],
                "included": [note("b", "Leader", "Jo Nakamura"), note("c", "Leader", "Lee Harmon")]},
    }
    monkeypatch.setattr(pco, "plan_items", lambda client, type_id, plan_id: plan_items[plan_id])

    status, data = request(port, "/api/service", {"date": "2026-12-06", "serviceType": "*"})
    assert status == 200, data
    assert [row["leader"] for row in data["leaders"]] == ["Jo Nakamura", "Lee Harmon"]
    assert [p["serviceType"] for p in data["plans"]] == ["Sunday 9:00", "Sunday 11:00"]
    assert data["plan"]["serviceType"] == "Sunday 9:00 + Sunday 11:00"
    assert app_config.load_config()["settings"]["pcoServiceType"] == "*"  # remembered for next time


def test_service_uses_the_service_type_the_page_picked(service_setup, monkeypatch):
    port, _ = service_setup
    asked = []
    monkeypatch.setattr(pco, "find_service_type", lambda client, wanted: asked.append(wanted) or {"id": "2", "name": wanted})
    status, data = request(port, "/api/service", {"serviceType": "Sunday 11:00"})
    assert status == 200, data
    assert asked == ["Sunday 11:00"]
    assert data["plan"]["serviceType"] == "Sunday 11:00"
    assert app_config.load_config()["settings"]["pcoServiceType"] == "Sunday 11:00"
