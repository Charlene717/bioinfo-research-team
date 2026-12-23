#!/usr/bin/env python3
"""resolve_genesets.py - give an analysis the gene-set GMT(s) it needs, from the best available source, with provenance.

Resolution order, per requested collection (first hit wins; nothing is ever substituted by a different collection):
  1  user-supplied file         --user-gmt [COLLECTION=]PATH   (repeatable)
  2  fresh download             --fresh VERSION   (e.g. 2026.3; skipped with --offline; falls back with a warning)
  3  extended pack              cache dir or --extended-url / $GENESET_LIBRARY_EXTENDED_URL (skipped download with --offline)
  4  bundled core               <skill>/data/<species>/v<version>/core/  (sha256 checked against MANIFEST.tsv)

  python3 resolve_genesets.py --species human --out gmt/ [--collections H REACTOME GO_BP] [--id-type symbols|entrez]
                              [--user-gmt H=my.gmt] [--fresh 2026.3] [--offline] [--max-age-days 365] [--list]

Default collections (none given): H, C2_CP_REACTOME, C5_GO_BP.
Writes <out>/<collection>.<tag>.<symbols|entrez>.gmt and <out>/geneset_provenance.tsv
(collection, species, id_type, msigdb_version, msigdb_date, source_tier, source, sha256_source, sha256_output,
n_sets, licence, resolved_utc, age_days, warning).  Exit 0 = all resolved; 2 = something unavailable (nothing written).
Standard library only.
"""
import argparse, datetime, gzip, hashlib, io, os, re, sys, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
DATA = os.path.join(SKILL, "data")

# The owner publishes the extended pack as a release asset; put its URL here (or export the env var).
# Left empty on purpose: nothing is downloaded unless a URL is configured.
DEFAULT_EXTENDED_URL = ""
# Official per-collection release files (no login); the template is NOT verified from the build machine.
FRESH_URL = "https://data.broadinstitute.org/gsea-msigdb/msigdb/release/{ver}.{sp}/{file}"
DEFAULT_COLLECTIONS = {"human": ["H", "C2_CP_REACTOME", "C5_GO_BP"], "mouse": ["MH", "M2_CP_REACTOME", "M5_GO_BP"]}
NOT_REDISTRIBUTABLE = ("KEGG_LEGACY", "BIOCARTA")
SUF = {"human": "Hs", "mouse": "Mm"}
TIERS = ("1_user", "2_fresh_download", "3_extended_pack", "4_bundled_core")


class Unavailable(Exception):
    pass


