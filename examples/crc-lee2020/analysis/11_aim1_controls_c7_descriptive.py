#!/usr/bin/env python
"""11 - Aim 1 (SMC): control C7 (chromosome-arm deviation, descriptive, NON-GATING) and the two
descriptive positive controls outside the three target compartments (plan §7.0).

Run from the project root:
    python analysis/11_aim1_controls_c7_descriptive.py [--cohort SMC] [--contrast tumour_vs_normal] [--force]

Outputs
  results/tables/c7_arm_deviation_<COHORT>.tsv, c7_summary_<COHORT>.tsv
  results/tables/descriptive_positive_controls_<COHORT>.tsv   tip-like EC fraction of EC subtypes and
      IgG+/(IgG+ + IgA+) plasma ratio, per sample, tumour vs matched normal, with the §7.2 paired
      estimand. NO verdict, NO multiplicity family (plan §7.0, domain review F1); the IgG/IgA row is
      read together with the AMBIENT_IG score, which is reported per sample in the same table.

C7 is dropped (and recorded as limitation 9) if data/processed/gene_to_arm.tsv is absent - that is not
an error. Exit code 0 unless an input is missing or malformed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib import stats as S  # noqa: E402
from lib.aim import (analysis_mode, append_decisions, composition_counts_labels, declared_pairs, load_cell_counts,  # noqa: E402
                     load_cfg, load_groups, load_sample_sheet, resolve_gene_set, score_gene_set)
from lib.common import PROCESSED, TABLES, require_root, setup_log  # noqa: E402
from lib.controls_bio import c7_arm_deviation  # noqa: E402
from lib.tableio import read_table_numeric, write_table  # noqa: E402


def descriptive_controls(cohort, cfg, groups, sheet, cell_counts, contrast, log) -> pd.DataFrame:
    """Tip-like EC fraction and IgG/IgA plasma ratio, paired, with the composition estimand."""
    pops = cfg["populations"]
    specs = {"tip_like_ec_fraction": pops["tip_like_ec"], "igg_iga_plasma_ratio": pops["igg_iga_plasma"]}
    min_parent = int(cfg["inclusion"]["min_parent_cells"])
    rows = []
    amb_by_sample = {}
    allg = groups[groups.level == "all"]
    if not allg.empty:
        sc = score_gene_set(cohort, list(allg.group_id), resolve_gene_set(cfg, "AMBIENT_IG"), groups,
                            set_name="AMBIENT_IG")
        meta = allg.set_index("group_id")
        amb_by_sample = {meta.loc[g, "sample"]: float(sc["score"].get(g, np.nan)) for g in allg.group_id}
    for name, spec in specs.items():
        counts = composition_counts_labels(cell_counts, cohort, spec["numerator"], spec["denominator"])
        by_sample = counts.set_index("sample")
        pair_rows = []
        for p in declared_pairs(sheet, cohort, contrast):
            a, b = p["sample_case"], p["sample_control"]
            if a not in by_sample.index or b not in by_sample.index:
                continue
            ra, rb = by_sample.loc[a], by_sample.loc[b]
            inc = bool(p["passes_min200_case"] and p["passes_min200_control"]
                       and ra["N"] >= min_parent and rb["N"] >= min_parent)
            rows.append({"cohort": cohort, "control": name, "contrast": contrast, "level": "per_pair",
                         "patient": p["patient"], "sample_case": a, "sample_control": b,
                         "k_case": int(ra["k"]), "N_case": int(ra["N"]), "k_control": int(rb["k"]),
                         "N_control": int(rb["N"]),
                         "frac_case": float(ra["k"]) / ra["N"] if ra["N"] else np.nan,
                         "frac_control": float(rb["k"]) / rb["N"] if rb["N"] else np.nan,
                         "ambient_ig_score_case": amb_by_sample.get(a, np.nan),
                         "ambient_ig_score_control": amb_by_sample.get(b, np.nan),
                         "included": inc})
            if inc:
                pair_rows.append({"patient": p["patient"], "k_t": ra["k"], "n_t": ra["N"],
                                  "k_n": rb["k"], "n_n": rb["N"]})
        pdo = S.paired_logit_differences(pair_rows)
        test = S.wilcoxon_exact(pdo.diff, seed=int(cfg["seed"]))
        ci = S.walsh_interval(pdo.diff)
        rows.append({"cohort": cohort, "control": name, "contrast": contrast, "level": "summary",
                     "n_pairs_total": pdo.n_pairs_total, "n_pairs_used": pdo.n_used,
                     "n_pairs_zero_both": pdo.n_pairs_zero_both,
                     "effect_hl_logit": S.hodges_lehmann(pdo.diff), "ci_low": ci["ci_low"],
                     "ci_high": ci["ci_high"], "ci_level_exact": ci["ci_level_exact"],
                     "p_exact": test["p"], "test_used": test["test_used"],
                     "verdict": "descriptive only - no verdict, in no multiplicity family"})
        if log:
            log.info("descriptive control %s: n_used=%d HL=%.3g p=%.4g", name, pdo.n_used,
                     S.hodges_lehmann(pdo.diff), test["p"])
    return pd.DataFrame(rows)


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

    out_desc = TABLES / f"descriptive_positive_controls_{cohort}.tsv"
    if out_desc.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_desc.name)
        return 0

    groups = load_groups(cohort)
    sheet = load_sample_sheet()
    cell_counts = load_cell_counts()

    # ---- C7 (optional, descriptive)
    if bool(aim_cfg["controls"]["C7"].get("enabled", True)):
        gpath = PROCESSED / "gene_to_arm.tsv"
        if not gpath.exists():
            log.warning("C7 dropped: %s absent (plan §7.0 C7 feasibility; §10 limitation 9)", gpath)
            write_table(pd.DataFrame([{"cohort": cohort, "c7_available": False,
                                       "note": "gene_to_arm.tsv absent; C7 dropped (limitation 9)"}]),
                        TABLES / f"c7_summary_{cohort}.tsv")
        else:
            g2a = read_table_numeric(gpath)
            log.info("C7 - arm deviation over %d mapped genes ...", len(g2a))
            tabs, summ = c7_arm_deviation(cohort, cfg, aim_cfg, groups, sheet, g2a, log=log)
            for name, df in tabs.items():
                write_table(df if not df.empty else pd.DataFrame([{"note": "no rows"}]),
                            TABLES / f"{name}_{cohort}.tsv")
            if not summ.get("c7_available", False):
                log.warning("C7 not evaluable: %s", summ.get("note", ""))
    else:
        log.info("C7 disabled for this aim (config/aim-%s.yaml)", args.aim)

    # ---- descriptive positive controls
    desc = descriptive_controls(cohort, cfg, groups, sheet, cell_counts, contrast, log)
    write_table(desc, out_desc)
    log.info("wrote %s (%d rows)", out_desc.name, len(desc))

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "C7 numeric rule",
         "options": "analyst proposal (D4) | amendment-2 rule",
         "choice": f"amendment 2 (config controls.C7_*): same-compartment normal reference, autosomes only, "
                   f"IG/TR excluded, reference CP10K >= {cfg['controls']['C7_min_reference_cp10k']}, "
                   f">= {cfg['controls']['C7_min_genes_per_arm']} genes per arm, |median| >= "
                   f"{cfg['controls']['C7_arm_deviation_abs_log2']}, per-sample pattern, cohort by strict majority; "
                   "epithelial-reference rows for other compartments are a descriptive annex",
         "reason": "docs/stats-audit/plan-amendment-2.md §3.2 (D4 changed)",
         "plan_section": "§7.0 C7 (amendment 2)"},
        {"finding": "descriptive positive controls carry no verdict",
         "options": "give them a verdict row | report them outside every family",
         "choice": "reported in their own table with the paired estimand and no verdict",
         "reason": "plan §7.0 and domain review F1: they are outside the three target compartments",
         "plan_section": "§7.0"},
    ])
    log.info("11_aim1_controls_c7_descriptive finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
