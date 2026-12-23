#!/usr/bin/env python3
"""annotate_themes.py - join any results table to the FIXED theme layer shipped in the library.

  python3 annotate_themes.py --results gsea_all.csv --set-col gene_set --out gsea_all.themes.csv \
      [--species human] [--version 2026.2] [--layer fixed|collection|hallmark|reactome|go] [--level N]
      [--all-parents] [--coverage-out coverage.tsv]

The fixed layer is the source's own hierarchy, precomputed and never tuned to results:
  fixed (default)  Hallmark -> process category (Liberzon 2015 Table 1); Reactome sets -> top-level pathway;
                   GO BP/CC/MF -> generic GO slim where the set has one, else the structural top branch (level 1)
                   (--go-layer slim|top_branch|slim_else_top; --layer go_slim_generic / go_top_branch force one);
                   every other collection -> its MSigDB (sub-)collection.
Adds columns theme_id, theme_name, theme_layer, theme_level, theme_n_parents, theme_source_version.
Never drops a row (--all-parents repeats a row once per extra parent and says so). A set with no theme gets
theme_id = UNASSIGNED; the share of UNASSIGNED rows is printed (overall and per collection) every time.
If a layer table is not shipped (for example Reactome when it could not be fetched), those rows are UNASSIGNED
and a warning says why; nothing is silently replaced by the collection layer unless --fallback-collection is given.
Standard library only.
"""
import argparse, collections, csv, gzip, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
UNASSIGNED = "UNASSIGNED"
SOURCE_FILES = {"hallmark": ("hallmark.tsv", "hallmark_paper_Liberzon2015_Table1"),
                "reactome": ("reactome.tsv.gz", "reactome"),
                "go": ("go_slim_generic.tsv.gz", "go_slim_generic"),
                "go_top_branch": ("go_top_branch.tsv.gz", "go_top_branch"),
                "collection": ("collection.tsv.gz", "msigdb_collection")}


def opener(p):
    return gzip.open(p, "rt", encoding="utf-8") if p.endswith(".gz") else open(p, encoding="utf-8")


def newest(species):
    d = os.path.join(DATA, species)
    vs = [v[1:] for v in os.listdir(d) if re.fullmatch(r"v\d+(\.\d+)*", v)] if os.path.isdir(d) else []
    return max(vs, key=lambda v: [int(x) for x in v.split(".")]) if vs else None


def layer_for(collection):
    c = collection or ""
    if c in ("H", "MH"):
        return "hallmark"
    if re.fullmatch(r"[CM]2:CP:REACTOME", c):
        return "reactome"
    if re.fullmatch(r"[CM]5:GO:(BP|CC|MF)", c):
        return "go"
    return "collection"