def norm(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").upper()


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def gunzip(b):
    return gzip.decompress(b).decode("utf-8")


def read_tsv(text):
    rows = [l.split("\t") for l in text.splitlines() if l]
    return [dict(zip(rows[0], r)) for r in rows[1:]]


def newest_version(species):
    d = os.path.join(DATA, species)
    if not os.path.isdir(d):
        return None
    vs = [v[1:] for v in os.listdir(d) if re.fullmatch(r"v\d+(\.\d+)*", v)]
    return max(vs, key=lambda v: [int(x) for x in v.split(".")]) if vs else None


def parse_date(s):
    for f in ("%b %d, %Y", "%b %Y"):
        try:
            return datetime.datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def parse_gmt_text(text):
    out = []
    for l in text.splitlines():
        p = l.split("\t")
        if len(p) >= 3:
            out.append((p[0], p[1], [g for g in p[2:] if g]))
    return out


def is_entrez(sets):
    genes = [g for _, _, gs in sets[:50] for g in gs[:20]]
    return bool(genes) and all(g.isdigit() for g in genes)


class Library:
    def __init__(self, species, version):
        self.species, self.version = species, version
        self.vdir = os.path.join(DATA, species, "v" + version) if version else None
        self.manifest, self.known = {}, {}
        self.vname, self.vdate = (f"{version}.{SUF[species]}" if version else "NA"), "NA"
        self._gid = None
        if self.vdir and os.path.isdir(self.vdir):
            for r in read_tsv(open(os.path.join(self.vdir, "MANIFEST.tsv"), encoding="utf-8").read()):
                self.manifest[r["path"]] = r
                self.vname, self.vdate = r["msigdb_version"], r["msigdb_date"]
            meta = gunzip(open(os.path.join(self.vdir, "geneset_metadata.tsv.gz"), "rb").read())
            for r in read_tsv(meta):
                self.known[r["collection"]] = r["pack"]

    def gene_ids(self):
        if self._gid is None:
            rows = read_tsv(gunzip(self.read_verified("gene_ids.tsv.gz")))
            self._gid = {r["symbol"]: r["ncbi_gene_id"] for r in rows}
        return self._gid

    def read_verified(self, rel):
        p = os.path.join(self.vdir, rel)
        b = open(p, "rb").read()
        want = self.manifest.get(rel, {}).get("sha256")
        if want != sha256_bytes(b):
            raise Unavailable(f"{rel}: sha256 does not match MANIFEST.tsv (file changed or corrupted); refusing to use it")
        return b

    def canonical(self, req, extra=()):
        """Map a user's collection spelling to a canonical collection name (or None)."""
        names = set(self.known) | set(extra)
        n = norm(req)
        by_norm = {norm(c): c for c in names}
        if n in by_norm:
            return by_norm[n]
        if n == "HALLMARK":
            return next((c for c in names if c in ("H", "MH")), None)
        hits = [c for k, c in by_norm.items() if k.endswith("_" + n)]
        return hits[0] if len(hits) == 1 else None


def pack_candidates(cache, species, version):
    root = f"geneset-library-extended-{species}-v{version}"
    return os.path.join(cache, root + ".zip"), os.path.join(cache, root)


class ExtendedPack:
    def __init__(self, path_zip, path_dir):
        self.z = zipfile.ZipFile(path_zip) if os.path.isfile(path_zip) else None
        self.d = path_dir if os.path.isdir(path_dir) else None
        self.ok = bool(self.z or self.d)
        self.src = path_zip if self.z else path_dir
        self.root = os.path.basename(path_dir)
        self.manifest = {}
        if self.ok:
            for r in read_tsv(self._read("MANIFEST.tsv").decode("utf-8")):
                self.manifest[r["path"]] = r

    def _read(self, rel):
        if self.z:
            return self.z.read(f"{self.root}/{rel}")
        return open(os.path.join(self.d, rel), "rb").read()

    def find(self, collection):
        return next((r for r in self.manifest.values() if r["collection"] == collection and r["path"].endswith(".gmt.gz")), None)

    def read_verified(self, rel):
        b = self._read(rel)
        if self.manifest[rel]["sha256"] != sha256_bytes(b):
            raise Unavailable(f"extended pack file {rel}: sha256 does not match the pack's MANIFEST.tsv")
        return b


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "geneset-library-resolver"})
    with urllib.request.urlopen(req, timeout=120) as r:
        b = r.read()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    open(tmp, "wb").write(b)
    os.replace(tmp, dest)
    return b


def fresh_filename(coll, ver, sp, idt):
    c = coll.lower().replace(":", ".")
    if coll in ("H", "MH", "C1", "C6", "C8", "C9", "M1", "M8"):
        c += ".all"
    return f"{c}.v{ver}.{SUF[sp]}.{idt}.gmt"


