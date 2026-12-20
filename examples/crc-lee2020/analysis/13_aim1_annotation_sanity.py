#!/usr/bin/env python
"""13 - Aim 1 (SMC) annotation-sanity targets R2, R5a, R8 (plan §7.2, §7.4.4).

Run from the project root:
    python analysis/13_aim1_annotation_sanity.py [--cohort SMC] [--contrast tumour_vs_normal] [--force]

These are NOT evidence about the paper: they carry the vocabulary label-consistent / label-inconsistent /
label-unclear, no q from a family-level BH, and never enter a count of reproduced targets (§7.3 item 2).

R2   CONTRACTILE_PRIMARY and ECM_CORE higher in `Myofibroblasts` than in pooled `Stromal 1/2/3`, in
     >= 8 of 10 SMC matched pairs. A patient supports iff its TUMOUR sample supports; the normal-sample
     support count is reported beside it; an unevaluable tumour sample counts as not supporting (C11a).
     The CONTRACTILE_ANNEX (ACTG2, MYH11, DES, RGS5, NOTCH3) is reported as a pericyte / smooth-muscle
     contamination check that caveats R1, R10 and R11.
R5a  *SPP1* highest in `SPP1+` among myeloid subtypes in >= 8 of 10 pairs AND the support genes
     (TREM2, APOE, APOC1) elevated - the C3 half-2 quantity, read from the C3 table so that both rows use
     literally the same number (C11b). Not testable if C3 failed for `SPP1+` (C11e).
R8   TREG_CANONICAL up in `Regulatory T cells` vs pooled other T cells, `~ patient + population`,
     >= 4 of 6 genes up at within-set BH q < 0.05 including FOXP3 or IKZF2; >= 7 complete pairs required.

Outputs results/tables/aim<k>_annotation_sanity_per_sample.tsv, _per_gene.tsv and _summary.tsv.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib.aim import (analysis_mode, append_decisions, load_cfg, load_groups, load_sample_sheet, resolve_gene_set,  # noqa: E402
                     set_results, set_rule_outcome)
from lib.annotation import (presence_flags, gene_highest_in_population, matched_samples, population_contrast_de,  # noqa: E402
                            within_sample_score_support)
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.tableio import read_table_numeric, write_table  # noqa: E402


def support_counts(per_sample: pd.DataFrame, patients: list[str]) -> dict:
    """Patient supports iff its tumour (case) sample supports; normal support counted beside it."""
    case = per_sample[per_sample.role == "case"].set_index("patient")
    ctrl = per_sample[per_sample.role == "control"].set_index("patient")
    n_support = int(sum(bool(case.loc[p, "supports"]) if p in case.index else False for p in patients))
    n_support_normal = int(sum(bool(ctrl.loc[p, "supports"]) if p in ctrl.index else False for p in patients))
    n_eval = int(sum(bool(case.loc[p, "evaluable"]) if p in case.index else False for p in patients))
    n_against = int(sum((p in case.index) and bool(case.loc[p, "evaluable"]) and not bool(case.loc[p, "supports"])
                        for p in patients))
    return {"n_patients": len(patients), "n_supporting_pairs": n_support,
            "n_supporting_normal_samples": n_support_normal, "n_evaluable_tumour_samples": n_eval,
            "n_evaluable_tumour_samples_not_supporting": n_against}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aim", type=int, default=1)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--contrast", default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg(args.aim)
    mode = analysis_mode(cfg, log=log)   # C6 gate / amendment 3 (exits on STOP)
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["cohort"])
    contrast = args.contrast or str(aim_cfg.get("contrast", aim_cfg.get("contrast_primary")))
    np.random.seed(int(cfg["seed"]))
    pops = cfg["populations"]
    bars = pops["annotation_sanity_bars"]
    min_cells = int(cfg["inclusion"]["min_cells_per_pseudobulk"])
    fdr = float(cfg["de"]["fdr"])
    n_cpus = int(aim_cfg["estimation"]["de_n_cpus"])

    out_summary = TABLES / f"aim{args.aim}_annotation_sanity_summary.tsv"
    if out_summary.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_summary.name)
        return 0

    groups = load_groups(cohort)
    sheet = load_sample_sheet()
    samples = matched_samples(sheet, cohort, contrast)
    patients = sorted({s["patient"] for s in samples})
    if not samples:
        log.error("no matched samples for %s / %s", cohort, contrast)
        return 1
    log.info("annotation sanity on %d samples of %d patients (%s, %s)", len(samples), len(patients), cohort,
             contrast)

    per_sample_frames, per_gene_frames, summary_rows = [], [], []
    bar_smc = int(bars["R2_R5a_smc_min_supporting_pairs"])
    bar_kul = int(bars["R2_R5a_kul3_min_supporting_core"])
    bar = bar_smc if cohort == "SMC" else bar_kul

    # ---------------- R2 ----------------
    comparator = "Stromal_1_2_3"
    r2 = within_sample_score_support(cohort, cfg, groups, samples, "Myofibroblasts", comparator,
                                     ["CONTRACTILE_PRIMARY", "ECM_CORE"], min_cells)
    r2.insert(0, "target_id", "R2")
    per_sample_frames.append(r2)
    sc2 = support_counts(r2, patients)
    annex = within_sample_score_support(cohort, cfg, groups, samples, "Myofibroblasts", comparator,
                                       ["CONTRACTILE_ANNEX"], min_cells)
    annex.insert(0, "target_id", "R2_annex")
    per_sample_frames.append(annex)
    de2 = population_contrast_de(cohort, cfg, groups, samples, "Myofibroblasts", comparator, min_cells, n_cpus)
    if not de2["results"].empty:
        for sname in ("CONTRACTILE_PRIMARY", "ECM_CORE", "CONTRACTILE_ANNEX"):
            g = set_results(de2["results"], resolve_gene_set(cfg, sname), float(cfg["de"]["na_gene_p"]), fdr)
            g.insert(0, "gene_set", sname)
            g.insert(0, "target_id", "R2")
            g["note"] = "reported only; R2 decides by per-patient counts and contributes no p (§7.3 item 2)"
            per_gene_frames.append(g)
    annex_elevated = int(annex.loc[annex.role == "case", "higher_CONTRACTILE_ANNEX"].sum())
    summary_rows.append({
        "cohort": cohort, "target_id": "R2", "contrast": contrast, "population": "Myofibroblasts",
        "comparator": comparator, "rule": f"both CONTRACTILE_PRIMARY and ECM_CORE higher in >= {bar} "
                                          f"of {len(patients)} pairs (tumour sample decides)",
        "min_supporting_pairs": bar, **sc2,
        "set_rule_met": bool(sc2["n_supporting_pairs"] >= bar),
        "direction_against_label": bool(sc2["n_evaluable_tumour_samples"] > 0
                                        and sc2["n_evaluable_tumour_samples_not_supporting"]
                                        > sc2["n_evaluable_tumour_samples"] / 2),
        "n_complete_pairs": de2["n_complete_pairs"], "c3_applies": False, "c3_pass": True,
        "notes": f"CONTRACTILE_ANNEX higher in myofibroblasts in {annex_elevated} tumour samples - "
                 f"pericyte / smooth-muscle contamination check, caveats R1, R10, R11; DE annex: {de2['note']}"})

    # ---------------- R5a ----------------
    c3_path = TABLES / f"c3_ambient_annex_{cohort}.tsv"
    c3_sum_path = TABLES / f"c3_summary_{cohort}.tsv"
    if not c3_path.exists() or not c3_sum_path.exists():
        log.error("C3 tables missing (%s): run analysis/10 first", c3_path.name)
        return 1
    c3 = read_table_numeric(c3_path)
    c3_sum = read_table_numeric(c3_sum_path)
    spp1_label = "SPP1+"
    c3_pass_spp1 = bool(c3_sum.loc[c3_sum.population == spp1_label, "c3_pass"].astype(str)
                        .str.lower().isin(("true", "1")).all()) if not c3_sum.empty else True
    myeloid_parent = str(pops["R4"]["denominator_cell_type"])
    exclude_sibling = [x for x in pops["R4"]["numerator"] if x != spp1_label]
    r5a = gene_highest_in_population(cohort, cfg, groups, samples, spp1_label, myeloid_parent, "SPP1",
                                     min_cells, exclude_sibling)
    c3_spp1 = c3[c3.population == spp1_label].set_index("sample") if "sample" in c3.columns else pd.DataFrame()
    sup_ok, sup_pop, sup_med = [], [], []
    for r in r5a.itertuples():
        if r.sample in c3_spp1.index:
            a = float(c3_spp1.loc[r.sample, "support_gene_mean"])
            b = float(c3_spp1.loc[r.sample, "support_gene_median_sibling"])
        else:
            a = b = np.nan
        sup_pop.append(a)
        sup_med.append(b)
        sup_ok.append(bool(np.isfinite(a) and np.isfinite(b) and a >= b))
    r5a["support_gene_mean"] = sup_pop
    r5a["support_gene_median_sibling"] = sup_med
    r5a["support_genes_elevated"] = sup_ok
    r5a["supports"] = r5a.highest_in_population & r5a.support_genes_elevated
    r5a.insert(0, "target_id", "R5a")
    per_sample_frames.append(r5a)
    sc5 = support_counts(r5a, patients)
    # No DE annex for R5a: the comparator is "the other myeloid subtypes", for which no pooled pseudobulk
    # group exists; the decisive and reported quantity is the per-sample comparison against every sibling.
    summary_rows.append({
        "cohort": cohort, "target_id": "R5a", "contrast": contrast, "population": spp1_label,
        "comparator": f"other subtypes of {myeloid_parent}",
        "rule": f"SPP1 highest in {spp1_label} AND support genes elevated in >= {bar} of {len(patients)} pairs",
        "min_supporting_pairs": bar, **sc5,
        "set_rule_met": bool(sc5["n_supporting_pairs"] >= bar),
        "direction_against_label": bool(sc5["n_evaluable_tumour_samples"] > 0
                                        and sc5["n_evaluable_tumour_samples_not_supporting"]
                                        > sc5["n_evaluable_tumour_samples"] / 2),
        "n_complete_pairs": np.nan, "c3_applies": True, "c3_pass": c3_pass_spp1,
        # round 1, Minor 1: print the C3 outcome that actually obtained, not the rule that would have fired
        "notes": "support-gene quantity read from the C3 table (round-3 C11b); C3 "
                 + ("passed" if bool(c3_pass_spp1) else "FAILED")
                 + f" for {spp1_label}, and a C3 failure would have made this row not testable (C11e)"})

    # ---------------- R8 ----------------
    treg = str(pops["R7"]["numerator"][0])
    comparator8 = "T_cells_minus_Tregs"
    de8 = population_contrast_de(cohort, cfg, groups, samples, treg, comparator8, min_cells, n_cpus)
    set8 = resolve_gene_set(cfg, "TREG_CANONICAL")
    if not de8["results"].empty:
        g8 = set_results(de8["results"], set8, float(cfg["de"]["na_gene_p"]), fdr)
        g8.insert(0, "gene_set", "TREG_CANONICAL")
        g8.insert(0, "target_id", "R8")
        g8["note"] = "within-set BH only; no family-level BH in the annotation-sanity family"
        per_gene_frames.append(g8)
        rule8 = set_rule_outcome(g8, n_up_required=4, require_one_of=["FOXP3", "IKZF2"])
        n_down = rule8["n_down"]
        met8 = bool(rule8["set_rule_met"])
    else:
        g8 = pd.DataFrame()
        rule8, n_down, met8 = {"n_up": 0, "n_down": 0}, 0, False
    annexg = set_results(de8["results"], resolve_gene_set(cfg, "TREG_ANNEX"), float(cfg["de"]["na_gene_p"]),
                         fdr) if not de8["results"].empty else pd.DataFrame()
    if not annexg.empty:
        annexg.insert(0, "gene_set", "TREG_ANNEX")
        annexg.insert(0, "target_id", "R8_annex")
        annexg["note"] = "annex, reported never scored for a verdict"
        per_gene_frames.append(annexg)
    summary_rows.append({
        "cohort": cohort, "target_id": "R8", "contrast": contrast, "population": treg,
        "comparator": comparator8,
        "rule": str(cfg["de"]["gene_set_rule_R8"]), "min_supporting_pairs": np.nan,
        "n_patients": len(patients), "n_supporting_pairs": np.nan, "n_supporting_normal_samples": np.nan,
        "n_evaluable_tumour_samples": np.nan, "n_evaluable_tumour_samples_not_supporting": np.nan,
        "set_rule_met": met8, "direction_against_label": bool(n_down >= 2),
        "n_complete_pairs": int(de8["n_complete_pairs"]),
        "min_complete_pairs": int(bars["R8_min_complete_pairs"]), "c3_applies": False, "c3_pass": True,
        "n_genes_up": int(rule8.get("n_up", 0)), "n_genes_down": int(n_down),
        "notes": f"DE: {de8['note']}; NA genes: {','.join(de8['na_genes'][:10]) if de8['na_genes'] else 'none'}"})

    write_table(pd.concat(per_sample_frames, ignore_index=True),
                TABLES / f"aim{args.aim}_annotation_sanity_per_sample.tsv")
    write_table(pd.concat(per_gene_frames, ignore_index=True) if per_gene_frames
                else pd.DataFrame([{"note": "no per-gene results"}]),
                TABLES / f"aim{args.aim}_annotation_sanity_per_gene.tsv")
    for row in summary_rows:                          # m-9: presence derived, never hard-coded
        row.update(presence_flags(groups, cfg, row["target_id"]))
    write_table(pd.DataFrame(summary_rows), out_summary)
    log.info("wrote %s (%d targets)", out_summary.name, len(summary_rows))
    for r in summary_rows:
        log.info("[%s] set_rule_met=%s against=%s supporting=%s/%s complete_pairs=%s", r["target_id"],
                 r["set_rule_met"], r["direction_against_label"], r["n_supporting_pairs"], r["n_patients"],
                 r["n_complete_pairs"])

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "the R5a note printed the C3 rule that would have fired rather than the C3 outcome "
                    "that obtained (stats-audit round 1, Minor 1)",
         "options": "keep the rule text | print the outcome and the counterfactual",
         "choice": "the note states whether C3 passed or failed for the SPP1+ label and adds that a C3 "
                   "failure would have made the row not testable; the rule itself is unchanged",
         "reason": "'C3 failure -> not testable' beside a passing control reads as a contradiction",
         "plan_section": "§7.0 C3, §7.4.4"},
        {"finding": "R2 / R5a produce no p at all, but the plan also names a `~ patient + population` design",
         "options": "count-based decision only | count-based decision plus the DE table as an annex",
         "choice": "the per-patient counts decide; the paired DE per-gene table is reported as an annex and "
                   "contributes no p and no q",
         "reason": "plan §7.3 item 2 ('decide by per-patient counts and produce no p at all') with §7.2's "
                   "design kept for the reported per-gene values (accepted by amendment 2, D8)",
         "plan_section": "§7.2, §7.3 item 2, §7.4.4"},
        {"finding": "R5a's 'support genes elevated' is the C3 half-2 quantity",
         "options": "recompute inside R5a | read the C3 table",
         "choice": "read `support_gene_mean` / `support_gene_median_sibling` from the C3 table",
         "reason": "round-3 C11b defines them as the same quantity; reading one number avoids two definitions",
         "plan_section": "§7.4.4 C11b"},
        {"finding": "'direction against the label' needs a numeric form for R2 / R5a",
         "options": "any sample against | a majority of evaluable tumour samples against",
         "choice": "more than half of the EVALUABLE TUMOUR samples do not support",
         "reason": "round-3 C11a defines 'contributing samples' as the evaluable tumour samples, and §7.4.4 "
                   "row 3 says 'in a majority of the contributing samples'",
         "plan_section": "§7.4.4 row 3, C11a"},
    ])
    log.info("13_aim1_annotation_sanity finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
