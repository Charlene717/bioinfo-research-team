#!/usr/bin/env python3
"""Lock the current numerical results as a baseline before refactoring.

Copies every results/tables/*.tsv (or the files given) to tests/baseline/tables/
and records a manifest. tests/test_baseline.py then fails if a later run changes
any number beyond a tight tolerance, so a refactor that silently changes results
is caught. Re-lock only on purpose, with a reason recorded in the decision log.

Usage:
  python tools/lock_baseline.py                 # lock all results/tables/*.tsv
  python tools/lock_baseline.py results/tables/aim1_de.tsv ...
  python tools/lock_baseline.py --force          # replace an existing baseline
"""
import argparse
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "tests" / "baseline" / "tables"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--reason", default="")
    a = ap.parse_args(argv)
    files = [Path(f) for f in a.files] or sorted((ROOT / "results" / "tables").glob("*.tsv"))
    if not files:
        sys.exit("no results/tables/*.tsv to lock yet")
    if DEST.exists() and any(DEST.iterdir()) and not a.force:
        sys.exit(f"{DEST.relative_to(ROOT)} already holds a baseline; use --force (and record why) to replace it")
    if a.force and DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True, exist_ok=True)
    manifest = {"locked": dt.datetime.now().isoformat(timespec="seconds"), "reason": a.reason, "files": {}}
    try:
        manifest["git_commit"] = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                                                text=True).stdout.strip()
    except FileNotFoundError:
        pass
    for f in files:
        f = f if f.is_absolute() else ROOT / f
        shutil.copy2(f, DEST / f.name)
        manifest["files"][f.name] = {"source": str(f.relative_to(ROOT)),
                                     "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
    (DEST.parent / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"locked {len(files)} table(s) in {DEST.relative_to(ROOT)}; commit tests/baseline/")


if __name__ == "__main__":
    main()
