"""Shared helpers for the data scripts analysis/01-09 (numpy / pandas / pyyaml only).

Every script: `python analysis/NN_name.py [--force]` from the project root.
Logs go to stdout and to results/logs/<script>.script.log (appended).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import logging
import os
import re
import resource
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
TABLES = RESULTS / "tables"
OBJECTS = RESULTS / "objects"
LOGS = RESULTS / "logs"
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REFERENCE = ROOT / "data" / "reference"


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_config() -> dict:
    import yaml

    path = ROOT / "config" / "config.yaml"
    if not path.exists():
        sys.exit(f"ERROR: {path} not found; run from the project root")
    with open(path) as fh:
        return yaml.safe_load(fh)


def ensure_dirs() -> None:
    for d in (TABLES, OBJECTS, LOGS, RESULTS / "summary", RESULTS / "diagnostics", PROCESSED, REFERENCE):
        d.mkdir(parents=True, exist_ok=True)


def setup_log(script_file: str) -> logging.Logger:
    ensure_dirs()
    name = Path(script_file).stem
    log = logging.getLogger(name)
    if log.handlers:
        return log
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    fh = logging.FileHandler(LOGS / f"{name}.script.log", mode="a")
    fh.setFormatter(fmt)
    log.addHandler(sh)
    log.addHandler(fh)
    log.info("=== %s started (UTC %s), cwd=%s ===", name, utcnow(), os.getcwd())
    return log


def die(log: logging.Logger, msg: str, code: int = 1) -> None:
    log.error("FATAL: %s", msg)
    for h in log.handlers:
        h.flush()
    sys.exit(code)


def require_root() -> None:
    if Path.cwd().resolve() != ROOT:
        sys.exit(f"ERROR: run from the project root ({ROOT}); current directory is {Path.cwd()}")


def peak_rss_gb() -> float:
    kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # Linux: KiB
    return kb / 1024 / 1024


def sha256_file(path: Path, chunk: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def slug(text: str) -> str:
    """'Stromal cells' -> 'Stromal_cells'; '+' kept readable as 'plus'."""
    t = str(text).replace("+", "plus").replace("/", "_")
    t = re.sub(r"[^0-9A-Za-z]+", "_", t).strip("_")
    return t


def md_table(df, floatfmt: str = "{:.4g}") -> str:
    """Minimal GitHub-markdown table (no tabulate dependency)."""
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, row in df.iterrows():
        cells = []
        for v in row.tolist():
            if isinstance(v, float):
                cells.append("NA" if v != v else floatfmt.format(v))
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def manifest_lookup() -> dict:
    """{relative path under data/raw: sha256} from data/raw/MANIFEST.sha256 (empty if absent)."""
    out = {}
    man = RAW / "MANIFEST.sha256"
    if man.exists():
        for line in man.read_text().splitlines():
            parts = line.split(None, 1)
            if len(parts) == 2:
                out[parts[1].lstrip("*").strip()] = parts[0]
    return out
