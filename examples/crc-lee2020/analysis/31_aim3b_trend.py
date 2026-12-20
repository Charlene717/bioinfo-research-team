#!/usr/bin/env python
"""31 - Aim 3b (EXPLORATORY): normal -> border -> core ordered trend in KUL3 (plan §7.6 3b).

Run from the project root:
    python analysis/31_aim3b_trend.py [--cohort KUL3] [--force]

The three within-compartment fractions per patient across the three classes, **descriptive** with the
complete triples that pass the inclusion thresholds (KUL31 is shown descriptively with its cell counts, as
the plan asks, but contributes no statistic). Reported per population: the per-patient values, the number of
patients with a monotone normal < border < core ordering, and **Page's L - the one named test** (config:
aim3.trend_test.method) with its MINIMUM ATTAINABLE p at the realised number of triples, treated as a
summary statistic, not as evidence.

Because "border" is a sampling category and not a pathologist-defined invasive front, each border sample's
malignant-epithelial share (`frac_cells_with_CMS_subtype`, `frac_epithelial`) and its `COLONOCYTE_TERMINAL`
score are reported alongside the fractions, so a reader can see whether "border" behaves as a dose of tumour
content rather than as a zone (plan §7.6 3b; domain brief artefact 5).

Outputs results/tables/aim3_exploratory_3b_per_patient.tsv, _3b_trend.tsv, _3b_border_tumour_content.tsv.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib import stats as S  # noqa: E402
from lib.aim import (analysis_mode, append_decisions, composition_counts, load_cell_counts,  # noqa: E402
                     load_groups, load_sample_sheet, resolve_gene_set, score_gene_set)
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib_aim3.common3 import (append_ledger, control_caveats, load_cfg3, write_aim3_table)  # noqa: E402
from lib_aim3.trend import (border_content_note, min_attainable_note, monotone_counts,  # noqa: E402
                            page_l_exact, support_3b)  # noqa: E402

CLASS_ORDER = ["Normal", "Border", "Tumor"]        # the predicted order: normal < border < core
POPULATIONS = {"myofibroblast_of_stromal": ("R1", "Stromal cells"),
               "spp1_of_myeloid": ("R4", "Myeloids"),
               "treg_of_t": ("R7", "T cells")}


def fraction_cube(cfg: dict, cohort: str, cell_counts: pd.DataFrame, sheet: pd.DataFrame) -> pd.DataFrame:
    """One row per (patient, class, population) with k, N, the fraction and the inclusion flags."""
    inc = cfg["inclusion"]
    excluded = [str(x) for x in inc["excluded_subtypes_from_numerator_and_denominator"]]
    min_parent = int(inc["min_parent_cells"])
    s = sheet[sheet.cohort == cohort].set_index("sample")
    rows = []
    for name, (key, parent) in POPULATIONS.items():
        pop = cfg["populations"][key]
        cc = composition_counts(cell_counts, cohort, pop["numerator"], parent, excluded)
        for _, r in cc.iterrows():      # `class` is a keyword: iterrows, not itertuples
            sample = str(r["sample"])
            cls = str(s.loc[sample, "class"]) if sample in s.index else ""
            rows.append({"cohort": cohort, "patient": str(r["patient"]), "sample": sample, "class": cls,
                         "population": name, "parent_cell_type": parent, "k": int(r["k"]), "N": int(r["N"]),
                         "fraction": (float(r["k"]) / r["N"]) if r["N"] > 0 else np.nan,
                         "logit_fraction": S.logit_fraction(r["k"], r["N"]),
                         "passes_min200": bool(s.loc[sample, "passes_min200"]) if sample in s.index else False,
                         "passes_min_parent": bool(r["N"] >= min_parent)})
    out = pd.DataFrame(rows)
    out["eligible"] = out.passes_min200 & out.passes_min_parent
    return out


def border_tumour_content(cfg: dict, cohort: str, groups: pd.DataFrame, sheet: pd.DataFrame) -> pd.DataFrame:
    """Each sample's malignant-epithelial share and COLONOCYTE_TERMINAL score (plan §7.6 3b alternative)."""
    epi = "Epithelial cells"
    min_cells = int(cfg["inclusion"]["min_cells_per_pseudobulk"])
    s = sheet[sheet.cohort == cohort].set_index("sample")
    sel = groups[(groups.level == "Cell_type") & (groups.parent_cell_type == epi)
                 & (groups.n_cells >= min_cells)]
    scores = {}
    if not sel.empty:
        sc = score_gene_set(cohort, list(sel.group_id), resolve_gene_set(cfg, "COLONOCYTE_TERMINAL"), groups,
                            set_name="COLONOCYTE_TERMINAL")
        meta = sel.set_index("group_id")
        scores = {str(meta.loc[g, "sample"]): float(sc["score"].get(g, np.nan)) for g in sel.group_id}
    rows = []
    for sample in s.index:
        rows.append({"cohort": cohort, "sample": str(sample), "patient": str(s.loc[sample, "patient"]),
                     "class": str(s.loc[sample, "class"]), "n_cells": int(s.loc[sample, "n_cells"]),
                     "frac_epithelial": float(s.loc[sample, "frac_epithelial"]),
                     "frac_cells_with_CMS_subtype": float(s.loc[sample, "frac_cells_with_CMS_subtype"]),
                     "colonocyte_terminal_score": scores.get(str(sample), np.nan),
                     "note": "malignant-epithelial share and differentiation score beside the three "
                             "fractions: 'border' may behave as a dose of tumour content rather than a zone "
                             "(plan §7.6 3b)"})
    return pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg3()
    mode = analysis_mode(cfg, log=log)
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["validation_cohort"])
    np.random.seed(int(cfg["seed"]))
    trend_cfg = cfg["aim3"]["trend_test"]
    prefix = str(aim_cfg["reporting"]["table_prefix"])

    out_path = TABLES / f"{prefix}3b_trend.tsv"
    if out_path.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_path.name)
        return 0

    sheet = load_sample_sheet()
    cell_counts = load_cell_counts()
    groups = load_groups(cohort)

    cube = fraction_cube(cfg, cohort, cell_counts, sheet)
    write_aim3_table(cube, "3b_per_patient", cfg, log)
    content = border_tumour_content(cfg, cohort, groups, sheet)
    write_aim3_table(content, "3b_border_tumour_content", cfg, log)

    rows, ledger_bits = [], []
    for name in POPULATIONS:
        sub = cube[cube.population == name]
        wide = sub.pivot_table(index="patient", columns="class", values="fraction", aggfunc="first")
        elig = sub.pivot_table(index="patient", columns="class", values="eligible", aggfunc="first")
        have = [c for c in CLASS_ORDER if c in wide.columns]
        if len(have) < len(CLASS_ORDER):
            rows.append({"cohort": cohort, "analysis": "3b", "population": name, "n_triples": 0,
                         "note": f"classes present: {have}; no complete triple"})
            continue
        complete = wide[have].notna().all(axis=1) & elig[have].fillna(False).all(axis=1)
        values = wide.loc[complete, CLASS_ORDER].to_numpy(float)
        patients = list(wide.index[complete])
        dropped = [p for p in wide.index if p not in patients]
        counts = monotone_counts(values)
        page = page_l_exact(values)
        border_gt_core = int(np.sum(values[:, 1] > values[:, 2])) if len(values) else 0
        verdict, reason = support_3b(counts, int(trend_cfg["support_min_monotone"]), border_gt_core)
        rows.append({"cohort": cohort, "analysis": "3b", "population": name,
                     "classes_in_predicted_order": " < ".join(CLASS_ORDER),
                     "n_triples": counts["n_patients"], "patients_used": ";".join(patients),
                     "patients_dropped_descriptive_only": ";".join(dropped),
                     "n_monotone_increasing": counts["n_monotone_increasing"],
                     "n_monotone_decreasing": counts["n_monotone_decreasing"],
                     "n_other": counts["n_other"], "n_border_above_core": border_gt_core,
                     "support_min_monotone": int(trend_cfg["support_min_monotone"]),
                     "page_L": page["page_L"], "p_one_sided_nominal": page["p_one_sided_exact"],
                     "p_min_attainable": page["p_min_attainable"], "n_null_orders": page["n_orders"],
                     "test_method": str(trend_cfg["method"]), "ledger_outcome": verdict,
                     "ledger_reason": reason,
                     "notes": "Page's L is a summary statistic, not evidence (plan §7.6 3b); "
                              + min_attainable_note(page)})
        ledger_bits.append(f"{name}: {counts['n_monotone_increasing']} of {counts['n_patients']} patients "
                           f"monotone normal < border < core, Page's L = {page['page_L']:.1f}, nominal "
                           f"one-sided p = {page['p_one_sided_exact']:.4g} "
                           f"(minimum attainable {page['p_min_attainable']:.4g})")
        log.info("3b %s: %s", name, ledger_bits[-1])

    trend = pd.DataFrame(rows)
    write_aim3_table(trend, "3b_trend", cfg, log)

    outcomes = [str(r.get("ledger_outcome", "")) for r in rows if r.get("ledger_outcome")]
    verdict = ("support" if outcomes and all(o == "support" for o in outcomes)
               else "contradict" if outcomes and all(o == "contradict" for o in outcomes)
               else "inconclusive" if outcomes else "not run")
    n_trip = int(max([r.get("n_triples", 0) for r in rows] or [0]))
    append_ledger([{
        "analysis": "3b",
        "hypothesis": "In KUL3, the myofibroblast, SPP1+ myeloid and regulatory T-cell fractions increase "
                      "along normal -> tumour border -> tumour core within the same patient (open question 3)",
        "prior_art_bib_key": "lee2020lineage; qi2022fap", "verdict": verdict,
        "criterion_and_what_was_shown": (
            f"Criterion (plan §7.6 3b): support needs a monotone normal < border < core ordering in "
            f">= {int(trend_cfg['support_min_monotone'])} of the patients for a population; contradiction "
            f"is no consistent ordering or border > core. The row takes the aggregate of the three "
            f"populations, whose separate outcomes are "
            + "; ".join(f"{r['population']}: {r.get('ledger_outcome', '')} "
                        f"({int(r.get('n_monotone_increasing', 0))} of {int(r.get('n_triples', 0))} "
                        f"monotone)" for r in rows)
            + ". What was NOT shown: that the ordering is a property of the zone rather than of how much "
              "tumour tissue each border piece contained. " + border_content_note(content)
            + " With these numbers of triples Page's L is a summary statistic, not evidence."),
        "effect_with_interval": "; ".join(ledger_bits) or "no complete triple",
        "n_patients": str(n_trip),
        "consistency_in_kul3": "this analysis IS the KUL3 analysis; no SMC counterpart exists (SMC has no "
                               "border samples)",
        "what_would_falsify_it": "no consistent ordering across patients, or border above core; a monotone "
                                 "ordering that tracks each border piece's malignant-epithelial share "
                                 "rather than the zone",
        "main_alternative_explanations": "'border' is a sampling category, not a pathologist-defined "
                                         "invasive front: the ordering can be produced by how much tumour "
                                         "tissue each border piece contained (see the border tumour-content "
                                         "table); dissociation yield per piece; fractions are of recovered "
                                         "cells; n = 5 triples and the minimum attainable p make Page's L a "
                                         "summary statistic only",
        "required_validation_experiment": "spatially resolved sampling with a pathologist-defined invasive "
                                          "front (or spatial transcriptomics across the front)",
        "control_caveats": control_caveats(cohort, ["Myofibroblasts", "SPP1+", "Regulatory T cells"]),
        "source_tables": f"{prefix}3b_trend.tsv; {prefix}3b_per_patient.tsv; "
                         f"{prefix}3b_border_tumour_content.tsv"}], cfg, log)

    append_decisions(3, Path(__file__).name, [
        {"finding": "which patients contribute a triple",
         "options": "all patients with three samples | triples whose three samples pass the inclusion "
                    "thresholds of the composition targets",
         "choice": "complete triples whose three samples pass the 200-cell and 20-parent-cell rules; the "
                   "others (KUL31) are listed with their counts and contribute no statistic",
         "reason": "plan §6 inclusion thresholds and §7.6 3b ('KUL31 shown descriptively with its counts')",
         "plan_section": "§6, §7.6 3b"},
        {"finding": "Page's L needs a null distribution at n = 5",
         "options": "normal approximation | exact enumeration of all (k!)^n rank orders",
         "choice": f"exact enumeration ({6 ** 5} orders at n = 5, k = 3), with the minimum attainable p "
                   "printed beside the statistic",
         "reason": "the plan requires the minimum attainable p at n = 5 and treats L as a summary statistic",
         "plan_section": "§7.6 3b"},
    ])
    log.info("31_aim3b_trend finished (%s mode)", mode["mode"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
