#!/usr/bin/env python
"""01 - Download the public raw files (GEO processed count matrices + author annotations) and the
NCBI gene_info reference table; record provenance; add checksums to the raw manifest.

Run from the project root:  python analysis/01_download.py [--no-manifest] [--skip-reference]

Rules implemented here (CLAUDE.md rule 1, data-engineer rules 1-6):
  * files land in data/raw/<accession>/ ; an existing file is NEVER overwritten or re-downloaded
  * download is streamed to '<name>.part' (resume-safe with HTTP Range), integrity-checked
    (size == Content-Length, gzip CRC), then renamed to its final NEW name
  * SHA-256, byte size, URL, retrieval time (UTC), HTTP Last-Modified/ETag go to
    results/logs/download_provenance.tsv
  * unless --no-manifest: runs `bash tools/raw-manifest.sh add` (== `make manifest`), makes the new
    raw files read-only, then `bash tools/raw-manifest.sh verify` (== `make verify-raw`)
  * the natural_log_TPM matrices are deliberately NOT downloaded (about 1 GB, not needed)
  * gene_info (optional control C7) failing to download is recorded and is NOT an error
"""
from __future__ import annotations

import argparse
import csv
import gzip
import os
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (RAW, REFERENCE, LOGS, ROOT, die, require_root, setup_log, sha256_file,  # noqa: E402
                        utcnow)
from lib.datasets import DATASETS, GENE_INFO, gene_info_path, raw_file  # noqa: E402

PROV = LOGS / "download_provenance.tsv"
PROV_COLS = ["role", "dataset", "accession", "file", "local_path", "url", "bytes", "sha256",
             "retrieved_utc", "tool", "http_last_modified", "http_etag", "note"]
TOOL = f"python-urllib (Python {sys.version.split()[0]})"
UA = "crc-lee2020-data-acquisition/1.0 (public worked example)"
MAX_TRIES = 6


def head(url: str, log):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return {"length": int(r.headers.get("Content-Length", -1)),
                    "last_modified": r.headers.get("Last-Modified", "NA"),
                    "etag": r.headers.get("ETag", "NA")}
    except Exception as exc:  # HEAD is advisory only
        log.warning("HEAD failed for %s (%s); continuing without expected size", url, exc)
        return {"length": -1, "last_modified": "NA", "etag": "NA"}


def stream_to_part(url: str, part: Path, expected: int, log) -> None:
    """Resume-safe streamed download into `part`."""
    for attempt in range(1, MAX_TRIES + 1):
        have = part.stat().st_size if part.exists() else 0
        if expected > 0 and have == expected:
            return
        headers = {"User-Agent": UA}
        if have > 0:
            headers["Range"] = f"bytes={have}-"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                status = r.status
                if have > 0 and status == 200:  # server ignored Range: restart cleanly
                    log.warning("server ignored Range; restarting %s", part.name)
                    have = 0
                mode = "ab" if have > 0 else "wb"
                got, last_log, t0 = have, time.time(), time.time()
                with open(part, mode) as out:
                    while True:
                        buf = r.read(1024 * 1024)
                        if not buf:
                            break
                        out.write(buf)
                        got += len(buf)
                        if time.time() - last_log > 10:
                            pct = f"{100 * got / expected:.0f}%" if expected > 0 else "?"
                            log.info("  %s: %.1f MB (%s)", part.name, got / 1e6, pct)
                            last_log = time.time()
            log.info("  %s: stream ended at %.1f MB in %.0f s", part.name, got / 1e6, time.time() - t0)
            if expected <= 0 or got == expected:
                return
            log.warning("size %d != expected %d (attempt %d/%d)", got, expected, attempt, MAX_TRIES)
        except urllib.error.HTTPError as exc:
            if exc.code == 416 and expected > 0 and have == expected:
                return
            log.warning("HTTP %s on attempt %d/%d: %s", exc.code, attempt, MAX_TRIES, exc)
        except Exception as exc:  # network reset, timeout, ...
            log.warning("download error on attempt %d/%d: %s", attempt, MAX_TRIES, exc)
        time.sleep(min(5 * attempt, 30))
    raise RuntimeError(f"could not complete {url} after {MAX_TRIES} attempts (partial file kept: {part})")


def gzip_ok(path: Path) -> bool:
    """Stream the whole gzip member(s) once; CRC/length errors raise."""
    try:
        with gzip.open(path, "rb") as fh:
            while fh.read(16 * 1024 * 1024):
                pass
        return True
    except (OSError, EOFError, zlib.error):
        return False


