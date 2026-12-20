#!/usr/bin/env python3
"""Get the full text of the papers in refs/references.bib, legally, with as little work as possible.

For every entry with a DOI (or PMID) this script
  1. asks Europe PMC whether an open-access copy exists and, if so, downloads the PDF to
     refs/fulltext/<key>.pdf;
  2. optionally asks Unpaywall for another open-access location (needs --email, see below);
  3. lists everything that is NOT open access in refs/fulltext/NEEDED.md, with the DOI link and the
     exact file name to save the PDF under, so that a person with a library subscription can fetch
     them in a few clicks.

It never tries to get around a paywall. Paywalled papers are for you to download through your
institution (campus network, VPN or library proxy) and drop into refs/fulltext/.

  python tools/fetch_fulltext.py                 # check and download what is open access; write NEEDED.md
  python tools/fetch_fulltext.py --open          # also open each missing paper's DOI page in your browser
  python tools/fetch_fulltext.py --only lee2020lineage smith2021x
  python tools/fetch_fulltext.py --doi 10.1038/s41588-020-0636-z
  python tools/fetch_fulltext.py --proxy "https://ezproxy.example.edu/login?url="   # library proxy prefix
  python tools/fetch_fulltext.py --email you@example.org   # also query Unpaywall (it requires an e-mail;
                                                           # run this yourself, the team never supplies one)
  python tools/fetch_fulltext.py --status        # only report which PDFs are present

PDFs in refs/fulltext/ are git-ignored (publisher copyright); NEEDED.md is committed.
Standard library only.
"""
import argparse, json, re, sys, time, urllib.parse, urllib.request, webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIB = ROOT / "refs" / "references.bib"
OUT = ROOT / "refs" / "fulltext"
UA = {"User-Agent": "bioinfo-research-team fetch_fulltext (open-access lookup)"}


def parse_bib(text):
    entries = []
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,(.*?)\n\}\s*(?=@|\Z)", text, re.S):
        body = m.group(3)

        def field(name):
            f = re.search(r"(?:^|[\n,])\s*" + name + r"\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|\"([^\"]*)\"|([^,\s}]+))", body, re.I)
            return re.sub(r"[{}]", "", next(g for g in f.groups() if g is not None)).strip() if f else ""

        doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", field("doi"), flags=re.I)
        entries.append({"key": m.group(2), "doi": doi, "pmid": field("pmid"), "title": re.sub(r"\s+", " ", field("title")),
                        "year": field("year"), "journal": field("journal")})
    return entries


def get_json(url, timeout=30):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # network refused, timeout, bad JSON: treat as "no answer"
        return {"_error": f"{type(e).__name__}: {e}"}


def download_pdf(url, dest, timeout=60):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
            data = r.read()
        if not data.startswith(b"%PDF"):
            return "not a PDF (the server returned a web page)"
        dest.write_bytes(data)
        return None
    except Exception as e:
        return f"{type(e).__name__}: {e}"


def europe_pmc(entry):
    q = f'DOI:"{entry["doi"]}"' if entry["doi"] else f'EXT_ID:{entry["pmid"]} AND SRC:MED'
    j = get_json("https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&resultType=core&pageSize=1&query="
                 + urllib.parse.quote(q))
    if "_error" in j:
        return {"error": j["_error"]}
    res = (j.get("resultList") or {}).get("result") or []
    if not res:
        return {}
    r = res[0]
    info = {"pmcid": r.get("pmcid", ""), "open_access": r.get("isOpenAccess") == "Y", "pmid": r.get("pmid", "")}
    for ft in ((r.get("fullTextUrlList") or {}).get("fullTextUrl") or []):
        if ft.get("documentStyle") == "pdf" and ft.get("availabilityCode") in ("OA", "F"):
            info.setdefault("pdf_urls", []).append(ft.get("url"))
    if info["pmcid"] and info["open_access"]:
        info.setdefault("pdf_urls", []).append(f"https://europepmc.org/backend/ptpmcrender.fcgi?accid={info['pmcid']}&blobtype=pdf")
    return info