def load_layers(vdir):
    tabs, versions = {}, {}
    for key, (fn, _) in SOURCE_FILES.items():
        p = os.path.join(vdir, "hierarchy", fn)
        if not os.path.exists(p):
            continue
        d = collections.defaultdict(list)
        with opener(p) as f:
            for r in csv.DictReader(f, delimiter="\t"):
                d[r["standard_name"]].append(r)
        tabs[key] = d
    return tabs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True)
    ap.add_argument("--set-col", required=True, help="column holding the gene-set name")
    ap.add_argument("--out", required=True)
    ap.add_argument("--species", default="human")
    ap.add_argument("--version")
    ap.add_argument("--library-dir", help="override <skill>/data/<species>/v<version>")
    ap.add_argument("--layer", default="fixed",
                    choices=["fixed", "collection", "hallmark", "reactome", "go", "go_slim_generic", "go_top_branch"],
                    help="fixed = each set's own hierarchy (GO governed by --go-layer); go = go_slim_generic")
    ap.add_argument("--go-layer", default="slim_else_top", choices=["slim", "top_branch", "slim_else_top"],
                    help="GO sets in --layer fixed: generic slim; structural top branch (level 1 unless --level); or slim where "
                         "it exists, else top branch level 1 (default; the layer used is shown in theme_layer)")
    ap.add_argument("--level", type=int, help="layer_level to use (default: 1; for the collection layer the deepest level)")
    ap.add_argument("--all-parents", action="store_true", help="one output row per parent theme instead of the primary only")
    ap.add_argument("--fallback-collection", action="store_true",
                    help="when a source layer is not shipped, use the collection layer instead of UNASSIGNED")
    ap.add_argument("--coverage-out")
    a = ap.parse_args()

    ver = a.version or newest(a.species)
    vdir = a.library_dir or (os.path.join(DATA, a.species, "v" + ver) if ver else None)
    if not vdir or not os.path.isdir(vdir):
        sys.exit(f"no library for species={a.species} version={ver}; build it with scripts/build_library.py")
    tabs = load_layers(vdir)
    set_coll = {}
    if os.path.exists(os.path.join(vdir, "geneset_metadata.tsv.gz")):
        with opener(os.path.join(vdir, "geneset_metadata.tsv.gz")) as f:
            for r in csv.DictReader(f, delimiter="\t"):
                set_coll[r["standard_name"]] = r["collection"]

    delim = "," if a.results.lower().endswith(".csv") else "\t"
    with open(a.results, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f, delimiter=delim)
        if a.set_col not in (rd.fieldnames or []):
            sys.exit(f"column {a.set_col!r} not in {a.results}; columns: {rd.fieldnames}")
        rows = list(rd)
        fields = list(rd.fieldnames)
    new = ["theme_id", "theme_name", "theme_layer", "theme_level", "theme_n_parents", "theme_source_version"]
    clash = [c for c in new if c in fields]
    if clash:
        sys.exit(f"output columns already exist in the table: {clash}")

    out_rows, warned = [], set()
    used = collections.Counter()
    cov = collections.defaultdict(lambda: [0, 0])  # collection -> [n_rows, n_unassigned]
    for r in rows:
        name = r[a.set_col]
        coll = set_coll.get(name)
        key = layer_for(coll) if a.layer == "fixed" else {"go_slim_generic": "go"}.get(a.layer, a.layer)
        if coll is None and a.layer == "fixed":
            key = None
        cand = []
        if key == "go" and a.layer in ("fixed", "go"):
            mode = a.go_layer if a.layer == "fixed" else "slim"
            slim = [c for c in tabs.get("go", {}).get(name, [])]
            top = [c for c in tabs.get("go_top_branch", {}).get(name, []) if int(c["layer_level"]) == (a.level or 1)]
            for need in ("go",) if mode == "slim" else ("go_top_branch",) if mode == "top_branch" else ("go", "go_top_branch"):
                if need not in tabs and need not in warned:
                    warned.add(need)
                    print(f"WARNING: layer '{need}' is not shipped for {a.species} v{ver}", file=sys.stderr)
            slim_ok = [c for c in slim if c["theme_id"] != UNASSIGNED]
            cand = slim if mode == "slim" else top if mode == "top_branch" else (slim_ok or top)
            if cand:
                used[cand[0]["source"]] += 1
        else:
            cand = tabs.get(key, {}).get(name, []) if key else []
            if key and key not in tabs and key not in warned:
                warned.add(key)
                print(f"WARNING: layer '{key}' is not shipped for {a.species} v{ver} (see hierarchy/HIERARCHY_SOURCES.tsv); "
                      f"its sets are UNASSIGNED" + (" -> collection layer (--fallback-collection)" if a.fallback_collection else ""),
                      file=sys.stderr)
            if not cand and key and key not in tabs and a.fallback_collection:
                key, cand = "collection", tabs.get("collection", {}).get(name, [])
            if cand:
                level = a.level or (max(int(c["layer_level"]) for c in cand) if key == "collection" else 1)
                cand = [c for c in cand if int(c["layer_level"]) == level]
        n_par = len(cand)
        pick = cand if a.all_parents else [c for c in cand if c["is_primary"] == "1"][:1]
        cov[coll or "NOT_IN_LIBRARY"][0] += 1
        if not pick or pick[0]["theme_id"] == UNASSIGNED:
            cov[coll or "NOT_IN_LIBRARY"][1] += 1
            out_rows.append({**r, "theme_id": UNASSIGNED, "theme_name": "NA", "theme_layer": key or "NA", "theme_level": "NA",
                             "theme_n_parents": 0, "theme_source_version": "NA"})
            continue
        for c in pick:
            out_rows.append({**r, "theme_id": c["theme_id"], "theme_name": c["theme_name"], "theme_layer": c["source"],
                             "theme_level": c["layer_level"], "theme_n_parents": n_par, "theme_source_version": c["source_version"]})

    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields + new, delimiter="," if a.out.lower().endswith(".csv") else "\t")
        w.writeheader()
        w.writerows(out_rows)

    n_un = sum(v[1] for v in cov.values())
    print(f"input rows {len(rows)} -> output rows {len(out_rows)}"
          + (" (--all-parents repeats multi-parent rows)" if len(out_rows) != len(rows) else " (no row dropped)"), file=sys.stderr)
    print(f"UNASSIGNED: {n_un} of {len(rows)} input rows ({100.0 * n_un / max(1, len(rows)):.1f}%)", file=sys.stderr)
    if used:
        print("  GO layer actually used: " + ", ".join(f"{k}={v}" for k, v in sorted(used.items())), file=sys.stderr)
    lines = [("collection", "n_rows", "n_unassigned", "share_unassigned")]
    for c in sorted(cov):
        n, u = cov[c]
        lines.append((c, n, u, f"{u / n:.3f}"))
        print(f"  {c:22s} rows={n:6d} unassigned={u:6d} ({100.0 * u / n:.1f}%)", file=sys.stderr)
    if a.coverage_out:
        with open(a.coverage_out, "w") as f:
            f.write("\n".join("\t".join(str(x) for x in l) for l in lines) + "\n")


if __name__ == "__main__":
    main()
