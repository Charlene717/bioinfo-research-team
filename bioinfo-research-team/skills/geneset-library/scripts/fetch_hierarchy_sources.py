#!/usr/bin/env python3
"""Fetch the files that the fixed theme layer is built from, and log provenance.

  python3 fetch_hierarchy_sources.py --out DIR [--only reactome go]

Writes DIR/<file> and appends one row per request to DIR/fetch_log.tsv
(source, url, http_status, last_modified, etag, fetched_utc, bytes, sha256, note).
A refused or failed request is logged, never retried with another route, and never fatal:
build_library.py then ships no hierarchy for that source and says so.
Standard library only; honours HTTPS_PROXY / SSL_CERT_FILE from the environment.
"""
import argparse, datetime, hashlib, os, sys, urllib.request, urllib.error

SOURCES = {
    "reactome": [
        ("https://reactome.org/download/current/ReactomePathways.txt", "ReactomePathways.txt"),
        ("https://reactome.org/download/current/ReactomePathwaysRelation.txt", "ReactomePathwaysRelation.txt"),
        ("https://reactome.org/ContentService/data/database/version", "reactome_release.txt"),
    ],
    # Editors' working file of the Gene Ontology (NOT a dated release); carries `subset: goslim_generic` tags.
    "go": [
        ("https://raw.githubusercontent.com/geneontology/go-ontology/master/src/ontology/go-edit.obo", "go-edit.obo"),
    ],
}
FIELDS = ["source", "url", "http_status", "last_modified", "etag", "fetched_utc", "bytes", "sha256", "note"]


def fetch(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "geneset-library-fetch"})
    row = dict(url=url, http_status="", last_modified="NA", etag="NA", bytes=0, sha256="NA", note="")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = r.read()
            row.update(http_status=r.status, last_modified=r.headers.get("Last-Modified", "NA"),
                       etag=(r.headers.get("ETag") or "NA").strip('"'))
    except urllib.error.HTTPError as e:
        row.update(http_status=e.code, note=f"refused: {e.reason}")
        return row
    except Exception as e:  # network blocked, DNS, timeout
        row.update(http_status="ERR", note=f"{type(e).__name__}: {e}")
        return row
    tmp = dest + ".part"
    with open(tmp, "wb") as f:
        f.write(body)
    os.replace(tmp, dest)
    row.update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*", choices=sorted(SOURCES), default=sorted(SOURCES))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    log = os.path.join(a.out, "fetch_log.tsv")
    new = not os.path.exists(log)
    with open(log, "a", encoding="utf-8") as lf:
        if new:
            lf.write("\t".join(FIELDS) + "\n")
        for src in a.only:
            for url, name in SOURCES[src]:
                row = fetch(url, os.path.join(a.out, name))
                row.update(source=src, fetched_utc=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
                lf.write("\t".join(str(row.get(k, "")) for k in FIELDS) + "\n")
                print(f"{src}\t{name}\t{row['http_status']}\t{row['bytes']}\t{row['note']}", file=sys.stderr)


if __name__ == "__main__":
    main()
