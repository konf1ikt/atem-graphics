"""The build shown next to the app's name, e.g. "2026-12-27 · 2835e10".

It is the date and short hash of the commit the app was made from, so nobody
has to remember to change it; a "+" at the end means there were uncommitted
changes. From source, git is asked at start-up. A packaged app has no git
repository, so the build scripts run this file first to write _build_stamp.py,
which PyInstaller then bundles.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAMP = Path(__file__).resolve().with_name('_build_stamp.py')
UNKNOWN = 'unknown build'


def _git(*args: str) -> str:
    completed = subprocess.run(
        ['git', *args], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=3, check=True,
    )
    return completed.stdout.strip()


def from_git() -> str:
    if not (ROOT / '.git').exists():
        return UNKNOWN  # a source download, maybe inside some other repository
    try:
        label = _git('log', '-1', '--format=%cs · %h', '--abbrev=7')
        changed = _git('status', '--porcelain', '--untracked-files=no')
    except (OSError, subprocess.SubprocessError):
        return UNKNOWN
    return f'{label}+' if changed else label


def build_label() -> str:
    if getattr(sys, 'frozen', False):
        try:
            from _build_stamp import BUILD
        except ImportError:
            return UNKNOWN
        return BUILD
    # Not the stamp: one left over from an earlier package build would be old.
    return from_git()


if __name__ == '__main__':
    STAMP.write_text(f'BUILD = {ascii(from_git())}\n', encoding='utf-8')
    print('Build stamp:', ascii(from_git()))
