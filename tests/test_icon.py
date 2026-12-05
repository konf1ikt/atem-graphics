"""App icon: the generated files, the routes that serve them, and where it is used."""

import http.client
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

import ui

REPO_ROOT = Path(__file__).resolve().parent.parent
ICON_DIR = REPO_ROOT / "assets" / "icon"
ICO_SIZES = {(size, size) for size in (16, 24, 32, 48, 64, 128, 256)}


def load_make_icon():
    spec = importlib.util.spec_from_file_location("make_icon", REPO_ROOT / "scripts" / "make_icon.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def get(port, path):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    connection.request("GET", path)
    response = connection.getresponse()
    result = (response.status, response.getheader("Content-Type"), response.read())
    connection.close()
    return result


# --- the files themselves ----------------------------------------------------


@pytest.mark.parametrize("name, size", [("atem-graphics.png", 256), ("atem-graphics-512.png", 512)])
def test_png_icons_are_square_with_rounded_transparent_corners(name, size):
    with Image.open(ICON_DIR / name) as icon:
        assert icon.size == (size, size)
        assert icon.mode == "RGBA"
        assert icon.getpixel((0, 0))[3] == 0  # rounded corner is see-through
        assert icon.getpixel((size // 2, size // 2))[3] == 255  # tile itself is solid


def test_ico_contains_every_standard_size():
    with Image.open(ICON_DIR / "atem-graphics.ico") as icon:
        assert set(icon.ico.sizes()) == ICO_SIZES


def test_generator_rebuilds_all_icon_files(tmp_path, monkeypatch):
    make_icon = load_make_icon()
    monkeypatch.setattr(make_icon, "OUT_DIR", tmp_path)

    make_icon.main()

    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "atem-graphics-512.png",
        "atem-graphics.ico",
        "atem-graphics.png",
    ]
    with Image.open(tmp_path / "atem-graphics.ico") as icon:
        assert set(icon.ico.sizes()) == ICO_SIZES


# --- web UI ------------------------------------------------------------------


@pytest.mark.parametrize(
    "route, file_name, content_type",
    [
        ("/favicon.png", "atem-graphics.png", "image/png"),
        ("/favicon.ico", "atem-graphics.ico", "image/x-icon"),
    ],
)
def test_favicon_routes_serve_the_icon_files(server_port, route, file_name, content_type):
    status, served_type, body = get(server_port, route)

    assert status == 200
    assert served_type == content_type
    assert body == (ICON_DIR / file_name).read_bytes()


def test_page_links_the_favicon(server_port):
    status, _, body = get(server_port, "/")

    assert status == 200
    assert b'rel="icon"' in body
    assert b'href="/favicon.png"' in body


def test_missing_icon_file_is_a_404_not_a_crash(server_port, monkeypatch, tmp_path):
    monkeypatch.setattr(ui, "resource_path", lambda relative: tmp_path / relative)

    status, _, _ = get(server_port, "/favicon.png")

    assert status == 404


# --- desktop window and bundled-app paths ------------------------------------


@pytest.mark.parametrize("platform, expected_name", [("win32", "atem-graphics.ico"), ("linux", "atem-graphics.png")])
def test_window_icon_uses_the_right_format_per_platform(monkeypatch, platform, expected_name):
    monkeypatch.setattr(sys, "platform", platform)

    path = ui.window_icon_path()

    assert path is not None
    assert Path(path).name == expected_name
    assert Path(path).is_file()


def test_window_icon_is_none_when_the_file_is_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(ui, "resource_path", lambda relative: tmp_path / relative)

    assert ui.window_icon_path() is None


def test_resource_path_points_into_the_checkout():
    assert ui.resource_path("assets/icon") == ICON_DIR


def test_resource_path_points_into_the_frozen_app_bundle(monkeypatch, tmp_path):
    # PyInstaller unpacks bundled data next to this folder and records it as sys._MEIPASS.
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)

    assert ui.resource_path("assets/icon/atem-graphics.ico") == tmp_path / "assets" / "icon" / "atem-graphics.ico"


def test_windows_build_embeds_and_bundles_the_icon():
    build_script = (REPO_ROOT / "build-windows.bat").read_text()

    assert "--icon assets\\icon\\atem-graphics.ico" in build_script
    assert '--add-data "assets\\icon;assets\\icon"' in build_script


# --- Linux menu entry ----------------------------------------------------------


@pytest.mark.skipif(os.name != "posix", reason="shell installer")
def test_linux_menu_entry_installs_and_removes(tmp_path):
    installer = REPO_ROOT / "scripts" / "install-linux-menu.sh"
    env = {**os.environ, "XDG_DATA_HOME": str(tmp_path)}

    subprocess.run(["bash", str(installer)], check=True, env=env, capture_output=True)

    entry = (tmp_path / "applications" / "atem-graphics.desktop").read_text()
    assert f'Exec="{REPO_ROOT}/run.sh" desktop' in entry
    assert "Icon=atem-graphics" in entry
    for size in ("256x256", "512x512"):
        assert (tmp_path / "icons" / "hicolor" / size / "apps" / "atem-graphics.png").is_file()

    subprocess.run(["bash", str(installer), "--remove"], check=True, env=env, capture_output=True)

    assert not (tmp_path / "applications" / "atem-graphics.desktop").exists()
    assert not (tmp_path / "icons" / "hicolor" / "256x256" / "apps" / "atem-graphics.png").exists()
