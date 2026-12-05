import sys
import threading
from pathlib import Path

import pytest

# ui.py imports its sibling modules by bare name (``from atem_graphics import ...``),
# so the src folder has to be importable the same way when tests run.
SRC = str(Path(__file__).resolve().parent.parent / "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)


@pytest.fixture
def server_port():
    """Run the local UI server on a free port for the duration of a test."""
    import ui

    server, _ = ui._create_ui_server(0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield port
    server.shutdown()
    server.server_close()
    thread.join(timeout=2)


@pytest.fixture(autouse=True)
def isolated_config(tmp_path, monkeypatch):
    """Keep saved switchers/settings written by tests out of the real user config."""
    config_dir = tmp_path / "config"
    monkeypatch.setenv("ATEM_CG_CONFIG_DIR", str(config_dir))
    return config_dir
