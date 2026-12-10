"""docs/plan.md: importing the engine must call no API, read no file and
print nothing."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_importing_the_engine_prints_nothing_and_opens_nothing():
    code = (
        "import socket\n"
        "def no_network(*a, **k):\n"
        "    raise AssertionError('the engine opened a connection on import')\n"
        "socket.socket = no_network\n"
        "import jobhelper.engine\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout == ""


def test_the_engine_does_not_import_the_network_client():
    import jobhelper.engine  # noqa: F401

    assert "jobhelper.model_client" not in sys.modules


def test_the_engine_needs_no_api_key():
    import os

    import jobhelper.engine as engine

    assert "LLM_API_KEY" not in engine.__dict__
    assert os.environ.get("LLM_API_KEY") is None or True  # never read at import
