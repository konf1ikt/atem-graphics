"""The build label: from git when running from source, from the stamp when packaged."""

import http.client
import subprocess
import sys
from types import SimpleNamespace

import build_info


def repository(tmp_path, monkeypatch):
    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       cwd=tmp_path, check=True, capture_output=True)

    git("init")
    (tmp_path / "a.txt").write_text("one")
    git("add", "a.txt")
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-03-04T12:00:00+0000")
    git("commit", "-m", "first")
    monkeypatch.setattr(build_info, "ROOT", tmp_path)


def test_label_is_the_commit_date_and_hash(tmp_path, monkeypatch):
    repository(tmp_path, monkeypatch)
    label = build_info.from_git()
    date, commit = label.split(" · ")
    assert date == "2026-03-04" and len(commit) == 7

    (tmp_path / "untracked.txt").write_text("not part of the app")
    assert build_info.from_git() == label
    (tmp_path / "a.txt").write_text("two")
    assert build_info.from_git() == label + "+"


def test_without_a_repository_or_git_the_app_still_starts(tmp_path, monkeypatch):
    monkeypatch.setattr(build_info, "ROOT", tmp_path)
    assert build_info.from_git() == build_info.UNKNOWN
    (tmp_path / ".git").mkdir()
    monkeypatch.setenv("PATH", "")
    assert build_info.from_git() == build_info.UNKNOWN


def test_a_packaged_app_uses_its_stamp(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setitem(sys.modules, "_build_stamp", SimpleNamespace(BUILD="2026-01-02 · abcdef0"))
    assert build_info.build_label() == "2026-01-02 · abcdef0"


def test_the_page_shows_it(server_port):
    import ui

    connection = http.client.HTTPConnection("127.0.0.1", server_port, timeout=10)
    connection.request("GET", "/")
    page = connection.getresponse().read().decode("utf-8")
    connection.close()
    assert f">{ui.UI_BUILD}</small>" in page