def fetch(url: str, dest: Path, log) -> dict | None:
    """Download url to dest unless dest exists. Returns a provenance fragment for NEW downloads."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        log.info("EXISTS (never overwritten): %s", dest.relative_to(ROOT))
        return None
    part = dest.with_name(dest.name + ".part")
    meta = head(url, log)
    log.info("downloading %s (expected %s bytes)", url, meta["length"] if meta["length"] > 0 else "unknown")
    stream_to_part(url, part, meta["length"], log)
    if dest.name.endswith(".gz") and not gzip_ok(part):
        raise RuntimeError(f"{part} is not a valid gzip stream (kept for inspection; delete it to retry)")
    if dest.exists():  # paranoia: appeared meanwhile
        raise RuntimeError(f"{dest} appeared during download; refusing to overwrite")
    os.rename(part, dest)
    return {"retrieved_utc": utcnow(), "http_last_modified": meta["last_modified"], "http_etag": meta["etag"]}


def read_prov() -> dict:
    rows = {}
    if PROV.exists():
        with open(PROV, newline="") as fh:
            for r in csv.DictReader(fh, delimiter="\t"):
                rows[r["local_path"]] = r
    return rows


def append_prov(row: dict) -> None:
    new = not PROV.exists()
    with open(PROV, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=PROV_COLS, delimiter="\t")
        if new:
            w.writeheader()
        w.writerow({c: row.get(c, "NA") for c in PROV_COLS})


def record(path: Path, role: str, dataset: str, accession: str, url: str, frag: dict | None, log) -> None:
    rel = str(path.relative_to(ROOT))
    if rel in read_prov():
        return
    size = path.stat().st_size
    digest = sha256_file(path)
    if frag is None:  # file was there before this script ran
        frag = {"retrieved_utc": "unknown (file pre-existed; mtime " +
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(path.stat().st_mtime)) + ")",
                "http_last_modified": "NA", "http_etag": "NA"}
        note = "pre-existing file adopted into provenance"
    else:
        note = ""
    append_prov({"role": role, "dataset": dataset, "accession": accession, "file": path.name,
                 "local_path": rel, "url": url, "bytes": size, "sha256": digest, "tool": TOOL,
                 "note": note, **frag})
    log.info("recorded %s  %d bytes  sha256=%s", rel, size, digest)


def add_reference_manifest(path: Path, digest: str, log) -> None:
    man = REFERENCE / "MANIFEST.sha256"
    line = f"{digest}  {path.name}"
    existing = man.read_text().splitlines() if man.exists() else []
    if any(l.endswith("  " + path.name) for l in existing):
        return
    with open(man, "a") as fh:
        fh.write(line + "\n")
    log.info("added %s to %s", path.name, man.relative_to(ROOT))


def make_readonly(root: Path, log) -> int:
    n = 0
    for p in root.rglob("*"):
        if p.is_file() and not p.name.startswith(("MANIFEST", "README")) and p.suffix != ".part":
            mode = p.stat().st_mode
            if mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
                os.chmod(p, mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
                n += 1
    log.info("made %d file(s) under %s read-only", n, root.relative_to(ROOT))
    return n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-manifest", action="store_true", help="skip manifest add / chmod / verify")
    ap.add_argument("--skip-reference", action="store_true", help="do not fetch Homo_sapiens.gene_info.gz")
    ap.add_argument("--force", action="store_true",
                    help="accepted for uniformity; raw files are never overwritten, so it has no effect")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    RAW.mkdir(parents=True, exist_ok=True)

    # ---- raw GEO files -------------------------------------------------------------------
    for cohort, d in DATASETS.items():
        for kind in ("counts", "annotation"):
            url = d["base_url"] + d[kind]
            dest = raw_file(cohort, kind)
            try:
                frag = fetch(url, dest, log)
            except Exception as exc:
                die(log, f"download of {url} failed: {exc}")
            record(dest, "raw", cohort, d["accession"], url, frag, log)

    # ---- optional reference (control C7) -------------------------------------------------
    status = LOGS / "gene_info_status.txt"
    if not args.skip_reference:
        dest = gene_info_path()
        REFERENCE.mkdir(parents=True, exist_ok=True)
        try:
            frag = fetch(GENE_INFO["url"], dest, log)
            record(dest, "reference", "NCBI_gene_info", "NA", GENE_INFO["url"], frag, log)
            add_reference_manifest(dest, sha256_file(dest), log)
            os.chmod(dest, dest.stat().st_mode & ~0o222)
            status.write_text(f"AVAILABLE {utcnow()} {dest.relative_to(ROOT)}\n")
        except Exception as exc:
            msg = (f"UNAVAILABLE {utcnow()} {GENE_INFO['url']} : {exc}\n"
                   "Control C7 (chromosome-arm deviation) is dropped and must be listed as limitation 9 "
                   "(plan 7.0). Re-run this script later to retry.\n")
            status.write_text(msg)
            log.warning(msg.strip())

    # ---- manifest, read-only, verify -----------------------------------------------------
    if not args.no_manifest:
        for cmd in (["bash", "tools/raw-manifest.sh", "add"],):
            r = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            log.info("%s -> rc=%d\n%s%s", " ".join(cmd), r.returncode, r.stdout, r.stderr)
            if r.returncode != 0:
                die(log, "manifest add failed")
        make_readonly(RAW, log)
        r = subprocess.run(["bash", "tools/raw-manifest.sh", "verify"], cwd=ROOT, text=True, capture_output=True)
        log.info("verify-raw rc=%d\n%s%s", r.returncode, r.stdout, r.stderr)
        if r.returncode != 0:
            die(log, "verify-raw failed (see above)")
    else:
        log.info("manifest step skipped; run `make manifest && make verify-raw` and "
                 "`find data/raw -type f -exec chmod a-w {} +` yourself")
    log.info("01_download done. Next: python analysis/02_build_h5ad.py")


if __name__ == "__main__":
    main()