def convert(sets, lib, want):
    """Convert gene ids between symbols and entrez with the library's gene_ids table. Returns (sets, n_dropped)."""
    have_entrez = is_entrez(sets)
    if have_entrez == (want == "entrez"):
        return sets, 0
    gid = lib.gene_ids()
    if not have_entrez:
        mp = gid
    else:
        mp = {v: k for k, v in gid.items()}
    out, dropped = [], 0
    for n, d, gs in sets:
        m = [mp[g] for g in gs if g in mp]
        dropped += len(gs) - len(m)
        out.append((n, d, m))
    return out, dropped


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--species", choices=sorted(SUF), default="human")
    ap.add_argument("--collections", nargs="*", help="e.g. H REACTOME GO_BP (default: H C2_CP_REACTOME C5_GO_BP)")
    ap.add_argument("--id-type", choices=["symbols", "entrez"], default="symbols")
    ap.add_argument("--user-gmt", action="append", default=[], metavar="[COLLECTION=]PATH")
    ap.add_argument("--fresh", metavar="VERSION", help="try to download this MSigDB release first (e.g. 2026.3)")
    ap.add_argument("--offline", action="store_true", help="never touch the network")
    ap.add_argument("--version", help="bundled version to use (default: newest bundled)")
    ap.add_argument("--max-age-days", type=int, default=365, help="warn when the MSigDB release is older than this")
    ap.add_argument("--cache-dir", default=os.environ.get("GENESET_LIBRARY_CACHE") or os.path.expanduser("~/.cache/geneset-library"))
    ap.add_argument("--extended-url", default=os.environ.get("GENESET_LIBRARY_EXTENDED_URL") or DEFAULT_EXTENDED_URL)
    ap.add_argument("--extended-sha256", default=os.environ.get("GENESET_LIBRARY_EXTENDED_SHA256", ""),
                    help="expected sha256 of the extended zip (optional; file-level checks use the pack MANIFEST)")
    ap.add_argument("--out", help="output directory")
    ap.add_argument("--list", action="store_true", help="list what can be resolved and exit")
    ap.add_argument("--today", help=argparse.SUPPRESS)
    a = ap.parse_args()

    sp = a.species
    ver = a.version or newest_version(sp)
    lib = Library(sp, ver)
    today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
    zpath, dpath = pack_candidates(a.cache_dir, sp, ver or "")
    pack = ExtendedPack(zpath, dpath) if ver else None
    if ver and not (pack and pack.ok) and a.extended_url and not a.offline and not a.list:
        pass  # downloaded lazily, only if a requested collection needs it

    if a.list:
        print(f"species={sp} bundled_version={ver or 'NONE'} extended_pack={'present: ' + pack.src if pack and pack.ok else 'not in cache'}")
        for c, k in sorted(lib.known.items()):
            print(f"{c}\t{k}\t{'available' if k == 'core' or (pack and pack.ok) else 'needs extended pack'}")
        return 0

    if not a.out:
        ap.error("--out is required")
    named, unnamed = {}, []
    for u in a.user_gmt:
        k, _, p = u.partition("=") if "=" in u else ("", "", u)
        if not os.path.isfile(p):
            sys.exit(f"--user-gmt file not found: {p}")
        if k:
            named[norm(k)] = p
        else:
            unnamed.append(p)
    colls = a.collections if a.collections is not None else ([] if (a.user_gmt) else DEFAULT_COLLECTIONS[sp])
    colls = list(colls) + [k for k in named if not any(norm(c) == k for c in colls)]
    if not colls and not unnamed:
        ap.error("nothing to resolve")

    seen = set()
    results, problems = [], []   # results: dict per collection

    def need_pack():
        nonlocal pack
        if pack and pack.ok:
            return pack
        if a.extended_url and not a.offline:
            try:
                b = download(a.extended_url, zpath)
                if a.extended_sha256 and sha256_bytes(b) != a.extended_sha256:
                    os.remove(zpath)
                    raise Unavailable("downloaded extended pack does not match the expected sha256; discarded")
                pack = ExtendedPack(zpath, dpath)
                return pack
            except Unavailable:
                raise
            except Exception as e:
                raise Unavailable(f"could not download the extended pack from the configured URL ({type(e).__name__}: {e})")
        return None

    for req in colls:
        if any(x in norm(req) for x in NOT_REDISTRIBUTABLE):
            problems.append(f"{req}: not redistributable here (KEGG_LEGACY / BIOCARTA licences). Supply your own file with "
                            f"--user-gmt {req}=<file.gmt>")
            continue
        canon = lib.canonical(req, extra=[r["collection"] for r in (pack.manifest.values() if pack and pack.ok else [])
                                           if r["collection"] != "NA"])
        label = canon or req
        if canon and canon in seen:
            continue
        seen.add(canon)
        warn, res = [], None
        # tier 1: user file (matched by collection spelling, or an unnamed file used for the request of the same stem)
        for key, p in named.items():
            if key == norm(req) or (canon and key == norm(canon)):
                res = dict(tier=TIERS[0], source=os.path.abspath(p), text=open(p, encoding="utf-8").read(), version="NA", date="NA",
                           licence="user-supplied (not checked)", name=norm(req))
                break
        # tier 2: fresh download
        if res is None and a.fresh and not a.offline and canon:
            url = FRESH_URL.format(ver=a.fresh, sp=SUF[sp], file=fresh_filename(canon, a.fresh, sp, a.id_type))
            try:
                b = download(url, os.path.join(a.cache_dir, "fresh", os.path.basename(url)))
                res = dict(tier=TIERS[1], source=url, text=b.decode("utf-8"), version=f"{a.fresh}.{SUF[sp]}", date="NA",
                           licence="see MSigDB licence terms (CC BY 4.0 unless the collection says otherwise)", name=canon)
            except Exception as e:
                warn.append(f"fresh download failed ({type(e).__name__}: {e}); falling back to the next source")
        # tier 3 / 4: library
        if res is None:
            if not canon:
                problems.append(f"{req}: unknown collection for {sp} {ver or '(no bundled version)'}; use --list, or supply --user-gmt")
                continue
            pk = lib.known.get(canon)
            try:
                if pk == "core":
                    fn = next(r["path"] for r in lib.manifest.values() if r["collection"] == canon and r["path"].startswith("core/"))
                    b = lib.read_verified(fn)
                    res = dict(tier=TIERS[3], source=os.path.join(lib.vdir, fn), text=gunzip(b), version=lib.vname, date=lib.vdate,
                               licence=lib.manifest[fn]["licence"], name=canon, sha_src=sha256_bytes(b))
                else:
                    pkk = need_pack()
                    r = pkk.find(canon) if pkk else None
                    if r is None:
                        problems.append(f"{req} ({canon}): lives in the extended pack, which is not available "
                                        f"(looked for {zpath} / {dpath}" + (", download skipped: --offline" if a.offline else
                                        "; no URL configured: set GENESET_LIBRARY_EXTENDED_URL" if not a.extended_url else "") + ")")
                        continue
                    b = pkk.read_verified(r["path"])
                    res = dict(tier=TIERS[2], source=f"{pkk.src}!{r['path']}", text=gunzip(b), version=r["msigdb_version"],
                               date=r["msigdb_date"], licence=r["licence"], name=canon, sha_src=sha256_bytes(b))
            except Unavailable as e:
                problems.append(f"{req} ({canon}): {e}")
                continue
        res.setdefault("sha_src", sha256_bytes(res["text"].encode("utf-8")))
        res.update(label=label, warn=warn)
        results.append(res)

    for p in unnamed:
        results.append(dict(tier=TIERS[0], source=os.path.abspath(p), text=open(p, encoding="utf-8").read(), version="NA", date="NA",
                            licence="user-supplied (not checked)", name=norm(os.path.splitext(os.path.basename(p))[0]),
                            label=os.path.basename(p), warn=[]))
    for r in results:
        r.setdefault("sha_src", sha256_bytes(r["text"].encode("utf-8")))
    if problems:
        print("ERROR: not all requested collections are available; nothing was written and nothing was substituted:", file=sys.stderr)
        for p in problems:
            print("  - " + p, file=sys.stderr)
        return 2

    os.makedirs(a.out, exist_ok=True)
    prov = []
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for r in results:
        sets = parse_gmt_text(r["text"])
        sets, dropped = convert(sets, lib, a.id_type) if lib.vdir else ((sets, 0) if is_entrez(sets) == (a.id_type == 'entrez') else sys.exit('cannot convert ids: no bundled library for this species'))
        if dropped:
            r["warn"].append(f"{dropped} ids had no counterpart in gene_ids.tsv.gz and were dropped")
        out_text = "".join("\t".join([n, d] + gs) + "\n" for n, d, gs in sets)
        tag = (lib.vname if r["tier"] in (TIERS[2], TIERS[3]) else r["version"]).replace(" ", "")
        if r["tier"] == TIERS[0]:
            tag = "user"
        fn = f"{r['name'].replace(':', '_')}.{tag}.{a.id_type}.gmt"
        open(os.path.join(a.out, fn), "w", encoding="utf-8").write(out_text)
        d = parse_date(r["date"]) if r["date"] != "NA" else None
        age = (today - d).days if d else None
        if age is not None and age > a.max_age_days:
            r["warn"].append(f"release is {age} days old (> {a.max_age_days}); check whether a newer MSigDB release exists and ask the user")
        if r["tier"] == TIERS[0]:
            r["warn"].append("user-supplied file: version and licence not verified by this tool")
        if "MEDICUS" in norm(r["name"]):
            r["warn"].append("KEGG MEDICUS is CC BY-SA 4.0: derivatives you redistribute must carry the same licence")
        prov.append([r["name"], sp, a.id_type, r["version"], r["date"], r["tier"], r["source"], r["sha_src"],
                     sha256_bytes(out_text.encode("utf-8")), len(sets), r["licence"], now, "NA" if age is None else age,
                     " | ".join(r["warn"]) or "NA"])
        print(f"[{r['tier']}] {r['name']:20s} {len(sets):6d} sets  {r['version']}  -> {fn}", file=sys.stderr)
        for w in r["warn"]:
            print(f"  WARNING: {w}", file=sys.stderr)
    hdr = ["collection", "species", "id_type", "msigdb_version", "msigdb_date", "source_tier", "source", "sha256_source",
           "sha256_output", "n_sets", "licence", "resolved_utc", "age_days", "warning"]
    with open(os.path.join(a.out, "geneset_provenance.tsv"), "w", encoding="utf-8") as f:
        f.write("\t".join(hdr) + "\n")
        for row in prov:
            f.write("\t".join(str(x) for x in row) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
