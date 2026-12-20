#!/usr/bin/env python
"""06 - Controls C1 (label join) and C8 (pair identity) as tables with one numeric inequality each.

Run from the project root:  python analysis/06_controls_c1_c8.py [--min-umi 1]

C1  results/tables/c1_label_join.tsv   n_join_mismatches == 0, totals == config expected_cells,
                                       one Patient x Class per Sample.  Also c1_label_counts.tsv (per label).
    Exit code 2 if C1 fails (plan: STOP the whole analysis).
C8  results/tables/c8_pair_identity.tsv   per declared pair: XIST and RPS4Y1/DDX3Y raw-UMI detection status in
                                          both members; `discordant` per pair; summary row with
                                          n_discordant_pairs (rule: == 0).
    Detection is `UMI >= --min-umi` (default 1) in the pseudobulk of ALL cells of the sample. The config pins the
    gene set (gene_sets.PAIR_IDENTITY) but not a detection threshold; the raw UMI counts and CP10K are written
    so the analysts can apply another one. A discordant pair is REPORTED here, never dropped.
    Exit code 0 even if C8 reports discordance: the STOP / re-derive-pairing decision is the analysts'.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from lib.common import OBJECTS, PROCESSED, TABLES, die, load_config, require_root, setup_log  # noqa: E402
from lib.datasets import COHORTS  # noqa: E402


def c1(cfg, log) -> bool:
    parts, counts = [], []
    for c in COHORTS:
        f, g = TABLES / f"c1_label_join_{c}.tsv", TABLES / f"c1_label_counts_{c}.tsv"
        if not f.exists() or not g.exists():
            die(log, f"{f.name} / {g.name} missing; run analysis/02_build_h5ad.py")
        parts.append(pd.read_csv(f, sep="\t"))
        counts.append(pd.read_csv(g, sep="\t", keep_default_na=False))
    j = pd.concat(parts, ignore_index=True)
    max_mis = cfg["controls"]["C1_join_mismatches_max"]
    j["c1_pass"] = ((j.n_join_mismatches <= max_mis) & j.matrix_total_equals_expected
                    & j.annotation_total_equals_expected & (j.n_samples_with_multiple_patient_or_class == 0))
    j.to_csv(TABLES / "c1_label_join.tsv", sep="\t", index=False)
    pd.concat(counts, ignore_index=True).to_csv(TABLES / "c1_label_counts.tsv", sep="\t", index=False)
    for _, r in j.iterrows():
        log.info("C1 %s: matrix=%d annotation=%d matched=%d mismatches=%d pass=%s", r.cohort, r.n_cells_matrix,
                 r.n_cells_annotation, r.n_matched, r.n_join_mismatches, r.c1_pass)
    return bool(j.c1_pass.all())


def c8(cfg, min_umi, log) -> None:
    genes = cfg["gene_sets"]["PAIR_IDENTITY"]
    sheet = pd.read_csv(PROCESSED / "sample_sheet.tsv", sep="\t", keep_default_na=False, na_values=["NA"])
    rows = []
    for c in COHORTS:
        f = OBJECTS / f"pseudobulk_counts_{c}.tsv.gz"
        gf = TABLES / f"pseudobulk_groups_{c}.tsv"
        if not f.exists() or not gf.exists():
            die(log, f"{f.name} / {gf.name} missing; run analysis/04_pseudobulk.py")
        grp = pd.read_csv(gf, sep="\t", keep_default_na=False)
        allg = grp[grp.level == "all"].set_index("group_id")
        hdr = pd.read_csv(f, sep="\t", nrows=0).columns.tolist()
        cols = [h for h in hdr if h in allg.index]
        sub = pd.read_csv(f, sep="\t", usecols=["gene"] + cols, index_col="gene").reindex(genes)
        for gname in genes:
            if sub.loc[gname].isna().all():
                log.warning("[%s] gene %s not found in matrix", c, gname)
        for gid in cols:
            s = allg.loc[gid, "sample"]
            tot = float(allg.loc[gid, "total_umi"])
            r = {"cohort": c, "sample": s, "total_umi": int(tot)}
            for gname in genes:
                v = sub.loc[gname, gid]
                r[f"{gname}_umi"] = int(v) if pd.notna(v) else float("nan")
                r[f"{gname}_cp10k"] = float(v) / tot * 1e4 if pd.notna(v) and tot else float("nan")
            rows.append(r)
    per = pd.DataFrame(rows)
    per["XIST_detected"] = per["XIST_umi"].astype(float) >= min_umi
    ycols = [g for g in genes if g != "XIST"]
    per["Y_detected"] = per[[f"{g}_umi" for g in ycols]].astype(float).ge(min_umi).any(axis=1)
    # Amendment 1: numeric sex call from config (the 1-UMI detection columns above stay as descriptive columns)
    from lib.controls import sex_call, pair_status
    ctl = cfg["controls"]
    per["X_cp10k"] = per["XIST_cp10k"].astype(float)
    per["Y_cp10k"] = per[[c.replace("_cp10k", "") + "_cp10k" for c in ctl["C8_signal_y"]]].astype(float).sum(axis=1)
    per["sex_call"] = [sex_call(x, y, ctl) for x, y in zip(per["X_cp10k"], per["Y_cp10k"])]
    per.to_csv(TABLES / "c8_sample_detection.tsv", sep="\t", index=False, float_format="%.6g")

    st = per.set_index("sample")[["XIST_detected", "Y_detected", "sex_call", "X_cp10k", "Y_cp10k"]]
    pairs = []
    # declared pairs: Tumor-Normal (matched_pair_id), Border-Normal (border_pair_id), Tumor-Border for triples
    by = sheet.set_index(["patient", "class"])["sample"]
    for p in sorted(set(sheet.loc[sheet.matched_pair_id.notna() & (sheet.matched_pair_id.astype(str) != "NA"), "patient"])):
        pairs.append((p, "Tumor-Normal", by[(p, "Tumor")], by[(p, "Normal")]))
    for p in sorted(set(sheet.loc[sheet.border_pair_id.notna() & (sheet.border_pair_id.astype(str) != "NA"), "patient"])):
        pairs.append((p, "Border-Normal", by[(p, "Border")], by[(p, "Normal")]))
    pr = []
    elig = sheet.set_index("sample")["passes_min200"]
    for p, kind, a, b in pairs:
        ca, cb = st.loc[a, "sex_call"], st.loc[b, "sex_call"]
        disc, unver = pair_status(ca, cb)
        pr.append({"pair_id": p, "pair_type": kind, "sample_a": a, "sample_b": b,
                   "call_a": ca, "call_b": cb, "X_a": st.loc[a, "X_cp10k"], "Y_a": st.loc[a, "Y_cp10k"],
                   "X_b": st.loc[b, "X_cp10k"], "Y_b": st.loc[b, "Y_cp10k"],
                   "discordant": bool(disc), "unverifiable": bool(unver),
                   "superseded_1umi_discordant": bool((st.loc[a, "XIST_detected"] != st.loc[b, "XIST_detected"]) or (st.loc[a, "Y_detected"] != st.loc[b, "Y_detected"])),
                   "both_members_pass_min200": bool(elig[a] and elig[b])})
    pdf = pd.DataFrame(pr)
    pdf.to_csv(TABLES / "c8_pair_identity.tsv", sep="\t", index=False)
    n_disc = int(pdf.discordant.sum())
    n_disc_elig = int((pdf.discordant & pdf.both_members_pass_min200).sum())
    summ = pd.DataFrame([{"n_pairs": len(pdf), "n_discordant_pairs": n_disc, "n_unverifiable_pairs": int(pdf.unverifiable.sum()),
                          "call_rule": ctl["C8_call_rule"],
                          "n_discordant_pairs_among_eligible": n_disc_elig,
                          "rule": f"n_discordant_pairs == {cfg['controls']['C8_discordant_pairs_max']}",
                          "c8_pass": n_disc <= cfg["controls"]["C8_discordant_pairs_max"],
                          "superseded_1umi_n_discordant": int(pdf.superseded_1umi_discordant.sum())}])
    summ.to_csv(TABLES / "c8_summary.tsv", sep="\t", index=False)
    log.info("C8: %d pairs, %d discordant (%d among pairs with both members >= min200); c8_pass=%s",
             len(pdf), n_disc, n_disc_elig, bool(summ.c8_pass.iloc[0]))
    if n_disc:
        log.warning("C8 discordant pairs:\n%s", pdf[pdf.discordant].to_string(index=False))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--min-umi", type=int, default=1, help="detection threshold in raw UMI (not a config key)")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_config()
    ok = c1(cfg, log)
    c8(cfg, args.min_umi, log)
    if not ok:
        die(log, "C1 FAILED: STOP the whole analysis (plan 7.0)", code=2)
    log.info("06_controls_c1_c8 finished. Next: python analysis/07_gene_arm.py")


if __name__ == "__main__":
    main()
