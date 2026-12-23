#!/usr/bin/env python3
"""build_library.py - build the bundled gene-set library from an MSigDB release (any species / version).

Re-runnable and deterministic (sorted sets, gzip mtime 0, fixed zip timestamps): the same inputs and the
same --build-date give byte-identical outputs.  To add the mouse release, run it again with --species mouse.

  python3 build_library.py --species human \
      --symbols-gmt msigdb.v2026.2.Hs.symbols.gmt --json msigdb_v2026_2_Hs.json --db msigdb_v2026.2.Hs.db \
      [--entrez-gmt msigdb.v2026.2.Hs.entrez.gmt] [--hier-src DIR] [--extended-out DIR] [--report-dir DIR]

Outputs (under <skill>/data/<species>/v<version>/):
  core/<COLL>.v<ver>.<Hs|Mm>.symbols.gmt.gz   one file per core collection
  gene_ids.tsv.gz                              symbol <-> NCBI gene id (lets resolve_genesets.py emit Entrez GMTs)
  geneset_metadata.tsv.gz                      every redistributable set except KEGG MEDICUS (core + extended)
  hierarchy/*.tsv(.gz)                         the fixed theme layer + HIERARCHY_SOURCES / COVERAGE / unmapped.tsv.gz
  MANIFEST.tsv, ATTRIBUTION.md
and (with --extended-out) geneset-library-extended-<species>-v<ver>.zip.

Licence policy (hard-coded; see ATTRIBUTION.md): a set is redistributed only when its licence is CC-BY-4.0.
KEGG_MEDICUS is treated as CC-BY-SA-4.0 (stricter reading of the MSigDB licence page) and goes only into
the extended pack, in its own folder.  KEGG_LEGACY, BIOCARTA and any other licence code are never written.

Standard library only.
"""
import argparse, csv, collections, datetime, gzip, hashlib, io, json, os, re, sqlite3, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)

SPECIES = {
    "human": dict(code="HS", suffix="Hs",
                  core=["H", "C2:CP:REACTOME", "C5:GO:BP", "C5:GO:CC", "C5:GO:MF", "C2:CP:WIKIPATHWAYS",
                        "C2:CP:PID", "C2:CP", "C6", "C8", "C4:3CA"]),
    # Mouse collection names are checked against the DB at build time; override with --core if they differ.
    "mouse": dict(code="MM", suffix="Mm",
                  core=["MH", "M2:CP:REACTOME", "M5:GO:BP", "M5:GO:CC", "M5:GO:MF", "M2:CP:WIKIPATHWAYS",
                        "M2:CP", "M8"]),
}
LIC_OK = "CC-BY-4.0"
LIC_SA = "CC-BY-SA-4.0"
MEDICUS_RE = re.compile(r"KEGG_MEDICUS")
UNASSIGNED = "UNASSIGNED"
HIER_COLS = ["standard_name", "collection", "layer_level", "theme_id", "theme_name", "is_primary", "source",
             "source_version"]
GO_ROOTS = {"GO:0008150", "GO:0005575", "GO:0003674"}

# collection -> (what it is, original source(s)); wording is deliberately generic: set-level PMIDs/URLs are in
# geneset_metadata.tsv.gz.  Matched by the collection name with the leading M/C digit prefix removed.
ORIGIN = {
    "H": "Hallmark: Liberzon et al. 2015 Cell Syst (PMID 26771021), derived from MSigDB founder sets",
    "CP": "Canonical pathways, hand-picked from pathway databases",
    "CP:REACTOME": "Reactome (https://reactome.org), pathway entries re-expressed as gene sets",
    "CP:WIKIPATHWAYS": "WikiPathways (https://www.wikipathways.org)",
    "CP:PID": "NCI Pathway Interaction Database (archived)",
    "CP:KEGG_MEDICUS": "KEGG MEDICUS (Kanehisa Laboratories) - CC BY-SA 4.0 per the MSigDB licence page",
    "GO:BP": "Gene Ontology Biological Process (https://geneontology.org), CC BY 4.0",
    "GO:CC": "Gene Ontology Cellular Component, CC BY 4.0",
    "GO:MF": "Gene Ontology Molecular Function, CC BY 4.0",
    "GO": "Gene Ontology",
    "HPO": "Human Phenotype Ontology (https://hpo.jax.org)",
    "CGP": "Published chemical and genetic perturbation signatures; per-set PMID in metadata",
    "MIRDB": "miRDB predicted microRNA targets",
    "MIR_LEGACY": "Legacy microRNA-target sets (MSigDB, earlier releases)",
    "GTRD": "GTRD transcription-factor ChIP-seq targets",
    "TFT_LEGACY": "Legacy transcription-factor-target sets (MSigDB)",
    "CGN": "Cancer gene neighbourhoods (Subramanian et al. 2005 PNAS, PMID 16199517)",
    "CM": "Cancer modules (Segal et al. 2004 Nat Genet)",
    "3CA": "Curated Cancer Cell Atlas meta-programs (https://www.weizmann.ac.il/sites/3CA)",
    "IMMUNESIGDB": "ImmuneSigDB (Godec et al. 2016 Immunity)",
    "VAX": "HIPC vaccine-response signatures",
    "6": "Oncogenic signatures (MSigDB; experimentally derived perturbation signatures)",
    "8": "Cell-type signatures curated from single-cell studies; per-set PMID in metadata",
    "1": "Positional gene sets by cytogenetic band",
    "9": "Computational perturbation signatures",
}


def origin_for(coll):
    parts = coll.split(":")
    top = re.sub(r"^M(?=\d|H)", "C", parts[0])
    keys = [":".join(parts[1:]), ":".join(parts[1:][:2]), parts[-1], top.lstrip("C") if top != "H" else "H"]
    for k in keys:
        if k in ORIGIN:
            return ORIGIN[k]
    return "see MSigDB collection description"


# ----------------------------------------------------------------------------- utilities
def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def gz_bytes(text):
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, compresslevel=9, mtime=0) as g:
        g.write(text.encode("utf-8"))
    return buf.getvalue()


def write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        os.chmod(path, 0o644)
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)


def tsv(rows, header=None):
    out = []
    if header:
        out.append("\t".join(header))
    for r in rows:
        out.append("\t".join("NA" if v is None or v == "" else str(v).replace("\t", " ").replace("\n", " ").replace("\r", " ")
                             for v in r))
    return "\n".join(out) + "\n"


def coll_file(coll):
    return coll.replace(":", "_")


def idkey(s):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]


