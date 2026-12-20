#!/usr/bin/env python
"""08 - Record the exact software environment: results/logs/pip-freeze.txt and environment-versions.json.

Run from the project root:  python analysis/08_env_record.py
Uses importlib.metadata (same content as `pip freeze`, also works for conda-installed packages) plus the
git commit. Overwrites its own two output files each time (they describe the current run).
"""
from __future__ import annotations

import json
import platform
import subprocess
import sys
from importlib import metadata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import LOGS, ROOT, require_root, setup_log, utcnow  # noqa: E402

KEY = ["numpy", "pandas", "scipy", "anndata", "scanpy", "statsmodels", "PyYAML", "pydeseq2", "gseapy",
       "leidenalg", "scikit-learn", "matplotlib", "h5py", "pytest"]


def git(*args) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "NA"


def main() -> None:
    require_root()
    log = setup_log(__file__)
    dists = sorted({(d.metadata["Name"] or "").strip(): d.version for d in metadata.distributions()
                    if d.metadata["Name"]}.items(), key=lambda kv: kv[0].lower())
    (LOGS / "pip-freeze.txt").write_text("\n".join(f"{n}=={v}" for n, v in dists) + "\n")
    have = {n.lower(): v for n, v in dists}
    info = {"recorded_utc": utcnow(), "python": sys.version, "platform": platform.platform(),
            "key_packages": {k: have.get(k.lower(), "NOT INSTALLED") for k in KEY},
            "git_commit": git("rev-parse", "HEAD"), "git_describe": git("describe", "--tags", "--always", "--dirty")}
    (LOGS / "environment-versions.json").write_text(json.dumps(info, indent=2) + "\n")
    log.info("recorded %d packages; key versions: %s", len(dists), info["key_packages"])
    log.info("08_env_record finished. Next: python analysis/09_data_readme.py")


if __name__ == "__main__":
    main()
