"""Tests for the geneset-library skill.  Run: python3 -m pytest skills/geneset-library/tests -q
Optional cross-checks against the original release files:
  MSIGDB_JSON=/path/msigdb_v2026_2_Hs.json  MSIGDB_ENTREZ_GMT=/path/msigdb.v2026.2.Hs.entrez.gmt
"""
import csv, gzip, hashlib, importlib.util, io, json, os, re, shutil, subprocess, sys, zipfile
import pytest

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VDIR = os.path.join(SKILL, "data", "human", "v2026.2")
SCRIPTS = os.path.join(SKILL, "scripts")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


def tsv_rows(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def gmt_sets(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [l.rstrip("\n").split("\t") for l in f]


def run(script, *args, env=None, cwd=None):
    e = dict(os.environ)
    e.update(env or {})
    return subprocess.run([sys.executable, "-I", os.path.join(cwd or SCRIPTS, script) if cwd else os.path.join(SCRIPTS, script), *args],
                          capture_output=True, text=True, env=e)


EXPECTED = {"H": 50, "C2:CP:REACTOME": 1867, "C5:GO:BP": 6905, "C5:GO:CC": 1094, "C5:GO:MF": 1918,
            "C2:CP:WIKIPATHWAYS": 927, "C2:CP:PID": 196, "C2:CP": 19, "C6": 189, "C8": 866, "C4:3CA": 148}


# ------------------------------------------------------------------ manifest, counts, determinism
def test_manifest_hashes():
    rows = tsv_rows(os.path.join(VDIR, "MANIFEST.tsv"))
    assert rows
    listed = set()
    for r in rows:
        p = os.path.join(VDIR, r["path"])
        b = open(p, "rb").read()
        assert len(b) == int(r["bytes"]), r["path"]
        assert hashlib.sha256(b).hexdigest() == r["sha256"], r["path"]
        listed.add(r["path"])
    on_disk = {os.path.relpath(os.path.join(d, f), VDIR).replace(os.sep, "/")
               for d, _, fs in os.walk(VDIR) for f in fs} - {"MANIFEST.tsv"}
    assert listed == on_disk, "files not in MANIFEST or MANIFEST rows without files"


def test_core_set_counts_and_sorted_deterministic_gzip():
    for coll, n in EXPECTED.items():
        p = os.path.join(VDIR, "core", f"{coll.replace(':', '_')}.v2026.2.Hs.symbols.gmt.gz")
        raw = open(p, "rb").read()
        assert raw[4:8] == b"\x00\x00\x00\x00", "gzip mtime must be 0"
        sets = gmt_sets(p)
        assert len(sets) == n, coll
        names = [s[0] for s in sets]
        assert names == sorted(names)
        assert all(len(s) >= 3 for s in sets)


def test_counts_match_json_if_available():
    j = os.environ.get("MSIGDB_JSON")
    if not j or not os.path.exists(j):
        pytest.skip("MSIGDB_JSON not set")
    data = json.load(open(j))
    for coll, n in EXPECTED.items():
        assert sum(1 for v in data.values() if v["collection"] == coll) == n
        names = {s[0]: s[2:] for s in gmt_sets(os.path.join(VDIR, "core", f"{coll.replace(':', '_')}.v2026.2.Hs.symbols.gmt.gz"))}
        for k, genes in names.items():
            assert set(genes) == set(data[k]["geneSymbols"])


# ------------------------------------------------------------------ licence filter
def repo_root():
    p = SKILL
    while p != os.path.dirname(p):
        if os.path.isdir(os.path.join(p, ".git")):
            return p
        p = os.path.dirname(p)
    return os.path.dirname(os.path.dirname(SKILL))   # plugin root


BAD_NAME = re.compile(r"(^|\t)(BIOCARTA_|KEGG_(?!MEDICUS))")
BAD_COLL = re.compile(r"KEGG_LEGACY|:BIOCARTA|\bBIOCARTA\t|\tBIOCARTA\b")


def test_no_restricted_collections_anywhere_in_repo():
    root = repo_root()
    checked = 0
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in (".git", "dist", "node_modules", "private")]
        for f in files:
            if not re.search(r"\.(gmt|tsv|csv)(\.gz)?$", f):
                continue
            p = os.path.join(d, f)
            op = gzip.open if p.endswith(".gz") else open
            with op(p, "rt", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    assert not BAD_NAME.search(line), f"{p}: restricted set name {line[:60]!r}"
                    assert not BAD_COLL.search(line), f"{p}: restricted collection {line[:60]!r}"
            checked += 1
    assert checked >= 8


def test_no_medicus_in_core():
    for r in tsv_rows(os.path.join(VDIR, "MANIFEST.tsv")):
        assert "MEDICUS" not in r["path"].upper() and "MEDICUS" not in r["collection"].upper()
        assert r["licence"] == "CC-BY-4.0"
    for r in tsv_rows(os.path.join(VDIR, "geneset_metadata.tsv.gz")):
        assert "MEDICUS" not in r["collection"] and "MEDICUS" not in r["standard_name"]
        assert r["licence"] == "CC-BY-4.0"
    for r in tsv_rows(os.path.join(VDIR, "hierarchy", "collection.tsv.gz")):
        assert "MEDICUS" not in r["collection"]


def test_metadata_columns_and_packs():
    rows = tsv_rows(os.path.join(VDIR, "geneset_metadata.tsv.gz"))
    assert list(rows[0]) == ["standard_name", "collection", "systematic_name", "exact_source", "external_details_url",
                              "description_brief", "pmid", "licence", "n_genes", "pack"]
    assert len(rows) == 14179 + 19645
    assert {r["pack"] for r in rows} == {"core", "extended"}
    assert sum(1 for r in rows if r["pack"] == "core") == sum(EXPECTED.values())


# ------------------------------------------------------------------ hierarchy
def test_hierarchy_columns_and_coverage_numbers():
    cols = ["standard_name", "collection", "layer_level", "theme_id", "theme_name", "is_primary", "source", "source_version"]
    meta = {}
    for r in tsv_rows(os.path.join(VDIR, "geneset_metadata.tsv.gz")):
        meta.setdefault(r["collection"], set()).add(r["standard_name"])
    cov = {(r["source"], r["collection"]): r for r in tsv_rows(os.path.join(VDIR, "hierarchy", "HIERARCHY_COVERAGE.tsv"))}
    go = ["C5:GO:BP", "C5:GO:CC", "C5:GO:MF"]
    for fn, colls in [("hallmark.tsv", ["H"]), ("go_slim_generic.tsv.gz", go), ("go_top_branch.tsv.gz", go)]:
        rows = tsv_rows(os.path.join(VDIR, "hierarchy", fn))
        assert list(rows[0]) == cols
        for c in colls:
            rs = [r for r in rows if r["collection"] == c]
            names = {r["standard_name"] for r in rs}
            assert names == meta[c], "every set of the collection must appear (UNASSIGNED rows included)"
            prim = {}
            for r in (x for x in rs if x["layer_level"] == "1"):
                prim[r["standard_name"]] = prim.get(r["standard_name"], 0) + int(r["is_primary"])
            assert set(prim.values()) == {1}, "exactly one primary per set"
            un = {r["standard_name"] for r in rs if r["theme_id"] == "UNASSIGNED"}
            src = cov[("hallmark_paper_Liberzon2015_Table1" if fn == "hallmark.tsv" else fn.split(".")[0], c)]
            assert int(src["n_sets"]) == len(meta[c])
            assert int(src["n_unassigned"]) == len(un)
            assert int(src["n_mapped"]) == len(meta[c]) - len(un)
    h = tsv_rows(os.path.join(VDIR, "hierarchy", "hallmark.tsv"))
    assert len(h) == 50 and len({r["theme_id"] for r in h}) == 8 and not any(r["theme_id"] == "UNASSIGNED" for r in h)
    src = open(os.path.join(VDIR, "hierarchy", "HIERARCHY_SOURCES.tsv")).read()
    assert "go-edit.obo" in src and "editors" in src


def test_reactome_absence_is_declared_not_hidden():
    p = os.path.join(VDIR, "hierarchy", "reactome.tsv.gz")
    cov = [r for r in tsv_rows(os.path.join(VDIR, "hierarchy", "HIERARCHY_COVERAGE.tsv")) if r["source"] == "reactome"]
    assert cov
    if not os.path.exists(p):
        assert cov[0]["n_mapped"] == "0" and "NOT OBTAINED" in open(os.path.join(VDIR, "hierarchy", "HIERARCHY_SOURCES.tsv")).read()


def test_reactome_mapping_logic_on_fixture(tmp_path):
    b = load("build_library")
    (tmp_path / "p.txt").write_text("\n".join([
        "R-HSA-1\tTop A\tHomo sapiens", "R-HSA-2\tTop B\tHomo sapiens", "R-HSA-10\tSecond A1\tHomo sapiens",
        "R-HSA-11\tSecond B1\tHomo sapiens", "R-HSA-100\tLeaf multi\tHomo sapiens", "R-HSA-101\tLeaf single\tHomo sapiens",
        "R-HSA-3\tTop C only\tHomo sapiens"]) + "\n")
    (tmp_path / "r.txt").write_text("\n".join([
        "R-HSA-1\tR-HSA-10", "R-HSA-2\tR-HSA-11", "R-HSA-10\tR-HSA-100", "R-HSA-11\tR-HSA-100", "R-HSA-10\tR-HSA-101"]) + "\n")
    names, par, chi = b.parse_reactome(str(tmp_path / "p.txt"), str(tmp_path / "r.txt"))
    rows, unm = b.reactome_rows([("MULTI", "C", "R-HSA-100"), ("SINGLE", "C", "R-HSA-101"), ("TOP", "C", "R-HSA-3"),
                                 ("GONE", "C", "R-HSA-999")], names, par, chi)
    multi = [r for r in rows if r[0] == "MULTI" and r[2] == 1]
    assert {r[3] for r in multi} == {"R-HSA-1", "R-HSA-2"} and sum(r[5] for r in multi) == 1      # all parents kept, one primary
    assert [r[3] for r in multi if r[5]] == ["R-HSA-1"]                                          # tie -> lowest numeric id
    assert {r[3] for r in rows if r[0] == "MULTI" and r[2] == 2} == {"R-HSA-10", "R-HSA-11"}
    assert [r[3] for r in rows if r[0] == "SINGLE" and r[2] == 1] == ["R-HSA-1"]
    assert [r[3] for r in rows if r[0] == "TOP"] == ["R-HSA-3"]
    assert unm == [("GONE", "C", "R-HSA-999", "pathway id not in this Reactome release")]


def test_go_slim_mapping_logic_on_fixture(tmp_path):
    b = load("build_library")
    obo = """format-version: 1.2

[Term]
id: GO:0008150
name: biological_process
namespace: biological_process
subset: goslim_generic

[Term]
id: GO:0000001
name: slim parent
namespace: biological_process
subset: goslim_generic
is_a: GO:0008150

[Term]
id: GO:0000002
name: slim child
namespace: biological_process
subset: goslim_generic
is_a: GO:0000001

[Term]
id: GO:0000003
name: other slim
namespace: biological_process
subset: goslim_generic
is_a: GO:0008150

[Term]
id: GO:0000010
name: leaf
namespace: biological_process
alt_id: GO:0000011
is_a: GO:0000002 {source="x"} ! slim child
relationship: part_of GO:0000003 ! other slim

[Term]
id: GO:0000020
name: orphan
namespace: biological_process
is_a: GO:0008150

[Term]
id: GO:0000030
name: gone
namespace: biological_process
is_obsolete: true
"""
    (tmp_path / "t.obo").write_text(obo)
    terms, alt = b.parse_obo(str(tmp_path / "t.obo"))
    rows, unm = b.go_slim_rows([("A", "C", "GO:0000010"), ("B", "C", "GO:0000011"), ("O", "C", "GO:0000020"),
                                ("X", "C", "GO:0000030"), ("Z", "C", "GO:9999999")], terms, alt)
    a = {(r[3], r[5]) for r in rows if r[0] == "A"}
    assert a == {("GO:0000002", 1), ("GO:0000003", 0)}      # most specific slim terms only (parent GO:0000001 dropped); nearest primary
    assert {r[3] for r in rows if r[0] == "B"} == {"GO:0000002", "GO:0000003"}   # alt_id resolved
    assert {u[0] for u in unm} == {"O", "X", "Z"}


# ------------------------------------------------------------------ entrez conversion
def test_entrez_conversion_first_genes(tmp_path):
    r = run("resolve_genesets.py", "--out", str(tmp_path), "--collections", "H", "--id-type", "entrez", "--offline")
    assert r.returncode == 0, r.stderr
    f = next(p for p in os.listdir(tmp_path) if p.endswith("entrez.gmt"))
    line = next(l for l in open(tmp_path / f) if l.startswith("HALLMARK_APOPTOSIS\t"))
    assert line.split("\t")[2:6] == ["118", "150209", "56172", "301"]     # ADD1 AIFM3 ANKH ANXA1


def test_entrez_conversion_matches_official_if_available(tmp_path):
    e = os.environ.get("MSIGDB_ENTREZ_GMT")
    if not e or not os.path.exists(e):
        pytest.skip("MSIGDB_ENTREZ_GMT not set")
    official = {l.split("\t")[0]: l.rstrip("\n").split("\t")[2:] for l in open(e)}
    colls = [c.replace(":", "_") for c in EXPECTED]
    r = run("resolve_genesets.py", "--out", str(tmp_path), "--collections", *colls, "--id-type", "entrez", "--offline")
    assert r.returncode == 0, r.stderr
    n = 0
    for f in os.listdir(tmp_path):
        if f.endswith("entrez.gmt"):
            for l in open(tmp_path / f):
                p = l.rstrip("\n").split("\t")
                assert official[p[0]] == p[2:], p[0]
                n += 1
    assert n == sum(EXPECTED.values())


# ------------------------------------------------------------------ resolution order
def test_default_collections_and_provenance(tmp_path):
    r = run("resolve_genesets.py", "--out", str(tmp_path), "--offline", "--today", "2026-12-22")
    assert r.returncode == 0, r.stderr
    prov = tsv_rows(str(tmp_path / "geneset_provenance.tsv"))
    assert [p["collection"] for p in prov] == ["H", "C2:CP:REACTOME", "C5:GO:BP"]
    assert all(p["source_tier"] == "4_bundled_core" and p["licence"] == "CC-BY-4.0" and len(p["sha256_output"]) == 64 for p in prov)
    assert all(p["msigdb_version"] == "2026.2.Hs" and p["msigdb_date"] == "Oct 15, 2026" for p in prov)


def test_age_warning(tmp_path):
    r = run("resolve_genesets.py", "--out", str(tmp_path), "--collections", "H", "--offline", "--today", "2028-01-01")
    assert r.returncode == 0 and "days old" in r.stderr
    assert "days old" in tsv_rows(str(tmp_path / "geneset_provenance.tsv"))[0]["warning"]


def test_user_file_wins_over_bundled(tmp_path):
    mine = tmp_path / "mine.gmt"
    mine.write_text("MY_SET\tna\tTP53\tMYC\n")
    r = run("resolve_genesets.py", "--out", str(tmp_path / "o"), "--collections", "H", "--user-gmt", f"H={mine}", "--offline")
    assert r.returncode == 0, r.stderr
    p = tsv_rows(str(tmp_path / "o" / "geneset_provenance.tsv"))
    assert p[0]["source_tier"] == "1_user" and p[0]["n_sets"] == "1"
    # an unnamed user file and no --collections: only the user file, defaults are not added
    r = run("resolve_genesets.py", "--out", str(tmp_path / "o2"), "--user-gmt", str(mine), "--offline")
    assert r.returncode == 0 and len(tsv_rows(str(tmp_path / "o2" / "geneset_provenance.tsv"))) == 1


def test_unavailable_collection_fails_loudly_and_writes_nothing(tmp_path):
    cache = tmp_path / "empty-cache"
    r = run("resolve_genesets.py", "--out", str(tmp_path / "o"), "--collections", "H", "C7_IMMUNESIGDB", "--offline",
            "--cache-dir", str(cache))
    assert r.returncode == 2 and "extended pack" in r.stderr and "nothing was substituted" in r.stderr
    assert not (tmp_path / "o").exists()
    r = run("resolve_genesets.py", "--out", str(tmp_path / "o"), "--collections", "KEGG_LEGACY", "--offline")
    assert r.returncode == 2 and "not redistributable" in r.stderr
    r = run("resolve_genesets.py", "--out", str(tmp_path / "o"), "--collections", "H", "--species", "mouse", "--offline")
    assert r.returncode == 2


def make_pack(path):
    root = "geneset-library-extended-human-v2026.2"
    gmt = ("C9_FAKE.gmt.gz", gzip.compress(b"EXT_SET\tna\tTP53\n", mtime=0))
    man = "path\tbytes\tsha256\tn_sets\tcollection\tlicence\tmsigdb_version\tmsigdb_date\n" \
          f"gmt/C9.v2026.2.Hs.symbols.gmt.gz\t{len(gmt[1])}\t{hashlib.sha256(gmt[1]).hexdigest()}\t1\tC9\tCC-BY-4.0\t2026.2.Hs\tOct 15, 2026\n"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(f"{root}/MANIFEST.tsv", man)
        z.writestr(f"{root}/gmt/C9.v2026.2.Hs.symbols.gmt.gz", gmt[1])


def test_extended_pack_from_cache_is_tier3(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    make_pack(cache / "geneset-library-extended-human-v2026.2.zip")
    r = run("resolve_genesets.py", "--out", str(tmp_path / "o"), "--collections", "H", "C9", "--offline", "--cache-dir", str(cache))
    assert r.returncode == 0, r.stderr
    tiers = {p["collection"]: p["source_tier"] for p in tsv_rows(str(tmp_path / "o" / "geneset_provenance.tsv"))}
    assert tiers == {"H": "4_bundled_core", "C9": "3_extended_pack"}


def test_tampered_bundle_is_refused(tmp_path):
    skill = tmp_path / "skill"
    shutil.copytree(SKILL, skill, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    f = skill / "data" / "human" / "v2026.2" / "core" / "H.v2026.2.Hs.symbols.gmt.gz"
    f.write_bytes(f.read_bytes() + b"x")
    r = subprocess.run([sys.executable, "-I", str(skill / "scripts" / "resolve_genesets.py"), "--out", str(tmp_path / "o"),
                        "--collections", "H", "--offline"], capture_output=True, text=True)
    assert r.returncode == 2 and "sha256" in r.stderr


# ------------------------------------------------------------------ annotate_themes
def test_annotate_never_drops_rows_and_reports_unassigned(tmp_path):
    t = tmp_path / "res.csv"
    t.write_text("gene_set,NES\nHALLMARK_APOPTOSIS,1.5\nGOBP_SINGLE_STRAND_BREAK_REPAIR,1\nNOT_A_SET,2\nGLI1_UP.V1_DN,1\n")
    out = tmp_path / "o.csv"
    r = run("annotate_themes.py", "--results", str(t), "--set-col", "gene_set", "--out", str(out))
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader(open(out)))
    assert [x["gene_set"] for x in rows] == ["HALLMARK_APOPTOSIS", "GOBP_SINGLE_STRAND_BREAK_REPAIR", "NOT_A_SET", "GLI1_UP.V1_DN"]
    assert rows[0]["theme_id"] == "hallmark_pathway" and rows[2]["theme_id"] == "UNASSIGNED"
    assert "UNASSIGNED: 1 of 4" in r.stderr and "no row dropped" in r.stderr


def test_go_top_branch_coverage_and_levels():
    rows = tsv_rows(os.path.join(VDIR, "hierarchy", "go_top_branch.tsv.gz"))
    cov = {r["collection"]: r for r in tsv_rows(os.path.join(VDIR, "hierarchy", "HIERARCHY_COVERAGE.tsv")) if r["source"] == "go_top_branch"}
    for c, n in (("C5:GO:BP", 6905), ("C5:GO:CC", 1094), ("C5:GO:MF", 1918)):
        assert int(cov[c]["n_sets"]) == n and int(cov[c]["n_mapped"]) / n >= 0.99, c
    l1 = {}
    for r in rows:
        if r["layer_level"] == "1":
            l1[r["standard_name"]] = l1.get(r["standard_name"], 0) + int(r["is_primary"])
    assert set(l1.values()) == {1}
    roots = {"GO:0008150", "GO:0005575", "GO:0003674"}
    assert not roots & {r["theme_id"] for r in rows}
    assert os.path.exists(os.path.join(VDIR, "hierarchy", "go_top_branch_summary.tsv"))
    assert os.path.exists(os.path.join(VDIR, "hierarchy", "go_obsolete_resolution.tsv"))


def test_go_top_branch_logic_on_fixture(tmp_path):
    b = load("build_library")
    obo = """format-version: 1.2

[Term]
id: GO:0008150
name: biological_process
namespace: biological_process

[Term]
id: GO:0000001
name: branch one
namespace: biological_process
is_a: GO:0008150

[Term]
id: GO:0000002
name: branch two
namespace: biological_process
is_a: GO:0008150

[Term]
id: GO:0000003
name: mid
namespace: biological_process
is_a: GO:0000001

[Term]
id: GO:0000010
name: leaf
namespace: biological_process
is_a: GO:0000003
relationship: part_of GO:0000002

[Term]
id: GO:0000020
name: logically defined
namespace: biological_process
intersection_of: GO:0000002
intersection_of: has_input CHEBI:1

[Term]
id: GO:0000030
name: old
namespace: biological_process
is_obsolete: true
replaced_by: GO:0000010

[Term]
id: GO:0000031
name: old2
namespace: biological_process
is_obsolete: true
consider: GO:0000020

[Term]
id: GO:0000032
name: old3
namespace: biological_process
is_obsolete: true
"""
    f = tmp_path / "t.obo"
    f.write_text(obo)
    terms, alt = b.parse_obo(str(f))
    rows, unm, res = b.go_top_branch_rows([("LEAF", "C", "GO:0000010"), ("OLD", "C", "GO:0000030"), ("OLD2", "C", "GO:0000031"),
                                           ("OLD3", "C", "GO:0000032"), ("LD", "C", "GO:0000020")], terms, alt)
    leaf = [(r[3], r[5]) for r in rows if r[0] == "LEAF" and r[2] == 1]
    assert sorted(leaf) == [("GO:0000001", 1), ("GO:0000002", 0)]       # all parents kept; is_a path beats part_of-only
    assert sorted(r[3] for r in rows if r[0] == "LEAF" and r[2] == 2) == ["GO:0000003", "GO:0000010"]  # leaf is itself a child of branch two
    assert {r[0] for r in rows} == {"LEAF", "OLD", "OLD2", "LD"}
    assert [r[3] for r in rows if r[0] == "LD" and r[2] == 1] == ["GO:0000002"]      # genus counted as is_a
    assert {(x[0], x[3], x[4]) for x in res} == {("OLD", "GO:0000010", "replaced_by"), ("OLD2", "GO:0000020", "consider")}
    assert [u[0] for u in unm] == ["OLD3"]


def test_annotate_go_layer_selectable(tmp_path):
    t = tmp_path / "r.csv"
    t.write_text("gene_set,NES\nGOBP_SINGLE_STRAND_BREAK_REPAIR,1\n")
    for opt, layer in (("slim", "go_slim_generic"), ("top_branch", "go_top_branch")):
        out = tmp_path / f"{opt}.csv"
        r = run("annotate_themes.py", "--results", str(t), "--set-col", "gene_set", "--out", str(out), "--go-layer", opt)
        assert r.returncode == 0 and "UNASSIGNED:" in r.stderr
        assert list(csv.DictReader(open(out)))[0]["theme_layer"] == layer


def test_build_takes_reactome_files_as_arguments():
    r = run("build_library.py", "--help")
    assert "--reactome-pathways" in r.stdout and "--reactome-relation" in r.stdout and "--reactome-release" in r.stdout
    assert "ABSENT" in open(os.path.join(VDIR, "ATTRIBUTION.md")).read() or os.path.exists(os.path.join(VDIR, "hierarchy", "reactome.tsv.gz"))
