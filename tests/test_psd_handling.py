from pathlib import Path

import pytest

from src.atem_graphics import flatten_psd_to_png


def test_flatten_psd_to_png_reports_unreadable_psd(tmp_path: Path) -> None:
    bad_psd = tmp_path / "bad.psd"
    bad_psd.write_bytes(b"not a real psd")

    with pytest.raises(ValueError, match="Unable to parse PSD"):
        flatten_psd_to_png(bad_psd)
