"""Run the composition targets for one cohort / contrast (shared by analysis/12 [SMC], 21 [KUL3] and
24 [R6, exploratory, KUL3 only]).

The same function produces the primary row and every pre-specified sensitivity row, so that Aim 1 and
Aim 2 use literally the same estimators with identical downstream steps (plan §7.2, §7.5).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import stats as S
from .aim import load_cell_counts, load_sample_sheet
from .composition import (build_pair_table, clr_pairs, estimate_paired, paired_from_table,
                          unpaired_secondary)

def unpaired_target_level(cfg: dict) -> float:
    """Target level parsed from the frozen `config: stats.unpaired_interval_level_rule` (amendment 2, D5)."""
    import re

    rule = str(cfg["stats"]["unpaired_interval_level_rule"])
    m = re.search(r">=\s*([0-9.]+)", rule)
    if not m:
        raise SystemExit(f"ERROR: cannot parse config stats.unpaired_interval_level_rule {rule!r}")
    return float(m.group(1))


POPULATION_KEY = {"R1": "R1", "R4": "R4", "R6": "R6", "R7": "R7"}


def target_spec(cfg: dict, target_id: str) -> dict:
    pop = cfg["populations"][POPULATION_KEY[target_id]]
    labels = [str(x) for x in pop["numerator"]]
    return {"numerator_labels": labels, "parent": str(pop["denominator_cell_type"]),
            "population_name": "+".join(labels) if len(labels) > 1 else labels[0],
            "cohorts": [str(c) for c in pop.get("cohorts", [])] or None,
            "sensitivity_rows": [str(x) for x in pop.get("sensitivity_rows", [])]}


def excluded_label_summary(pair_table: pd.DataFrame, gap_pp: float) -> dict:
    inc = pair_table[pair_table.included.astype(bool)]
    if inc.empty:
        return {"unknown_pct_tumour": np.nan, "unknown_pct_normal": np.nan,
                "annotation_completeness_flag": False, "n_pairs_excluded_gap_gt_threshold": 0,
                "parent_cells_min": np.nan, "parent_cells_median": np.nan}
    t = float(np.nanmean(inc.pct_excluded_case.astype(float)))
    n = float(np.nanmean(inc.pct_excluded_control.astype(float)))
    gap = (inc.pct_excluded_case.astype(float) - inc.pct_excluded_control.astype(float)).abs()
    allN = np.concatenate([inc.N_case.to_numpy(float), inc.N_control.to_numpy(float)])
    return {"unknown_pct_tumour": t, "unknown_pct_normal": n,
            "annotation_completeness_flag": bool(abs(t - n) > float(gap_pp)),
            "n_pairs_excluded_gap_gt_threshold": int((gap > float(gap_pp)).sum()),
            "parent_cells_min": float(np.nanmin(allN)), "parent_cells_median": float(np.nanmedian(allN))}


def run_composition(cfg: dict, cohort: str, contrast: str, targets: list[str], log,
                    include_unpaired: bool = False, c4_flags: dict | None = None,
                    family_label: str = "confirmatory") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (estimates, per-pair rows) for the given targets, with all sensitivity rows."""
    aim_cfg = cfg["aim"]
    inc_cfg = cfg["inclusion"]
    excluded = [str(x) for x in inc_cfg["excluded_subtypes_from_numerator_and_denominator"]]
    m_family = int(cfg["stats"]["families"]["m_fixed"])
    c4_flags = c4_flags or {}
    sheet = load_sample_sheet()
    cell_counts = load_cell_counts()
    labels_present = set(cell_counts.loc[cell_counts.cohort == cohort, "cell_subtype"])

    pair_frames, est_rows = [], []
    for tid in targets:
        spec = target_spec(cfg, tid)
        if spec["cohorts"] and cohort not in spec["cohorts"]:
            log.info("[%s] not defined for cohort %s (plan §7.2); skipped", tid, cohort)
            continue
        parent = spec["parent"]
        present = [x for x in spec["numerator_labels"] if x in labels_present]
        log.info("[%s|%s] %s / %s; labels present: %s", tid, contrast, spec["population_name"], parent,
                 present or "none")

        variants = [("primary", spec["numerator_labels"], int(inc_cfg["min_parent_cells"]), False),
                    ("sens_min50", spec["numerator_labels"], int(inc_cfg["min_parent_cells_sensitivity"]), False),
                    ("sens_retain_excluded", spec["numerator_labels"], int(inc_cfg["min_parent_cells"]), True)]
        for label in spec["sensitivity_rows"]:
            if label in labels_present:
                variants.append((f"sens_label_{label}", [label], int(inc_cfg["min_parent_cells"]), False))
        primary_pd, primary_pt = None, None
        for analysis, labels, min_parent, retain in variants:
            pt = build_pair_table(cell_counts, sheet, cohort, contrast, tid, labels, parent, excluded,
                                  min_parent, retain, analysis)
            pair_frames.append(pt)
            pdo = paired_from_table(pt)
            est = estimate_paired(pdo, cfg, m_family, compute_count_model=True, aim_cfg=aim_cfg)
            est.update(excluded_label_summary(pt, inc_cfg["unknown_gap_flag_pp"]))
            est.update({"cohort": cohort, "target_id": tid, "contrast": contrast, "analysis": analysis,
                        "population": ("+".join(present) if (labels == spec["numerator_labels"] and present)
                                       else ("+".join(labels) if len(labels) > 1 else labels[0])),
                        "parent_compartment": parent, "family": family_label,
                        "effect_measure": "HL pseudomedian of paired logit differences",
                        "min_parent_cells": min_parent,
                        "denominator": "all compartment cells" if retain else "usable parent cells",
                        "c4_flag": bool(c4_flags.get(parent, False)),
                        "labels_used": ",".join(present) or "none present", "notes": ""})
            est_rows.append(est)
            if analysis == "primary":
                primary_pd, primary_pt = pdo, pt
                log.info("[%s|%s] primary: n_pairs=%d n_used=%d zero_both=%d HL=%.4g CI=(%.4g, %.4g) p=%.5g "
                         "count_model=%s", tid, contrast, pdo.n_pairs_total, pdo.n_used,
                         pdo.n_pairs_zero_both, est["effect"], est["ci_low"], est["ci_high"], est["p_exact"],
                         est["count_model_used"])
        if primary_pd is None or primary_pd.n_pairs_total == 0:
            log.warning("[%s|%s] no usable pairs; sensitivity rows skipped", tid, contrast)
            continue

        common = {"cohort": cohort, "target_id": tid, "contrast": contrast,
                  "population": "+".join(present) if present else spec["population_name"], "parent_compartment": parent,
                  "family": family_label, "c4_flag": bool(c4_flags.get(parent, False))}

        d_clr, _ = clr_pairs(cell_counts, sheet, cohort, contrast, spec["numerator_labels"], parent,
                             excluded, primary_pt)
        test = S.wilcoxon_exact(d_clr, seed=int(cfg["seed"]))
        ci = S.walsh_interval(d_clr)
        est_rows.append({**common, "analysis": "sens_clr",
                         "effect_measure": "HL pseudomedian of paired CLR differences",
                         "effect": S.hodges_lehmann(d_clr), "ci_low": ci["ci_low"], "ci_high": ci["ci_high"],
                         "ci_level_exact": ci["ci_level_exact"], "p_exact": test["p"],
                         "test_used": test["test_used"], "n_pairs_total": len(d_clr),
                         "n_pairs_used": test["n_used"],
                         "p_min_attainable": S.p_min_attainable(test["n_used"]),
                         "notes": "sensitivity row, nominal p only (plan §7.3 item 3)"})

        bca = S.bca_bootstrap_median(primary_pd.d_used, int(cfg["stats"]["bootstrap"]["n_resamples"]),
                                     seed=int(cfg["seed"]))
        est_rows.append({**common, "analysis": "sens_bca",
                         "effect_measure": "BCa bootstrap median of paired logit differences",
                         "effect": bca["effect_bca_median"], "ci_low": bca["ci_low_bca"],
                         "ci_high": bca["ci_high_bca"], "n_pairs_used": primary_pd.n_used,
                         "notes": f"never a decision statistic (plan §3); {bca['bca_note']}"})

        gee = S.gee_sensitivity(primary_pd, cov_type=str(cfg["stats"]["gee"]["cov_type"]),
                               cov_struct=str(cfg["stats"]["gee"]["cov_struct"]),
                               max_rows=int(aim_cfg["estimation"]["gee_max_expanded_rows"]))
        est_rows.append({**common, "analysis": "sens_gee",
                         "effect_measure": "GEE class log odds ratio (exchangeable, bias-reduced cov)",
                         "effect": gee["effect_gee"], "ci_low": gee["ci_low_gee"],
                         "ci_high": gee["ci_high_gee"], "p_exact": gee["p_gee"],
                         "n_pairs_used": primary_pd.n_used,
                         "notes": f"secondary to the co-primary fixed-effects GLM; n_clusters="
                                  f"{gee['n_clusters']}; {gee['gee_note']}"})

        if include_unpaired:
            up = unpaired_secondary(cell_counts, sheet, cohort, spec["numerator_labels"], parent, excluded,
                                    int(inc_cfg["min_parent_cells"]),
                                    target_level=unpaired_target_level(cfg))
            est_rows.append({**common, "contrast": "tumour_only_vs_normals_unpaired",
                             "analysis": "sens_unpaired",
                             "effect_measure": "HL shift of logit fractions (Mann-Whitney)",
                             "effect": up["effect"], "ci_low": up["ci_low"], "ci_high": up["ci_high"],
                             "ci_level_exact": up["ci_level_exact"], "p_exact": up["p"],
                             "test_used": up["test_used"],
                             "n_tumour_only_used": up["n_tumour_only_used"],
                             "n_normals_used": up["n_normals_used"],
                             "notes": "descriptive support, never a verdict (plan §7.2); the paired patients "
                                      "are excluded from the tumour arm"})
    est = pd.DataFrame(est_rows)
    front = ["cohort", "target_id", "contrast", "analysis", "population", "parent_compartment", "family",
             "effect_measure", "effect", "ci_low", "ci_high", "ci_level_exact", "p_exact",
             "p_min_attainable", "bh_threshold_rank1", "n_pairs_total", "n_pairs_used", "n_pairs_zero_both",
             "n_pairs_zero_one", "n_concordant_pairs", "effect_weighted", "effect_count_model",
             "ci_low_count", "ci_high_count", "count_model_used"]
    if not est.empty:
        est = est[[c for c in front if c in est.columns] + [c for c in est.columns if c not in front]]
    return est, (pd.concat(pair_frames, ignore_index=True) if pair_frames else pd.DataFrame())
