"""Shared fixtures: trap data are generated on demand into tests/traps/ (seeded, under 200 KB).

This file also implements the **trap gate** of `docs/study-plan.md` §11 task 10 / §9 risk 9: the test
run writes `results/logs/trap_status.tsv` with one row per trap, and the scorecard generators refuse to
write any verdict unless every trap named in `config: tests.required_connected_traps` is `PASSED`
there. A trap whose tests were not executed in this run is written as `NOT_RUN`, so a partial test run
can never leave a stale `PASSED` behind.
"""
import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
TRAPS = ROOT / "tests" / "traps"
_CFG = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
STATUS_FILE = ROOT / str(_CFG["tests"]["trap_status_file"])      # frozen key (amendment 2)

# which trap each trap test exercises (tests/test_traps.py)
TRAP_BY_TEST = {
    "test_de_known_truth": "de",
    "test_sample_misalignment": "de",
    "test_pseudoreplication": "de_from_cells",
    "test_denominator": "proportions",
    "test_id_roundtrip": "roundtrip",
    # plan §11 task 10 count-model trap, implemented as unit tests (amendment 2, D12)
    "test_count_model_falls_back_to_mantel_haenszel_when_all_normals_are_zero": "count_model",
    "test_count_model_drops_zero_in_both_pairs": "count_model",
}
_OUTCOMES: dict[str, list[tuple[str, str]]] = {}


# the trap commands in tests/trap_targets.toml call "${PYTHON:-python}", so that the subprocess uses
# exactly the interpreter running the tests (and therefore the project environment).
os.environ.setdefault("PYTHON", sys.executable)


@pytest.fixture(scope="session")
def traps():
    if not (TRAPS / "de_known_truth" / "truth.json").exists():
        subprocess.run([sys.executable, str(ROOT / "tools" / "make_trap_data.py"), "--out", str(TRAPS)], check=True)
    return TRAPS


def pytest_runtest_logreport(report):
    name = report.nodeid.split("::")[-1].split("[")[0]
    trap = TRAP_BY_TEST.get(name)
    if trap is None:
        return
    if report.when == "setup" and report.outcome == "skipped":
        _OUTCOMES.setdefault(trap, []).append((name, "SKIPPED"))
    elif report.when == "call":
        _OUTCOMES.setdefault(trap, []).append((name, report.outcome.upper()))


def pytest_sessionfinish(session, exitstatus):
    """Write the trap-status file the scorecard scripts read (never from inside an analysis script).

    Each row carries the run's exit status and the SHA-256 of the code named by
    `config: tests.trap_gate_hashed_files`; the gate requires exit 0 and a matching hash (amendment 2, M-6).
    """
    sys.path.insert(0, str(ROOT / "analysis"))
    from lib.aim import code_sha256

    sha = code_sha256(_CFG, root=ROOT)
    rows = []
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for trap in sorted(set(TRAP_BY_TEST.values())):
        seen = _OUTCOMES.get(trap, [])
        expected = [t for t, tr in TRAP_BY_TEST.items() if tr == trap]
        got = {t for t, _ in seen}
        if set(expected) - got:
            status = "NOT_RUN"
        elif any(o == "FAILED" for _, o in seen):
            status = "FAILED"
        elif any(o == "SKIPPED" for _, o in seen):
            status = "SKIPPED"
        elif all(o == "PASSED" for _, o in seen):
            status = "PASSED"
        else:
            status = "UNKNOWN"
        rows.append((trap, status, ";".join(f"{t}={o}" for t, o in seen) or "none", stamp,
                     str(int(exitstatus)), sha))
    STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATUS_FILE, "w", encoding="utf-8") as fh:
        fh.write("trap\tstatus\ttests\ttimestamp_utc\tpytest_exitstatus\tcode_sha256\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
