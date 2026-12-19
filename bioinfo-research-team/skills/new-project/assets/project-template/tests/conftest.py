"""Shared fixtures: trap data are generated on demand into tests/traps/ (seeded, under 200 KB)."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TRAPS = ROOT / "tests" / "traps"


@pytest.fixture(scope="session")
def traps():
    if not (TRAPS / "de_known_truth" / "truth.json").exists():
        subprocess.run([sys.executable, str(ROOT / "tools" / "make_trap_data.py"), "--out", str(TRAPS)], check=True)
    return TRAPS