def read_gmt(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 3:
                continue
            if p[0] in out:
                sys.exit(f"duplicate set name in GMT: {p[0]}")
            out[p[0]] = (p[1], [g for g in p[2:] if g])
    return out


# ----------------------------------------------------------------------------- GO and Reactome hierarchy
def parse_obo(path):
    terms, cur = {}, None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line == "[Term]":
                cur = {"parents": set(), "alt": [], "subsets": set(), "obsolete": False, "namespace": "", "name": "",
                       "replaced_by": [], "consider": [], "isa": set(), "genus": set(), "reg": set()}
            elif line.startswith("["):
                cur = None
            elif cur is not None and line:
                if line.startswith("id: "):
                    cur["id"] = line[4:].strip()
                    terms[cur["id"]] = cur
                elif line.startswith("name: "):
                    cur["name"] = line[6:].strip()
                elif line.startswith("namespace: "):
                    cur["namespace"] = line[11:].strip()
                elif line.startswith("alt_id: "):
                    cur["alt"].append(line[8:].strip())
                elif line.startswith("is_obsolete: true"):
                    cur["obsolete"] = True
                elif line.startswith("consider: "):
                    cur["consider"].append(line[10:].split()[0])
                elif line.startswith("replaced_by: "):
                    cur["replaced_by"].append(line[13:].strip())
                elif line.startswith("subset: "):
                    cur["subsets"].add(line[8:].split()[0])
                elif re.match(r"intersection_of: GO:\d{7}", line):
                    cur["genus"].add(line.split()[1])
                elif line.startswith("is_a: "):
                    m = re.match(r"is_a: (GO:\d{7})", line)
                    if m:
                        cur["parents"].add(m.group(1))
                        cur["isa"].add(m.group(1))
                elif line.startswith("relationship: part_of "):
                    m = re.match(r"relationship: part_of (GO:\d{7})", line)
                    if m:
                        cur["parents"].add(m.group(1))
                elif re.match(r"relationship: (positively_|negatively_)?regulates ", line):
                    m = re.search(r"(GO:\d{7})", line)
                    if m:
                        cur["reg"].add(m.group(1))
    alt = {}
    for t in terms.values():
        for a in t["alt"]:
            alt[a] = t["id"]
    return terms, alt


def ancestors_with_dist(terms, start, use_reg=False, use_genus=False):
    """Shortest edge count from `start` to each ancestor (is_a / part_of), including start at 0."""
    dist, frontier = {start: 0}, [start]
    while frontier:
        nxt = []
        for t in frontier:
            for p in (terms.get(t, {}).get("parents", set()) | (terms.get(t, {}).get("reg", set()) if use_reg else set()) | (terms.get(t, {}).get("genus", set()) if use_genus else set())):
                if p in terms and p not in dist:
                    dist[p] = dist[t] + 1
                    nxt.append(p)
        frontier = nxt
    return dist


def go_slim_rows(sets, terms, alt, slim_subset="goslim_generic", use_reg=False):
    """sets: list of (standard_name, collection, go_id).  Returns (rows, unmapped, stats)."""
    slim = {i for i, t in terms.items() if slim_subset in t["subsets"] and not t["obsolete"]} - GO_ROOTS
    rows, unmapped = [], []
    cache = {}
    for name, coll, gid in sets:
        gid0 = gid
        t = alt.get(gid, gid)
        reason = None
        if t not in terms:
            reason = "GO id not in the ontology file"
        elif terms[t]["obsolete"]:
            reason = "obsolete in the ontology file"
        if reason:
            unmapped.append((name, coll, gid0, reason))
            continue
        if t not in cache:
            dist = ancestors_with_dist(terms, t, use_reg)
            ns = terms[t]["namespace"]
            matched = {s: d for s, d in dist.items() if s in slim and terms[s]["namespace"] == ns}
            # keep only the most specific slim terms: drop s if it is an ancestor of another matched slim term
            anc_of = {s: set(ancestors_with_dist(terms, s, use_reg)) - {s} for s in matched}
            specific = {s: d for s, d in matched.items() if not any(s in anc_of[o] for o in matched if o != s)}
            cache[t] = specific
        specific = cache[t]
        if not specific:
            unmapped.append((name, coll, gid0, "no goslim_generic ancestor (other than the aspect root)"))
            continue
        primary = min(specific, key=lambda s: (specific[s], s))
        for s in sorted(specific, key=idkey):
            rows.append((name, coll, 1, s, terms[s]["name"], 1 if s == primary else 0))
    return rows, unmapped


def resolve_go_id(terms, alt, gid):
    """Return (term_id or None, note, via).  Alt ids -> primary; obsolete -> replaced_by (first live one), else a single
    `consider`; otherwise None with the reason."""
    t, via = alt.get(gid, gid), None
    if t not in terms:
        return None, "GO id not in the ontology file", None
    for _ in range(5):
        if not terms[t]["obsolete"]:
            return t, "ok", via
        cand = [alt.get(x, x) for x in terms[t]["replaced_by"] if alt.get(x, x) in terms]
        via = "replaced_by"
        if not cand and len(terms[t]["consider"]) == 1 and alt.get(terms[t]["consider"][0], terms[t]["consider"][0]) in terms:
            cand, via = [alt.get(terms[t]["consider"][0], terms[t]["consider"][0])], "consider"
        if not cand:
            return None, "obsolete; no usable replaced_by / single consider in the ontology file", None
        t = cand[0]
    return None, "obsolete; replacement chain does not end in a live term", None


def isa_path_counts(terms, start, memo):
    """Number of distinct is_a-only paths from `start` up to every ancestor (start itself = 1)."""
    if start in memo:
        return memo[start]
    out = {start: 1}
    for p in terms[start]["isa"] | terms[start]["genus"]:
        if p in terms:
            for a, n in isa_path_counts(terms, p, memo).items():
                out[a] = out.get(a, 0) + n
    memo[start] = out
    return out


def go_top_branch_rows(sets, terms, alt):
    """Structural GO layer.  Level 1 = ancestors-or-self that are direct children (is_a / part_of) of the aspect root;
    level 2 = their direct children that are ancestors-or-self of the set's term.  All parents kept.
    The editors' file lacks reasoner-inferred is_a for logically defined terms, so the genus of an `intersection_of`
    definition is treated as an is_a parent here (the slim layer does not do this).
    is_primary: most is_a-only paths from the term to the branch (part_of-only branches count 0), then fewest edges,
    then lowest GO id; level 2 is chosen among the children of the primary level-1 branch by the same key (else all)."""
    rows, unmapped, resolved = [], [], []
    memo, cache = {}, {}
    for name, coll, gid in sets:
        t, why, via = resolve_go_id(terms, alt, gid)
        if t is None:
            unmapped.append((name, coll, gid, why))
            continue
        if via or alt.get(gid, gid) != t:
            resolved.append((name, coll, gid, t, via or "alt_id"))
        if t not in cache:
            ns = terms[t]["namespace"]
            dist = ancestors_with_dist(terms, t, use_genus=True)
            paths = isa_path_counts(terms, t, memo)
            l1 = {a: d for a, d in dist.items() if a not in GO_ROOTS and terms[a]["namespace"] == ns
                  and (terms[a]["parents"] | terms[a]["genus"]) & GO_ROOTS}
            l2 = {a: d for a, d in dist.items() if a not in GO_ROOTS and terms[a]["namespace"] == ns and a not in l1
                  and (terms[a]["parents"] | terms[a]["genus"]) & set(l1)}
            key = lambda a, dd: (-paths.get(a, 0), dd[a], idkey(a))
            p1 = min(l1, key=lambda a: key(a, l1)) if l1 else None
            c2 = {a: d for a, d in l2.items() if p1 in (terms[a]["parents"] | terms[a]["genus"])} or l2
            p2 = min(c2, key=lambda a: key(a, c2)) if c2 else None
            cache[t] = (l1, l2, p1, p2)
        l1, l2, p1, p2 = cache[t]
        if not l1:
            unmapped.append((name, coll, gid, "term is an aspect root or has no ancestor among the root's children"))
            continue
        for a in sorted(l1, key=idkey):
            rows.append((name, coll, 1, a, terms[a]["name"], 1 if a == p1 else 0))
        for a in sorted(l2, key=idkey):
            rows.append((name, coll, 2, a, terms[a]["name"], 1 if a == p2 else 0))
    return rows, unmapped, resolved


def parse_reactome(pathways_txt, relation_txt):
    names = {}
    with open(pathways_txt, encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 2 and p[0].startswith("R-"):
                names[p[0]] = p[1]
    parents, children = collections.defaultdict(set), collections.defaultdict(set)
    with open(relation_txt, encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 2 and p[0].startswith("R-") and p[1].startswith("R-"):
                parents[p[1]].add(p[0])
                children[p[0]].add(p[1])
    return names, parents, children


def reactome_rows(sets, names, parents, children):
    """sets: list of (standard_name, collection, R-id).  Level 1 = top-level pathways (no parent), level 2 = their
    children that are ancestors-or-self of the set's pathway.  Multi-parent sets keep every parent; `primary`:
    level 1 = nearest top-level pathway (fewest edges), ties -> lowest numeric id; level 2 = nearest second-level
    pathway under the primary top-level pathway (else nearest overall), ties -> lowest numeric id."""
    rows, unmapped = [], []
    for name, coll, rid in sets:
        if rid not in names:
            unmapped.append((name, coll, rid, "pathway id not in this Reactome release"))
            continue
        dist, frontier = {rid: 0}, [rid]
        while frontier:
            nxt = []
            for t in frontier:
                for p in parents.get(t, ()):
                    if p not in dist:
                        dist[p] = dist[t] + 1
                        nxt.append(p)
            frontier = nxt
        tops = {t: d for t, d in dist.items() if not parents.get(t)}
        seconds = {t: d for t, d in dist.items() if parents.get(t) and (parents[t] & set(tops))}
        ptop = min(tops, key=lambda t: (tops[t], idkey(t)))
        cand2 = {s: d for s, d in seconds.items() if ptop in parents[s]} or seconds
        psec = min(cand2, key=lambda t: (cand2[t], idkey(t))) if cand2 else None
        for t in sorted(tops, key=idkey):
            rows.append((name, coll, 1, t, names.get(t, t), 1 if t == ptop else 0))
        for s in sorted(seconds, key=idkey):
            rows.append((name, coll, 2, s, names.get(s, s), 1 if s == psec else 0))
    return rows, unmapped


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--species", choices=sorted(SPECIES), required=True)
    ap.add_argument("--symbols-gmt", required=True)
    ap.add_argument("--json", required=True, help="MSigDB JSON bundle (cross-check of set counts and members)")
    ap.add_argument("--db", required=True, help="MSigDB SQLite release")
    ap.add_argument("--entrez-gmt", help="official Entrez GMT; used only to verify the symbol->id conversion")
    ap.add_argument("--msigdb-version", help="e.g. 2026.2.Hs (default: newest row of the MSigDB table for the species)")
    ap.add_argument("--core", help="comma-separated core collections (default: per-species list in this script)")
    ap.add_argument("--out", default=os.path.join(SKILL, "data"), help="data root (default: <skill>/data)")
    ap.add_argument("--hallmark-table", default=os.path.join(SKILL, "data", "sources", "hallmark_process_categories.tsv"))
    ap.add_argument("--hier-src", help="dir with fetch_log.tsv and go-edit.obo (or go-basic.obo) and/or Reactome files")
    ap.add_argument("--go-obo", help="GO ontology file with `subset: goslim_generic` tags (default: <hier-src>/go-edit.obo)")
    ap.add_argument("--go-use-regulates", action="store_true",
                    help="also follow regulates/positively_/negatively_regulates (higher coverage; NOT the shipped default)")
    ap.add_argument("--reactome-release", help="Reactome release number the two files belong to (recorded)")
    ap.add_argument("--reactome-pathways")
    ap.add_argument("--reactome-relation")
    ap.add_argument("--extended-out", help="directory for the extended-pack zip")
    ap.add_argument("--report-dir", help="scratch dir for the Entrez conversion report")
    ap.add_argument("--build-date", default=os.environ.get("BUILD_DATE") or datetime.date.today().isoformat())
    a = ap.parse_args()
    sp = SPECIES[a.species]
    core_list = [c.strip() for c in a.core.split(",")] if a.core else sp["core"]

    db = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    if a.msigdb_version:
        mrow = db.execute("select version_name, version_date from MSigDB where version_name=?", (a.msigdb_version,)).fetchone()
    else:
        mrow = db.execute("select version_name, version_date from MSigDB where target_species_code=? order by id desc limit 1",
                          (sp["code"],)).fetchone()
    if not mrow:
        sys.exit("MSigDB version not found in the DB")
    vname, vdate = mrow
    ver = vname.rsplit(".", 1)[0]
    if not vname.endswith("." + sp["suffix"]):
        sys.exit(f"version {vname} does not match species {a.species}")
    ens = db.execute("select gene_mapping_info from MSigDB where version_name=?", (vname,)).fetchone()[0]
    vdir = os.path.join(a.out, a.species, "v" + ver)
    tag = f"v{ver}.{sp['suffix']}"
    print(f"[build] {a.species} MSigDB {vname} ({vdate}, {ens}) -> {vdir}", file=sys.stderr)

    if os.path.isdir(vdir):          # the build owns this directory: start clean so MANIFEST lists only fresh files
        import shutil
        shutil.rmtree(vdir)
    # ---- sets, licences, metadata from the DB
    q = """select gs.standard_name, gs.collection_name, gs.license_code, d.systematic_name, d.exact_source,
                  d.external_details_URL, d.description_brief, p.PMID
           from gene_set gs join gene_set_details d on d.gene_set_id = gs.id
           left join publication p on p.id = d.publication_id"""
    meta = {r[0]: r for r in db.execute(q)}
    gmt = read_gmt(a.symbols_gmt)
    if set(gmt) != set(meta):
        sys.exit(f"GMT and DB set names differ: {len(set(gmt) ^ set(meta))} names")
    js = json.load(open(a.json, encoding="utf-8"))
    if set(js) != set(meta):
        sys.exit(f"JSON and DB set names differ: {len(set(js) ^ set(meta))} names")
    json_coll = collections.Counter(v["collection"] for v in js.values())
    db_coll = collections.Counter(r[1] for r in meta.values())
    if json_coll != db_coll:
        sys.exit("per-collection set counts differ between JSON and DB")
    member_diff = [n for n in gmt if set(gmt[n][1]) != set(js[n]["geneSymbols"])]
    print(f"[check] sets: GMT={len(gmt)} DB={len(meta)} JSON={len(js)}; per-collection counts JSON==DB; "
          f"member-list mismatches GMT vs JSON: {len(member_diff)}", file=sys.stderr)
    if member_diff:
        sys.exit(f"GMT vs JSON member mismatch, e.g. {member_diff[:3]}")

    def classify(name):
        _, coll, lic = meta[name][:3]
        if MEDICUS_RE.search(coll):
            return "medicus"          # DB says CC-BY-4.0; licence page says CC BY-SA 4.0 -> stricter reading
        if lic != LIC_OK:
            return "excluded"
        return "core" if coll in core_list else "extended"

    kind = {n: classify(n) for n in meta}
    colls = sorted({m[1] for m in meta.values()})
    unknown_core = [c for c in core_list if c not in colls]
    if unknown_core:
        sys.exit(f"core collections not present in this release: {unknown_core}")
    excluded = collections.Counter((meta[n][1], meta[n][2]) for n in meta if kind[n] == "excluded")
    medicus_db_lic = collections.Counter(meta[n][2] for n in meta if kind[n] == "medicus")
    sa_in_db = db.execute("select count(*) from gene_set where license_code=?", (LIC_SA,)).fetchone()[0]

    # ---- gene id table
    gid_rows = sorted(db.execute("select symbol, NCBI_id from gene_symbol"))
    gid_map = dict(gid_rows)
    write_bytes(os.path.join(vdir, "gene_ids.tsv.gz"), gz_bytes(tsv(gid_rows, ["symbol", "ncbi_gene_id"])))

    # ---- GMT files
    def gmt_text(names):
        return "".join("\t".join([n, gmt[n][0]] + gmt[n][1]) + "\n" for n in sorted(names))

    by_coll = collections.defaultdict(list)
    for n, m in meta.items():
        by_coll[m[1]].append(n)
    file_info = []  # (relpath, collection, licence, n_sets, pack, bytes)
    ext_files = {}  # relpath inside pack -> bytes
    for coll in colls:
        names = by_coll[coll]
        k = kind[names[0]]
        if k == "excluded":
            continue
        data = gz_bytes(gmt_text(names))
        fn = f"{coll_file(coll)}.{tag}.symbols.gmt.gz"
        if k == "core":
            write_bytes(os.path.join(vdir, "core", fn), data)
            file_info.append((f"core/{fn}", coll, LIC_OK, len(names), "core", len(data)))
        elif k == "extended":
            ext_files[f"gmt/{fn}"] = (data, coll, LIC_OK, len(names))
        else:
            ext_files[f"medicus_cc-by-sa-4.0/{fn}"] = (data, coll, LIC_SA, len(names))

    # ---- Entrez conversion check against the official file
    conv_rows = []
    if a.entrez_gmt:
        ent = read_gmt(a.entrez_gmt)
        for coll in colls:
            names = by_coll[coll]
            if kind[names[0]] == "excluded":
                continue
            ident = diff = missing = nomap = 0
            ex = []
            for n in names:
                if n not in ent:
                    missing += 1
                    continue
                conv = [gid_map.get(g) for g in gmt[n][1]]
                if None in conv:
                    nomap += 1
                if [c for c in conv if c is not None] == ent[n][1]:
                    ident += 1
                else:
                    diff += 1
                    if len(ex) < 3:
                        ex.append(n)
            conv_rows.append((coll, kind[names[0]], len(names), ident, diff, missing, nomap, ",".join(ex) or "NA"))
        txt = tsv(conv_rows, ["collection", "pack", "n_sets", "n_identical", "n_different", "n_missing_in_entrez_gmt",
                              "n_sets_with_unmapped_symbol", "examples_of_difference"])
        if a.report_dir:
            os.makedirs(a.report_dir, exist_ok=True)
            open(os.path.join(a.report_dir, "entrez_conversion_check.tsv"), "w").write(txt)
        print("[check] Entrez conversion (symbols -> gene_ids.tsv.gz) vs official entrez GMT:\n" + txt, file=sys.stderr)

    # ---- metadata (core + extended CC-BY; MEDICUS separate)
    def meta_rows(pred):
        out = []
        for n in sorted(meta):
            if not pred(kind[n]):
                continue
            m = meta[n]
            out.append((n, m[1], m[3], m[4], m[5], m[6], m[7], LIC_OK, len(set(gmt[n][1])), kind[n]))
        return out

    mh = ["standard_name", "collection", "systematic_name", "exact_source", "external_details_url", "description_brief",
          "pmid", "licence", "n_genes", "pack"]
    mrows = meta_rows(lambda k: k in ("core", "extended"))
    write_bytes(os.path.join(vdir, "geneset_metadata.tsv.gz"), gz_bytes(tsv(mrows, mh)))
    file_info.append(("geneset_metadata.tsv.gz", "NA", LIC_OK, len(mrows), "core", None))
    med_meta = [(r[:7] + (LIC_SA,) + r[8:]) for r in meta_rows(lambda k: k == "medicus")]
    med_meta_bytes = gz_bytes(tsv(med_meta, mh))

    # ---- hierarchy: collection layer (all redistributable CC-BY sets) -------------------------------
    coll_tab = {r[0]: r for r in db.execute(
        "select collection_name, full_name, id, parent_collection_id from collection")}
    by_id = {r[2]: r for r in coll_tab.values()}

    def chain(coll):
        c, out = coll_tab[coll], []
        while c:
            out.append(c)
            c = by_id.get(c[3])
        return out[::-1]

    srcver = f"MSigDB {vname}"
    hrows = []
    for n in sorted(meta):
        if kind[n] not in ("core", "extended"):
            continue
        for lvl, c in enumerate(chain(meta[n][1]), 1):
            hrows.append((n, meta[n][1], lvl, c[0], c[1], 1, "msigdb_collection", srcver))
    hdir = os.path.join(vdir, "hierarchy")
    write_bytes(os.path.join(hdir, "collection.tsv.gz"), gz_bytes(tsv(hrows, HIER_COLS)))
    layer_files = [("hierarchy/collection.tsv.gz", "collection", len(set(r[0] for r in hrows)))]

    coverage = []  # (source, collection, n_sets, n_mapped, n_multi_parent, n_unassigned, status)
    unmapped_all = []

    def summarise(src, coll, names, rows, status):
        mapped = {r[0] for r in rows if r[3] != UNASSIGNED}
        top = collections.defaultdict(set)
        for r in rows:
            if r[2] == 1 and r[3] != UNASSIGNED:
                top[r[0]].add(r[3])
        multi = sum(1 for v in top.values() if len(v) > 1)
        coverage.append((src, coll, len(names), len(mapped), multi, len(names) - len(mapped), status))

    for coll in colls:
        if kind[by_coll[coll][0]] in ("core", "extended"):
            coverage.append(("msigdb_collection", coll, len(by_coll[coll]), len(by_coll[coll]), 0, 0,
                             "collection layer; every set sits in exactly one collection"))

    # ---- hierarchy: Hallmark
    hm_coll = [c for c in colls if c in ("H", "MH")]
    if hm_coll and os.path.exists(a.hallmark_table):
        cat = {}
        for i, line in enumerate(open(a.hallmark_table, encoding="utf-8")):
            if i == 0:
                continue
            p = line.rstrip("\n").split("\t")
            cat[p[0]] = p[1]
        names = sorted(by_coll[hm_coll[0]])
        bad = [c for c in cat if c not in meta]
        if bad:
            print(f"[warn] hallmark table lists names absent from this release: {bad}", file=sys.stderr)
        rows = []
        for n in names:
            if n in cat:
                rows.append((n, hm_coll[0], 1, "hallmark_" + cat[n].replace(" ", "_").lower(), cat[n], 1,
                             "hallmark_paper_Liberzon2015_Table1", "PMC4707969"))
            else:
                rows.append((n, hm_coll[0], 1, UNASSIGNED, "not in the paper's Table 1", 1,
                             "hallmark_paper_Liberzon2015_Table1", "PMC4707969"))
        write_bytes(os.path.join(hdir, "hallmark.tsv"), tsv(rows, HIER_COLS).encode())
        layer_files.append(("hierarchy/hallmark.tsv", "hallmark", len(names)))
        summarise("hallmark_paper_Liberzon2015_Table1", hm_coll[0], names, rows,
                  "verified by two page reads, not by a human (see data/sources/hallmark_process_categories.SOURCE.txt)")

    # ---- hierarchy: GO slim
    src_log = {}
    if a.hier_src and os.path.exists(os.path.join(a.hier_src, "fetch_log.tsv")):
        for r in csv.DictReader(open(os.path.join(a.hier_src, "fetch_log.tsv"), encoding="utf-8"), delimiter="\t"):
            src_log[os.path.basename(r["url"])] = r
    go_path = a.go_obo or (os.path.join(a.hier_src, "go-edit.obo") if a.hier_src else None)
    go_colls = [c for c in colls if re.fullmatch(r"[CM]5:GO:(BP|CC|MF)", c)]
    source_rows = []
    if go_path and os.path.exists(go_path) and go_colls:
        terms, alt = parse_obo(go_path)
        go_sha = sha256_file(go_path)
        n_slim = sum(1 for t in terms.values() if "goslim_generic" in t["subsets"] and not t["obsolete"])
        if n_slim == 0:
            sys.exit("the GO file carries no goslim_generic subset tags; supply go-basic.obo or go-edit.obo")
        lg = src_log.get(os.path.basename(go_path), {})
        gsv = f"{os.path.basename(go_path)}@sha256:{go_sha[:12]}"
        go_sets = [(n, meta[n][1], meta[n][4]) for c in go_colls for n in sorted(by_coll[c])]
        rows, unm = go_slim_rows(go_sets, terms, alt, use_reg=a.go_use_regulates)
        mapped_names = {r[0] for r in rows}
        for n in sorted(meta):
            if meta[n][1] in go_colls and n not in mapped_names:
                rows.append((n, meta[n][1], 1, UNASSIGNED, "no goslim_generic term", 1))
        rows = sorted(rows, key=lambda r: (r[0], r[2], idkey(r[3])))
        rows = [r + ("go_slim_generic", gsv) for r in rows]
        write_bytes(os.path.join(hdir, "go_slim_generic.tsv.gz"), gz_bytes(tsv(rows, HIER_COLS)))
        slim_terms = sorted(((i, t["name"], t["namespace"]) for i, t in terms.items()
                             if "goslim_generic" in t["subsets"] and not t["obsolete"]), key=lambda r: idkey(r[0]))
        write_bytes(os.path.join(hdir, "go_slim_generic_terms.tsv"), tsv(slim_terms, ["go_id", "name", "namespace"]).encode())
        layer_files.append(("hierarchy/go_slim_generic.tsv.gz", "go", len(mapped_names) + len(
            [n for n in meta if meta[n][1] in go_colls and n not in mapped_names])))
        unmapped_all += [(n, c, g, r) for n, c, g, r in unm]
        for c in go_colls:
            names = by_coll[c]
            summarise("go_slim_generic", c, names, [r for r in rows if r[1] == c], "ontology file is an editors' snapshot")
        source_rows.append(("go_slim_generic", os.path.basename(go_path), lg.get("url", "local file"),
                            lg.get("http_status", "NA"), lg.get("last_modified", "NA"), lg.get("etag", "NA"),
                            lg.get("fetched_utc", "NA"), go_sha, os.path.getsize(go_path),
                            "editors' working file of the Gene Ontology (go-edit.obo), NOT a dated release; "
                            f"{n_slim} terms tagged goslim_generic; repository commit not recorded; "
                            "mapping = is_a + part_of ancestors" + (" + regulates" if a.go_use_regulates else "") + ", most specific slim terms, same aspect, aspect roots excluded"))

        # ---- structural GO layer: top branches (children of the aspect roots) and their children
        rows2, unm2, resolved = go_top_branch_rows(go_sets, terms, alt)
        got2 = {r[0] for r in rows2}
        for n, c, g in go_sets:
            if n not in got2:
                rows2.append((n, c, 1, UNASSIGNED, "no top-branch ancestor", 1))
        rows2 = sorted([r + ("go_top_branch", gsv) for r in rows2], key=lambda r: (r[0], r[2], idkey(r[3])))
        write_bytes(os.path.join(hdir, "go_top_branch.tsv.gz"), gz_bytes(tsv(rows2, HIER_COLS)))
        layer_files.append(("hierarchy/go_top_branch.tsv.gz", "go", len(go_sets)))
        write_bytes(os.path.join(hdir, "go_obsolete_resolution.tsv"), tsv(sorted(resolved), [
            "standard_name", "collection", "go_id_in_msigdb", "go_id_used", "via"]).encode())
        unmapped_all += [(n, c, g, "go_top_branch: " + r) for n, c, g, r in unm2]
        unmapped_all = [(u[0], u[1], u[2], "go_slim_generic: " + u[3]) if not u[3].startswith("go_top_branch") else u
                        for u in unmapped_all]
        summ = []
        for c in go_colls:
            names = by_coll[c]
            for lvl, label in ((1, "go_top_branch"), (2, "go_top_branch_L2")):
                rs = [r for r in rows2 if r[1] == c and r[2] == lvl and r[3] != UNASSIGNED]
                mapped = {r[0] for r in rs}
                per = collections.defaultdict(set)
                for r in rs:
                    per[r[0]].add(r[3])
                multi = sum(1 for v in per.values() if len(v) > 1)
                coverage.append((label, c, len(names), len(mapped), multi, len(names) - len(mapped),
                                 "structural layer; editors' snapshot" if lvl == 1 else
                                 "level 2 exists only for sets below a top branch (a set that is itself a top branch has none)"))
                themes = collections.defaultdict(lambda: [0, 0, ""])
                for r in rs:
                    themes[r[3]][0] += 1
                    themes[r[3]][1] += r[5]
                    themes[r[3]][2] = r[4]
                for t, (n_any, n_pri, nm) in sorted(themes.items(), key=lambda kv: (-kv[1][1], idkey(kv[0]))):
                    summ.append((c, lvl, t, nm, n_any, n_pri, f"{n_pri / len(names):.3f}"))
        write_bytes(os.path.join(hdir, "go_top_branch_summary.tsv"), tsv(summ, [
            "collection", "layer_level", "theme_id", "theme_name", "n_sets_any_parent", "n_sets_primary",
            "share_of_collection_primary"]).encode())
        for c in go_colls:
            for lvl in (1, 2):
                rr_ = [r for r in summ if r[0] == c and r[1] == lvl]
                if rr_:
                    top = max(rr_, key=lambda r: r[5])
                    sizes = sorted((r[5] for r in rr_), reverse=True)
                    print(f"[go_top_branch] {c} level {lvl}: {len(rr_)} themes; largest primary '{top[3]}' = {top[5]} sets "
                          f"({100 * float(top[6]):.1f}%); top5 sizes {sizes[:5]}; median {sizes[len(sizes) // 2]}", file=sys.stderr)
        source_rows.append(("go_top_branch", os.path.basename(go_path), lg.get("url", "local file"), lg.get("http_status", "NA"),
                            lg.get("last_modified", "NA"), lg.get("etag", "NA"), lg.get("fetched_utc", "NA"), go_sha,
                            os.path.getsize(go_path),
                            "same editors' snapshot; level 1 = ancestors-or-self that are children of the aspect root via is_a/part_of, "
                            "level 2 = their children; primary = most is_a-only paths, then fewest edges, then lowest id; "
                            "obsolete ids resolved via replaced_by (else a single consider), see go_obsolete_resolution.tsv"))
    elif go_colls:
        source_rows.append(("go_slim_generic", "NA", "NA", "NA", "NA", "NA", "NA", "NA", 0,
                            "NOT OBTAINED: no GO file; no GO hierarchy shipped. Supply go-basic.obo / go-edit.obo with "
                            "goslim_generic tags and re-run build_library.py (--go-obo)"))
        for c in go_colls:
            coverage.append(("go_slim_generic", c, len(by_coll[c]), 0, 0, len(by_coll[c]), "no hierarchy shipped"))

    # ---- hierarchy: Reactome
    rcolls = [c for c in colls if re.fullmatch(r"[CM]2:CP:REACTOME", c)]
    rp = a.reactome_pathways or (os.path.join(a.hier_src, "ReactomePathways.txt") if a.hier_src else None)
    rr = a.reactome_relation or (os.path.join(a.hier_src, "ReactomePathwaysRelation.txt") if a.hier_src else None)
    rel_note = ""
    if a.hier_src and os.path.exists(os.path.join(a.hier_src, "reactome_release.txt")):
        rel_note = "Reactome release (ContentService) = " + open(os.path.join(a.hier_src, "reactome_release.txt")).read().strip()
    if a.reactome_release:
        rel_note = f"Reactome release {a.reactome_release} (as stated by the supplier of the files)"
    if rcolls and rp and rr and os.path.exists(rp) and os.path.exists(rr):
        names_r, par, chi = parse_reactome(rp, rr)
        sets_r = []
        for c in rcolls:
            for n in sorted(by_coll[c]):
                m = re.search(r"R-[A-Z]{3}-\d+", meta[n][4] or "")
                sets_r.append((n, c, m.group(0) if m else ""))
        rows, unm = reactome_rows([s for s in sets_r if s[2]], names_r, par, chi)
        unm += [(n, c, "NA", "no R- id in exact_source") for n, c, r in sets_r if not r]
        got = {r[0] for r in rows}
        for n, c, r in sets_r:
            if n not in got:
                rows.append((n, c, 1, UNASSIGNED, "not mapped", 1))
        rsv = f"{os.path.basename(rp)}@sha256:{sha256_file(rp)[:12]}; {rel_note}".strip("; ")
        rows = sorted([r + ("reactome", rsv) for r in rows], key=lambda r: (r[0], r[2], idkey(r[3])))
        write_bytes(os.path.join(hdir, "reactome.tsv.gz"), gz_bytes(tsv(rows, HIER_COLS)))
        layer_files.append(("hierarchy/reactome.tsv.gz", "reactome", len(sets_r)))
        unmapped_all += unm
        for c in rcolls:
            summarise("reactome", c, by_coll[c], [r for r in rows if r[1] == c], "ok")
        for p in (rp, rr):
            lg = src_log.get(os.path.basename(p), {})
            source_rows.append(("reactome", os.path.basename(p), lg.get("url", "local file"), lg.get("http_status", "NA"),
                                lg.get("last_modified", "NA"), lg.get("etag", "NA"), lg.get("fetched_utc", "NA"),
                                sha256_file(p), os.path.getsize(p), rel_note or "release not recorded"))
    elif rcolls:
        why = "; ".join(f"{r['url'].rsplit('/', 1)[-1]} -> HTTP {r['http_status']} {r['note']}".strip()
                        for r in src_log.values() if r["source"] == "reactome" and str(r["http_status"]) not in ("200",))
        source_rows.append(("reactome", "ReactomePathways.txt + ReactomePathwaysRelation.txt", "https://reactome.org/download/current/",
                            "NA", "NA", "NA", "NA", "NA", 0,
                            "NOT OBTAINED: no Reactome hierarchy shipped. " + (why or "files not supplied") +
                            (f". {rel_note}" if rel_note else "") +
                            ". Re-run build_library.py with --reactome-pathways/--reactome-relation on a machine that can fetch them"))
        for c in rcolls:
            coverage.append(("reactome", c, len(by_coll[c]), 0, 0, len(by_coll[c]), "no hierarchy shipped"))

    write_bytes(os.path.join(hdir, "HIERARCHY_SOURCES.tsv"), tsv(source_rows + [
        ("hallmark_paper_Liberzon2015_Table1", "hallmark_process_categories.tsv", "https://pmc.ncbi.nlm.nih.gov/articles/PMC4707969/",
         "200", "NA", "NA", "2026-12-21", sha256_file(a.hallmark_table) if os.path.exists(a.hallmark_table) else "NA",
         os.path.getsize(a.hallmark_table) if os.path.exists(a.hallmark_table) else 0,
         "typed from Table 1 as read twice by a page reader; see data/sources/*.SOURCE.txt"),
        ("msigdb_collection", "collection table of the MSigDB DB", "MSigDB release DB", "NA", "NA", "NA", "NA", "NA", 0,
         vname)],
        ["source", "file", "url", "http_status", "last_modified", "etag", "fetched_utc", "sha256", "bytes", "note"]).encode())
    write_bytes(os.path.join(hdir, "HIERARCHY_COVERAGE.tsv"), tsv(coverage, [
        "source", "collection", "n_sets", "n_mapped", "n_multi_parent_top_level", "n_unassigned", "status"]).encode())
    write_bytes(os.path.join(hdir, "unmapped.tsv.gz"), gz_bytes(tsv(sorted(unmapped_all), ["standard_name", "collection", "exact_source", "reason"])))
    for c in coverage:
        if c[0] != "msigdb_collection":
            print(f"[hier] {c[0]:34s} {c[1]:18s} sets={c[2]:5d} mapped={c[3]:5d} multi={c[4]:5d} unassigned={c[5]:5d}  {c[6]}",
                  file=sys.stderr)

    # ---- ATTRIBUTION.md -------------------------------------------------------------------------------
    def table(pred):
        rows = []
        for c in colls:
            names = by_coll[c]
            if pred(kind[names[0]]):
                rows.append(f"| {c} | {len(names)} | {origin_for(c)} |")
        return "\n".join(rows)

    excl_txt = "\n".join(f"| {c} | {n} | `{l}` |" for (c, l), n in sorted(excluded.items()))
    reactome_note = ("" if os.path.exists(os.path.join(hdir, "reactome.tsv.gz")) else
                     "- **The Reactome hierarchy layer is ABSENT in this build** (ReactomePathways.txt / ReactomePathwaysRelation.txt were not "
                     "available); every Reactome set is UNASSIGNED in the fixed layer until `build_library.py` is re-run with "
                     "`--reactome-pathways`, `--reactome-relation` and `--reactome-release`.\n")
    attr = f"""# Attribution and licences - MSigDB {vname} ({a.species})

Built {a.build_date} by `scripts/build_library.py` from MSigDB release **{vname}** (release date {vdate}; gene mapping {ens}).
Public reference data only; no human-subject data.

## How to cite
- MSigDB: Subramanian A, et al. Gene set enrichment analysis. PNAS 2005 (PMID 16199517);
  Liberzon A, et al. Molecular signatures database (MSigDB) 3.0. Bioinformatics 2011 (PMID 21546393);
  Liberzon A, et al. The Molecular Signatures Database hallmark gene set collection. Cell Syst 2015 (PMID 26771021);
  Castanza AS, et al. Extending support for mouse data in MSigDB. Nat Methods 2023 (PMID 37704782).
- Also cite the original source of every collection you use (table below) and, per set, the PMID in `geneset_metadata.tsv.gz`.
- State the version in the text: "MSigDB {vname}".

## Licence
MSigDB {vname} is distributed under Creative Commons Attribution 4.0 (CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/); the terms are at https://www.gsea-msigdb.org/gsea/msigdb_license_terms.jsp
(read 2026-12-21). Redistribution here is a repackaging (gzip, sorted, plus metadata/hierarchy tables derived from it);
no set content was altered. Retain this notice when you redistribute.

## Bundled in the skill (core) - CC BY 4.0
| Collection | Sets | Original source |
|---|---|---|
{table(lambda k: k == 'core')}

## Extended pack (separate download) - CC BY 4.0
| Collection | Sets | Original source |
|---|---|---|
{table(lambda k: k == 'extended')}

## KEGG MEDICUS - treated as CC BY-SA 4.0 (extended pack only, own folder)
{sum(len(by_coll[c]) for c in colls if kind[by_coll[c][0]] == 'medicus')} sets. The DB's per-set `license_code` for these is
`{', '.join(f'{k} ({v})' for k, v in medicus_db_lic.items())}`, but the MSigDB licence page states that KEGG MEDICUS-derived sets
((c) 2009- 2023 Kanehisa Laboratories) are subject to CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/), and the DB's own
`gene_set_license` table defines a `{LIC_SA}` entry that no set uses ({sa_in_db} sets carry it). We follow the stricter reading: MEDICUS
is **not** in the core, is shipped only in the extended pack under `medicus_cc-by-sa-4.0/` with its own notice, and anything derived from it that
you redistribute must carry CC BY-SA 4.0 and the Kanehisa Laboratories attribution. Open question for the owner: whether to distribute it at all.

## Excluded - not redistributable here
| Collection | Sets | DB licence code |
|---|---|---|
{excl_txt}

KEGG_LEGACY sets are (c) 1995-2017 Kanehisa Laboratories, all rights reserved, provided to the Broad Institute under licence; BIOCARTA sets are
(c) 2000-2017 BioCarta, all rights reserved, subject to BioCarta's disclaimer. Obtain them yourself from MSigDB (users supply the file; see
`SKILL.md`, resolution order step 1). No KEGG_LEGACY or BIOCARTA set name or member list appears anywhere in this repository.

## Derived tables
- `hierarchy/` - fixed theme layer. Sources and their versions: `hierarchy/HIERARCHY_SOURCES.tsv`; coverage: `hierarchy/HIERARCHY_COVERAGE.tsv`.
  GO terms/relations (CC BY 4.0, Gene Ontology Consortium; cite Ashburner 2000 and the GO Consortium 2023), Reactome (see reactome.org for its
  licence), Hallmark categories (Liberzon 2015 Table 1).
- `gene_ids.tsv.gz` - symbol to NCBI gene id as in the MSigDB release.
{reactome_note}"""
    write_bytes(os.path.join(vdir, "ATTRIBUTION.md"), attr.encode())
    file_info.append(("ATTRIBUTION.md", "NA", LIC_OK, None, "core", None))

    # ---- MANIFEST.tsv (every file under vdir except itself) ---------------------------------------------
    info = {fi[0]: fi for fi in file_info}
    for rel, coll, n in layer_files:
        info[rel] = (rel, "NA", LIC_OK, n, "core", None)
    mrows_out = []
    for root, _, files in os.walk(vdir):
        for f in files:
            full = os.path.join(root, f)
            rel = os.path.relpath(full, vdir).replace(os.sep, "/")
            if rel == "MANIFEST.tsv":
                continue
            fi = info.get(rel, (rel, "NA", LIC_OK, None, "core", None))
            mrows_out.append((rel, os.path.getsize(full), sha256_file(full), fi[3], fi[1], fi[2], vname, vdate))
    mrows_out.sort()
    write_bytes(os.path.join(vdir, "MANIFEST.tsv"), tsv(mrows_out, [
        "path", "bytes", "sha256", "n_sets", "collection", "licence", "msigdb_version", "msigdb_date"]).encode())

    # ---- extended pack ---------------------------------------------------------------------------------
    if a.extended_out:
        root = f"geneset-library-extended-{a.species}-v{ver}"
        files = {}
        mrow = []
        for rel, (data, coll, lic, n) in sorted(ext_files.items()):
            files[f"{root}/{rel}"] = data
            mrow.append((rel, len(data), sha256_bytes(data), n, coll, lic, vname, vdate))
        files[f"{root}/medicus_cc-by-sa-4.0/geneset_metadata_kegg_medicus.tsv.gz"] = med_meta_bytes
        mrow.append(("medicus_cc-by-sa-4.0/geneset_metadata_kegg_medicus.tsv.gz", len(med_meta_bytes), sha256_bytes(med_meta_bytes),
                     len(med_meta), "NA", LIC_SA, vname, vdate))
        notice = f"""# KEGG MEDICUS gene sets - CC BY-SA 4.0 notice

The gene sets in this folder are derived from KEGG MEDICUS (c) 2009- 2023 Kanehisa Laboratories. According to the MSigDB licence page
(https://www.gsea-msigdb.org/gsea/msigdb_license_terms.jsp, read 2026-12-21) they are subject to the Creative Commons
Attribution-ShareAlike 4.0 International licence (https://creativecommons.org/licenses/by-sa/4.0/).  The MSigDB database marks the same sets
`CC-BY-4.0`; this pack applies the stricter reading.

If you redistribute these files or anything derived from them, you must keep this notice, credit MSigDB {vname} and Kanehisa Laboratories,
and release your derivative under CC BY-SA 4.0.  The rest of this pack (CC BY 4.0) is not affected.  Analysis results that merely cite set
names are your own decision; ask your institution if unsure.  Not legal advice.
"""
        files[f"{root}/medicus_cc-by-sa-4.0/LICENSE-NOTICE.md"] = notice.encode()
        mrow.append(("medicus_cc-by-sa-4.0/LICENSE-NOTICE.md", len(notice.encode()), sha256_bytes(notice.encode()), "NA", "NA", LIC_SA, vname, vdate))
        ext_attr = f"""# Attribution - extended pack, MSigDB {vname} ({a.species})
Built {a.build_date}. Companion of the `geneset-library` skill (core pack is bundled in the skill). Same licence, citation and exclusion
statements as the skill's `data/{a.species}/v{ver}/ATTRIBUTION.md` apply; summary:

- MSigDB {vname}, release date {vdate}: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Cite MSigDB (PMID 16199517, 21546393, 26771021,
  37704782) and the original source of each collection.
- KEGG MEDICUS: CC BY-SA 4.0, separate folder `medicus_cc-by-sa-4.0/` with its own notice (the MSigDB DB codes it CC-BY-4.0; stricter reading applied).
- Never included: KEGG_LEGACY (KEGG licence) and BIOCARTA (BioCarta licence).

| Collection | Sets | Licence | Original source |
|---|---|---|---|
""" + "\n".join(f"| {c} | {n} | {l} | {origin_for(c)} |" for _, (d, c, l, n) in sorted(ext_files.items())) + "\n"
        files[f"{root}/ATTRIBUTION.md"] = ext_attr.encode()
        mrow.append(("ATTRIBUTION.md", len(ext_attr.encode()), sha256_bytes(ext_attr.encode()), "NA", "NA", LIC_OK, vname, vdate))
        mtxt = tsv(sorted(mrow), ["path", "bytes", "sha256", "n_sets", "collection", "licence", "msigdb_version", "msigdb_date"])
        files[f"{root}/MANIFEST.tsv"] = mtxt.encode()
        os.makedirs(a.extended_out, exist_ok=True)
        zpath = os.path.join(a.extended_out, root + ".zip")
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for name in sorted(files):
                zi = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                z.writestr(zi, files[name])
        print(f"[build] extended pack {zpath} {os.path.getsize(zpath)} bytes sha256 {sha256_file(zpath)}", file=sys.stderr)

    n_core = sum(len(by_coll[c]) for c in core_list)
    print(f"[build] core sets {n_core}; extended {sum(1 for n in kind if kind[n]=='extended')}; medicus "
          f"{sum(1 for n in kind if kind[n]=='medicus')}; excluded {sum(excluded.values())}", file=sys.stderr)


if __name__ == "__main__":
    main()