def unpaywall(entry, email):
    if not (email and entry["doi"]):
        return []
    j = get_json(f"https://api.unpaywall.org/v2/{urllib.parse.quote(entry['doi'])}?email={urllib.parse.quote(email)}")
    locs = j.get("oa_locations") or []
    return [l["url_for_pdf"] for l in locs if l.get("url_for_pdf")]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", default=[], help="citation keys to process (default: all entries)")
    ap.add_argument("--doi", nargs="*", default=[], help="extra DOIs that are not in the .bib yet")
    ap.add_argument("--open", action="store_true", help="open the DOI page of every missing paper in the browser")
    ap.add_argument("--proxy", default="", help="library proxy prefix put in front of https://doi.org/<doi>")
    ap.add_argument("--email", default="", help="your e-mail, only used for the Unpaywall API")
    ap.add_argument("--status", action="store_true", help="report which PDFs are present; no network")
    a = ap.parse_args()

    entries = parse_bib(BIB.read_text(encoding="utf-8")) if BIB.exists() else []
    for d in a.doi:
        entries.append({"key": re.sub(r"[^A-Za-z0-9]+", "_", d), "doi": d, "pmid": "", "title": "", "year": "", "journal": ""})
    if a.only:
        entries = [e for e in entries if e["key"] in set(a.only)]
    if not entries:
        sys.exit("No entries to process (refs/references.bib is empty or the keys were not found).")
    OUT.mkdir(parents=True, exist_ok=True)

    have, got, needed, problems = [], [], [], []
    for e in entries:
        pdf = OUT / f"{e['key']}.pdf"
        if pdf.exists() and pdf.stat().st_size > 1000:
            have.append(e); continue
        if a.status or not (e["doi"] or e["pmid"]):
            needed.append((e, "no DOI or PMID in the .bib" if not (e["doi"] or e["pmid"]) else "")); continue
        info = europe_pmc(e)
        urls = list(info.get("pdf_urls", [])) + unpaywall(e, a.email)
        err = info.get("error", "")
        ok = False
        for u in urls:
            err = download_pdf(u, pdf)
            if err is None:
                got.append(e); ok = True; break
        if not ok:
            why = "open access according to Europe PMC, but the download failed: " + str(err) if urls else (
                "lookup failed: " + err if err else "not open access (subscription journal)")
            needed.append((e, why))
            if err and not urls: problems.append(e["key"])
        time.sleep(0.34)  # be polite to the APIs

    lines = ["# Full texts still needed", "",
             "Generated by `python tools/fetch_fulltext.py`. These papers are not available as open access (or could not be",
             "downloaded automatically). Please download each PDF through your institution's subscription (campus network, VPN or",
             "library proxy) and save it under the file name shown. Then tell the team the files are in place.", "",
             "Fast way: `python tools/fetch_fulltext.py --open` opens every link below in your browser.", "",
             "| Key | Paper | Link | Save as | Why it is listed |", "|---|---|---|---|---|"]
    for e, why in needed:
        link = (a.proxy + "https://doi.org/" + e["doi"]) if e["doi"] else (f"https://pubmed.ncbi.nlm.nih.gov/{e['pmid']}/" if e["pmid"] else "")
        cite = " ".join(x for x in [e["title"][:90], f"({e['journal']} {e['year']})".replace("( ", "(").replace(" )", ")")] if x.strip("() "))
        lines.append(f"| `{e['key']}` | {cite} | {link} | `refs/fulltext/{e['key']}.pdf` | {why} |")
        if a.open and link:
            webbrowser.open(link); time.sleep(0.8)
    if not needed:
        lines += ["| — | nothing is missing | | | |"]
    (OUT / "NEEDED.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"already present: {len(have)}   downloaded now (open access): {len(got)}   still needed: {len(needed)}")
    for e in got: print(f"  + refs/fulltext/{e['key']}.pdf")
    for e, why in needed: print(f"  ? {e['key']}: {why or 'not checked (--status)'}")
    if problems:
        print("note: some lookups failed (network or API). Run this script on your own computer if the team's machine is restricted.")
    print("list written to refs/fulltext/NEEDED.md")


if __name__ == "__main__":
    main()
