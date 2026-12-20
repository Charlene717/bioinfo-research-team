#!/usr/bin/env python
"""22 - Aim 2 (KUL3) annotation-sanity statements R2, R5a, R8 (plan §7.2, §7.4.4 including round-3 C11d).

Run from the project root:
    python analysis/22_aim2_annotation_sanity.py [--cohort KUL3] [--force]

KUL3 bar: >= 4 of 5 CORE samples, and NO significance criterion anywhere (plan §7.4.4, §7.5).
  R2   both CONTRACTILE_PRIMARY and ECM_CORE higher in `Myofibroblasts` than in pooled `Stromal 1/2/3`
       in >= 4 of 5 core samples (the same per-sample code as Aim 1).
  R5a  *SPP1* highest in the pooled `SPP1+` group (SPP1+A + SPP1+B) among myeloid subtypes AND the
       TREM2 / APOE / APOC1 support genes elevated (the C3 half-2 quantity), in >= 4 of 5 core samples.
  R8   a core sample supports if >= 4 of 6 TREG_CANONICAL genes are HIGHER (log1p-CP10K) in
       `Regulatory T cells` than in the pooled comparator, including FOXP3 or IKZF2 - a per-sample
       comparison, not a test (round-3 C11d); label-consistent at >= 4 of 5.

Outputs results/tables/aim2_annotation_sanity_per_sample.tsv, _per_gene.tsv, _summary.tsv.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib.aim import (analysis_mode, append_decisions, cp10k, load_cfg, load_groups, load_pseudobulk_genes,  # noqa: E402
                     load_sample_sheet, resolve_gene_set)
from lib.annotation import (presence_flags, gene_highest_in_population, matched_samples,  # noqa: E402
                            within_sample_score_support)
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.tableio import read_table_numeric, write_table  # noqa: E402


def treg_gene_support(cohort: str, cfg: dict, groups: pd.DataFrame, samples: list[dict], treg: str,
                      comparator: str, min_cells: int) -> pd.DataFrame:
    """R8 in KUL3: per-sample count of TREG_CANONICAL genes higher in Tregs than in the comparator."""
    genes = resolve_gene_set(cfg, "TREG_CANONICAL")
    pop = groups[(groups.level == "Cell_subtype") & (groups.population == treg)].set_index("sample")
    cmp_ = groups[(groups.level == "pooled") & (groups.population == comparator)].set_index("sample")
    ids = list(pop.group_id) + list(cmp_.group_id)
    if not ids:
        return pd.DataFrame()
    expr = cp10k(load_pseudobulk_genes(cohort, genes, group_ids=ids), groups, log1p=True)
    rows = []
    for s in samples:
        sample = s["sample"]
        if sample not in pop.index or sample not in cmp_.index:
            rows.append({"cohort": cohort, "sample": sample, "patient": s["patient"], "role": s["role"],
                         "evaluable": False, "supports": False, "n_genes_higher": 0,
                         "note": "a pseudobulk is missing"})
            continue
        n_pop = int(pop.loc[sample, "n_cells"])
        n_cmp = int(cmp_.loc[sample, "n_cells"])
        evaluable = n_pop >= min_cells and n_cmp >= min_cells
        higher = {}
        for g in genes:
            a = float(expr.loc[g, str(pop.loc[sample, "group_id"])]) if g in expr.index else np.nan
            b = float(expr.loc[g, str(cmp_.loc[sample, "group_id"])]) if g in expr.index else np.nan
            higher[g] = bool(np.isfinite(a) and np.isfinite(b) and a > b)
        n_higher = int(sum(higher.values()))
        key_ok = bool(higher.get("FOXP3", False) or higher.get("IKZF2", False))
        rows.append({"cohort": cohort, "sample": sample, "patient": s["patient"], "role": s["role"],
                     "n_cells_population": n_pop, "n_cells_comparator": n_cmp, "evaluable": evaluable,
                     "n_genes_higher": n_higher, "foxp3_or_ikzf2_higher": key_ok,
                     **{f"higher_{g}": higher[g] for g in genes},
                     "supports": bool(evaluable and n_higher >= 4 and key_ok),
                     "note": "per-sample comparison, no significance criterion (round-3 C11d)"})
    return pd.DataFrame(rows)


def core_support_counts(per_sample: pd.DataFrame) -> dict:
    core = per_sample[per_sample.role == "case"]
    normal = per_sample[per_sample.role == "control"]
    n_eval = int(core.evaluable.astype(bool).sum())
    n_sup = int(core.supports.astype(bool).sum())
    return {"n_core_samples": int(len(core)), "n_supporting_core_samples": n_sup,
            "n_evaluable_core_samples": n_eval,
            "n_supporting_normal_samples": int(normal.supports.astype(bool).sum()),
            "n_evaluable_core_samples_not_supporting": int(n_eval - n_sup)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aim", type=int, default=2)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg(args.aim)
    mode = analysis_mode(cfg, log=log)   # C6 gate / amendment 3 (exits on STOP)
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["cohort"])
    contrast = str(aim_cfg["contrast_primary"])
    np.random.seed(int(cfg["seed"]))
    pops = cfg["populations"]
    bars = pops["annotation_sanity_bars"]
    bar = int(bars["R2_R5a_kul3_min_supporting_core"])
    bar_r8 = int(bars["R8_kul3_min_supporting_core"])
    min_cells = int(cfg["inclusion"]["min_cells_per_pseudobulk"])

    out_summary = TABLES / f"aim{args.aim}_annotation_sanity_summary.tsv"
    if out_summary.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_summary.name)
        return 0

    groups = load_groups(cohort)
    sheet = load_sample_sheet()
    samples = matched_samples(sheet, cohort, contrast)
    if not samples:
        log.error("no eligible core pairs in %s", cohort)
        return 1
    log.info("KUL3 annotation sanity on %d samples (%d core pairs)", len(samples), len(samples) // 2)

    per_sample, summary = [], []

    r2 = within_sample_score_support(cohort, cfg, groups, samples, "Myofibroblasts", "Stromal_1_2_3",
                                     ["CONTRACTILE_PRIMARY", "ECM_CORE"], min_cells)
    r2.insert(0, "target_id", "R2")
    per_sample.append(r2)
    c2counts = core_support_counts(r2)
    summary.append({"cohort": cohort, "target_id": "R2", "contrast": contrast, "population": "Myofibroblasts",
                    "comparator": "Stromal_1_2_3",
                    "rule": f"both sets higher in >= {bar} of 5 core samples (no significance criterion)",
                    "min_supporting_core": bar, **c2counts,
                    "set_rule_met": bool(c2counts["n_supporting_core_samples"] >= bar),
                    "direction_against_label": bool(c2counts["n_evaluable_core_samples"] > 0
                                                    and c2counts["n_evaluable_core_samples_not_supporting"]
                                                    > c2counts["n_evaluable_core_samples"] / 2),
                    "c3_applies": False, "c3_pass": True, "n_complete_pairs": np.nan, "notes": ""})

    c3_path = TABLES / f"c3_ambient_annex_{cohort}.tsv"
    c3_sum_path = TABLES / f"c3_summary_{cohort}.tsv"
    if not c3_path.exists() or not c3_sum_path.exists():
        log.error("C3 tables missing: run analysis/20 first")
        return 1
    c3 = read_table_numeric(c3_path)
    c3_sum = read_table_numeric(c3_sum_path)
    c3_pass_spp1 = bool(c3_sum.loc[c3_sum.population == "SPP1+", "c3_pass"].astype(str).str.lower()
                        .isin(("true", "1")).all()) if not c3_sum.empty else True
    myeloid = str(pops["R4"]["denominator_cell_type"])
    exclude_sibling = [x for x in pops["R4"]["numerator"] if x != "SPP1+"]   # A and B are inside the pool
    r5a = gene_highest_in_population(cohort, cfg, groups, samples, "SPP1+", myeloid, "SPP1", min_cells,
                                     exclude_sibling)
    c3_spp1 = c3[c3.population == "SPP1+"].set_index("sample") if "sample" in c3.columns else pd.DataFrame()
    a_list, b_list, ok_list = [], [], []
    for r in r5a.itertuples():
        a = float(c3_spp1.loc[r.sample, "support_gene_mean"]) if r.sample in getattr(c3_spp1, "index", []) else np.nan
        b = float(c3_spp1.loc[r.sample, "support_gene_median_sibling"]) if r.sample in getattr(c3_spp1, "index", []) else np.nan
        a_list.append(a)
        b_list.append(b)
        ok_list.append(bool(np.isfinite(a) and np.isfinite(b) and a >= b))
    r5a["support_gene_mean"] = a_list
    r5a["support_gene_median_sibling"] = b_list
    r5a["support_genes_elevated"] = ok_list
    r5a["supports"] = r5a.highest_in_population & r5a.support_genes_elevated
    r5a.insert(0, "target_id", "R5a")
    per_sample.append(r5a)
    c5counts = core_support_counts(r5a)
    summary.append({"cohort": cohort, "target_id": "R5a", "contrast": contrast, "population": "SPP1+",
                    "comparator": f"other subtypes of {myeloid}",
                    "rule": f"SPP1 highest AND support genes elevated in >= {bar} of 5 core samples",
                    "min_supporting_core": bar, **c5counts,
                    "set_rule_met": bool(c5counts["n_supporting_core_samples"] >= bar),
                    "direction_against_label": bool(c5counts["n_evaluable_core_samples"] > 0
                                                    and c5counts["n_evaluable_core_samples_not_supporting"]
                                                    > c5counts["n_evaluable_core_samples"] / 2),
                    "c3_applies": True, "c3_pass": c3_pass_spp1, "n_complete_pairs": np.nan,
                    "notes": "SPP1+ is the pooled SPP1+A + SPP1+B group (plan §7.2)"})

    treg = str(pops["R7"]["numerator"][0])
    r8 = treg_gene_support(cohort, cfg, groups, samples, treg, "T_cells_minus_Tregs", min_cells)
    if not r8.empty:
        r8.insert(0, "target_id", "R8")
        per_sample.append(r8)
        c8counts = core_support_counts(r8)
    else:
        c8counts = {"n_core_samples": 0, "n_supporting_core_samples": 0, "n_evaluable_core_samples": 0,
                    "n_supporting_normal_samples": 0, "n_evaluable_core_samples_not_supporting": 0}
    summary.append({"cohort": cohort, "target_id": "R8", "contrast": contrast, "population": treg,
                    "comparator": "T_cells_minus_Tregs", "rule": str(bars["R8_kul3_sample_supports"]),
                    "min_supporting_core": bar_r8, **c8counts,
                    "set_rule_met": bool(c8counts["n_supporting_core_samples"] >= bar_r8),
                    "direction_against_label": bool(c8counts["n_evaluable_core_samples"] > 0
                                                    and c8counts["n_evaluable_core_samples_not_supporting"]
                                                    > c8counts["n_evaluable_core_samples"] / 2),
                    "c3_applies": False, "c3_pass": True, "n_complete_pairs": np.nan,
                    "notes": "per-sample comparison; no significance criterion in KUL3 (round-3 C11d)"})

    write_table(pd.concat(per_sample, ignore_index=True),
                TABLES / f"aim{args.aim}_annotation_sanity_per_sample.tsv")
    for row in summary:                          # m-9: presence derived, never hard-coded
        row.update(presence_flags(groups, cfg, row["target_id"]))
    write_table(pd.DataFrame(summary), out_summary)
    write_table(pd.DataFrame([{"note": "KUL3 annotation-sanity rows use per-sample comparisons only; no "
                                       "PyDESeq2 model and no per-gene p-values are produced (plan §7.5)"}]),
                TABLES / f"aim{args.aim}_annotation_sanity_per_gene.tsv")
    log.info("wrote %s (%d rows)", out_summary.name, len(summary))
    for s in summary:
        log.info("[%s] supporting core samples %s/%s, set_rule_met=%s", s["target_id"],
                 s["n_supporting_core_samples"], s["n_core_samples"], s["set_rule_met"])

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "the KUL3 bar is 4 of 5 CORE SAMPLES, not pairs",
         "options": "pairs | core samples",
         "choice": "core samples (the case member of each eligible core pair)",
         "reason": "plan §7.4.4: 'the validation-cohort bar is the same >= 4 of 5 core samples'",
         "plan_section": "§7.4.4"},
        {"finding": "R8 in KUL3 has no significance criterion",
         "options": "run PyDESeq2 with nominal p | per-sample gene comparison",
         "choice": "per-sample comparison of log1p-CP10K, >= 4 of 6 genes higher incl. FOXP3 or IKZF2",
         "reason": "round-3 C11d defines exactly this rule; §7.5 forbids a significance criterion in KUL3",
         "plan_section": "§7.4.4 C11d, §7.5"},
    ])
    log.info("22_aim2_annotation_sanity finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
