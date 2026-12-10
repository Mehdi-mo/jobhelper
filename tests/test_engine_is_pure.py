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
    """In a fresh process. Checking sys.modules in THIS process would only
    prove that no earlier test imported the client - which is about the test
    run, not about the engine."""
    code = (
        "import sys\n"
        "import jobhelper.engine\n"
        "assert 'jobhelper.model_client' not in sys.modules, 'engine pulled in the client'\n"
        "assert 'requests' not in sys.modules, 'engine pulled in requests'\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr


def test_the_engine_reads_no_environment_variable_on_import():
    code = (
        "import os\n"
        "real = os.environ.get\n"
        "def watched(name, default=None):\n"
        "    assert not name.startswith(('LLM_', 'GMAIL_', 'ANTHROPIC_')), name\n"
        "    return real(name, default)\n"
        "os.environ.get = watched\n"
        "import jobhelper.engine\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr
