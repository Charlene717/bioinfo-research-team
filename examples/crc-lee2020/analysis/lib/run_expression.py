"""Run the expression targets R3, R5b, R9 for one cohort / contrast (shared by analysis/14 and 23).

Plan §7.2 / §7.4.2 exactly: low-count filter first, size factors and dispersions on the full filtered
matrix, `cooks_filter=False`, `independent_filter=False`, `refit_cooks=False`, unshrunken log2FC, NA genes
listed and entering the within-set BH / Simes with p = 1 at the full set size, and the stress-covariate
model reported unconditionally beside the main analysis (the main analysis is the verdict of record).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import stats as S
from . import verdicts as V
from .aim import (all_intervals_inside, load_groups, load_pseudobulk_genes, load_sample_sheet,
                  resolve_gene_set, set_results, set_rule_outcome)
from .controls_bio import c4_sample_scores
from .expression import class_contrast_de, complete_pairs, paired_set_score, subtype_decomposition

# target -> pseudobulk versions, compartment for the stress score, frozen gene set, set-rule parameters
TARGETS = {
    "R3": {"versions": [("all_stromal", "Cell_type", "Stromal cells")], "compartment": "Stromal cells",
           "gene_set": "CAF_ACTIVATION", "annexes": ["CAF_ACTIVATION_ANNEX", "NORMAL_FIBRO",
                                                     "NORMAL_FIBRO_ANNEX"],
           "rule_key": "gene_set_rule_default", "n_up": 3, "verdict_version": "all_stromal"},
    "R5b": {"versions": [("all_myeloid", "Cell_type", "Myeloids")], "compartment": "Myeloids",
            "gene_set": "SPP1_TAM_CORE", "annexes": ["SPP1_TAM_ANNEX"], "rule_key": None, "n_up": 1,
            "verdict_version": "all_myeloid", "single_gene": "SPP1"},
    "R9": {"versions": [("cd8_t_cells", "Cell_subtype", "CD8+ T cells"),
                        ("all_t_cells", "Cell_type", "T cells"),
                        ("all_t_minus_treg", "pooled", "T_cells_minus_Tregs")], "compartment": "T cells",
           "gene_set": "TCELL_CHECKPOINT", "annexes": ["TCELL_CHECKPOINT_ANNEX"],
           "rule_key": "gene_set_rule_R9", "n_up": 2, "verdict_version": "cd8_t_cells"},
}


def stress_model_inputs_ok(stress: pd.Series) -> bool:
    """The stress-adjusted model is fitted only with a finite stress score for every contributing sample;
    otherwise it is NOT replaced by the main design (amendment 2, m-2; plan C10). Pure."""
    return bool(stress is not None and not stress.empty and np.isfinite(stress.to_numpy(float)).all())


def r5b_outcome(lfc: float, p_raw: float, fdr: float) -> dict:
    """R5b's set is {SPP1} (config de.R5b_set): "significantly down" iff log2FC < 0 and raw Wald p < fdr
    (the within-set BH of one gene is the raw p; amendment 2, D16 / M-9). Pure."""
    down = bool(np.isfinite(lfc) and lfc < 0 and np.isfinite(p_raw) and p_raw < fdr)
    up = bool(np.isfinite(lfc) and lfc > 0)
    return {"n_up": int(up), "n_down": int(down), "half_set_down": down}


def stress_rule_met_r3_r9(g_stress: pd.DataFrame, n_up_required: int) -> bool:
    """Stress-adjusted rule for R3/R9 (plan §7.2 / §7.4.2 row 5, amendment 2 D9 / m-1): the adjusted set
    rule is met AND the sign is not reversed, i.e. the mean adjusted unshrunken log2FC over the set genes
    with non-NA statistics is > 0 (a mean within `stats.zero_tolerance_abs` of 0 counts as reversed).
    An empty table (model not fitted) -> not met. Pure."""
    if g_stress is None or g_stress.empty:
        return False
    out = set_rule_outcome(g_stress, n_up_required=n_up_required)
    lfc = g_stress.loc[~g_stress.is_na_gene.astype(bool), "log2FC"].to_numpy(float)
    lfc = lfc[np.isfinite(lfc)]
    if len(lfc) == 0:
        return False
    return bool(out["set_rule_met"] and V.sign_of(float(np.mean(lfc))) > 0)


def run_expression(cfg: dict, cohort: str, contrast: str, targets: list[str], log,
                   apply_significance: bool = True) -> dict:
    """Returns {"targets", "genes", "pairs", "decomposition", "composition"} as DataFrames.

    `apply_significance=False` (KUL3) keeps every statistic but marks the set-rule columns descriptive:
    no significance criterion is applied anywhere in the validation cohort (plan §7.5).
    """
    aim_cfg = cfg["aim"]
    min_cells = int(cfg["inclusion"]["min_cells_per_pseudobulk"])
    fdr = float(cfg["de"]["fdr"])
    na_p = float(cfg["de"]["na_gene_p"])
    margin = float(cfg["de"]["not_reproduced_log2fc_margin"])
    n_cpus = int(aim_cfg["estimation"]["de_n_cpus"])
    groups = load_groups(cohort)
    sheet = load_sample_sheet()

    gene_rows, target_rows, pair_rows = [], [], []
    dec_df, comp_df = pd.DataFrame(), pd.DataFrame()

    for tid in targets:
        spec = TARGETS[tid]
        gset = resolve_gene_set(cfg, spec["gene_set"])
        for version, level, population in spec["versions"]:
            ok, allp = complete_pairs(groups, sheet, cohort, contrast, level, population, min_cells)
            for r in allp:
                pair_rows.append({"cohort": cohort, "target_id": tid, "version": version,
                                  "contrast": contrast, **r})
            log.info("[%s/%s|%s] %s %s: %d of %d declared pairs complete (>= %d cells in both members)",
                     tid, version, contrast, level, population, len(ok), len(allp), min_cells)
            base = {"cohort": cohort, "target_id": tid, "version": version, "contrast": contrast,
                    "level": level, "population": population, "gene_set": spec["gene_set"],
                    "n_complete_pairs": len(ok), "n_declared_pairs": len(allp),
                    "min_complete_pairs": int(cfg["inclusion"]["usable_pairs_expression_smc"]),
                    "is_verdict_version": version == spec["verdict_version"],
                    "significance_applied": bool(apply_significance)}
            if len(ok) < 2:
                target_rows.append({**base, "set_rule_met": False, "stress_set_rule_met": False,
                                    "note": "too few complete pairs; no model fitted"})
                continue

            main_de = class_contrast_de(cohort, cfg, groups, ok, contrast, stress_scores=None, n_cpus=n_cpus)
            stress = c4_sample_scores(cohort, cfg, groups, spec["compartment"],
                                      [p["sample_case"] for p in ok] + [p["sample_control"] for p in ok])
            if not stress_model_inputs_ok(stress):
                # m-2 / plan C10: no stress score -> the adjusted model is NOT fitted with the main design;
                # the stress-adjusted set rule is simply not met
                stress_de = {"results": pd.DataFrame(), "na_genes": [], "design": "",
                             "note": "stress score empty or missing for a contributing sample: stress-adjusted "
                                     "model not fitted -> stress-adjusted set rule not met (plan C10)"}
            else:
                stress_de = class_contrast_de(cohort, cfg, groups, ok, contrast, stress_scores=stress,
                                              n_cpus=n_cpus)
            res_main = main_de["results"]
            if res_main.empty:
                target_rows.append({**base, "set_rule_met": False, "stress_set_rule_met": False,
                                    "note": f"main model not fitted: {main_de['note']}"})
                continue

            g_main = set_results(res_main, gset, na_p, fdr)
            g_main.insert(0, "model", "main")
            g_stress = (set_results(stress_de["results"], gset, na_p, fdr)
                        if not stress_de["results"].empty else pd.DataFrame())
            if not g_stress.empty:
                g_stress.insert(0, "model", "stress_adjusted")
            for g in (g_main, g_stress):
                if not g.empty:
                    g.insert(0, "contrast", contrast)
                    g.insert(0, "version", version)
                    g.insert(0, "target_id", tid)
                    g.insert(0, "cohort", cohort)
                    gene_rows.append(g)
            for annex in spec["annexes"]:
                ga = set_results(res_main, resolve_gene_set(cfg, annex), na_p, fdr)
                ga.insert(0, "model", f"annex:{annex}")
                ga.insert(0, "contrast", contrast)
                ga.insert(0, "version", version)
                ga.insert(0, "target_id", tid)
                ga.insert(0, "cohort", cohort)
                ga["note"] = "annex, reported never scored for a verdict (plan §7.1)"
                gene_rows.append(ga)

            if tid == "R5b":
                sg = spec["single_gene"]
                r5b_set = [str(g) for g in cfg["de"]["R5b_set"]]          # {SPP1}: within-set q = raw p (M-9)
                row_main = set_results(res_main, r5b_set, na_p, fdr)
                row_main = row_main[row_main.gene == sg]
                lfc_main = float(row_main.log2FC.iloc[0]) if not row_main.empty else np.nan
                p_family = float(row_main.pvalue.iloc[0]) if not row_main.empty else na_p
                set_rule_met = bool(np.isfinite(lfc_main) and lfc_main > 0)
                g_s5 = (set_results(stress_de["results"], r5b_set, na_p, fdr)
                        if not stress_de["results"].empty else pd.DataFrame())
                lfc_s = float(g_s5[g_s5.gene == sg].log2FC.iloc[0]) if not g_s5.empty else np.nan
                stress_met = bool(np.isfinite(lfc_s) and V.sign_of(lfc_s) > 0)
                outcome = r5b_outcome(lfc_main, p_family, fdr)
                effect = lfc_main
                ci_low = float(row_main.ci_low_log2fc.iloc[0]) if not row_main.empty else np.nan
                ci_high = float(row_main.ci_high_log2fc.iloc[0]) if not row_main.empty else np.nan
                # audit round 1, Major 3: a patient-level, distribution-free companion to the model-based
                # log2FC (descriptive; no verdict rule reads it). Reported beside the Wald statistics.
                score = paired_set_score(cohort, cfg, groups, ok, f"{sg}_single_gene", genes=[sg])
                score.pop("per_group_scores", None)
                score["score_ci_level"] = np.nan      # the reported interval stays the Wald interval of the model
                # round 1, Major 3 / domain review B1: the normal-arm baseline behind the magnitude
                raw_norm = load_pseudobulk_genes(cohort, [sg], group_ids=[p["group_control"] for p in ok])
                vals = raw_norm.loc[sg].to_numpy(float) if sg in raw_norm.index else np.array([])
                vals = vals[np.isfinite(vals)]
                base = {**base,
                        "normal_groups_scored": int(len(vals)),
                        "normal_groups_zero_umi": int(np.sum(vals == 0)),
                        "normal_max_umi": (float(np.max(vals)) if len(vals) else np.nan),
                        "single_gene": sg}
                rule_text = f"{sg} unshrunken log2FC > 0; down iff log2FC < 0 and raw Wald p < {fdr}"
                all_inside = all_intervals_inside(row_main, margin)
            else:
                outcome = set_rule_outcome(g_main, n_up_required=int(spec["n_up"]))
                set_rule_met = bool(outcome["set_rule_met"])
                p_family = S.simes_p(g_main.pvalue.tolist(), k=len(gset))
                score = paired_set_score(cohort, cfg, groups, ok, spec["gene_set"])
                score.pop("per_group_scores", None)
                stress_met = stress_rule_met_r3_r9(g_stress, int(spec["n_up"]))
                effect, ci_low, ci_high = score["score_hl"], score["score_ci_low"], score["score_ci_high"]
                rule_text = str(cfg["de"][spec["rule_key"]])
                all_inside = all_intervals_inside(g_main, margin)
                lfc_s = np.nan

            target_rows.append({
                **base, "effect_measure": ("SPP1 unshrunken log2FC (Wald interval)" if tid == "R5b"
                                           else "gene-set score HL pseudomedian (exact interval)"),
                "effect": effect, "ci_low": ci_low, "ci_high": ci_high,
                "ci_level_exact": score.get("score_ci_level", np.nan),
                "score_p_exact": score.get("score_p_exact", np.nan),
                # patient-level evidence printed beside the model-based family p (round 1, Major 3)
                "score_pairs_up": score.get("score_pairs_up", np.nan),
                "score_pairs_down": score.get("score_pairs_down", np.nan),
                "n_pairs_scored": score.get("n_pairs_scored", np.nan),
                "score_hl_patient_level": score.get("score_hl", np.nan),
                "p_family": p_family, "p_family_source": ("wald_p_SPP1" if tid == "R5b" else "simes"),
                "set_rule": rule_text, "set_rule_met": set_rule_met,
                "n_genes_up": int(outcome.get("n_up", 0)), "n_genes_down": int(outcome.get("n_down", 0)),
                "half_set_down": bool(outcome.get("half_set_down", False)),
                "all_intervals_inside_margin": bool(all_inside), "margin_log2fc": margin,
                "stress_set_rule_met": bool(stress_met), "stress_design": stress_de.get("design", ""),
                "stress_note": stress_de.get("note", ""), "stress_adjusted_spp1_log2fc": lfc_s,
                "design": main_de["design"], "n_genes_after_filter": main_de["n_genes_after_filter"],
                "na_genes": ",".join(main_de["na_genes"][:20]), "n_na_genes": len(main_de["na_genes"]),
                "na_genes_in_set": ",".join(g_main.loc[g_main.is_na_gene, "gene"]),
                "genes_missing_from_matrix": score.get("genes_missing", ""),
                "note": main_de["note"] + ("" if apply_significance else
                                           "; KUL3: statistics reported, NO significance criterion applied")})

        if tid == "R9":
            ok_t, _ = complete_pairs(groups, sheet, cohort, contrast, "Cell_type", "T cells", min_cells)
            dec_df, comp_df = subtype_decomposition(cohort, cfg, groups, ok_t, "T cells", gset)
            if not dec_df.empty:
                dec_df["contrast"] = contrast
            if not comp_df.empty:
                comp_df["contrast"] = contrast

    return {"targets": pd.DataFrame(target_rows), "genes": pd.concat(gene_rows, ignore_index=True)
            if gene_rows else pd.DataFrame(), "pairs": pd.DataFrame(pair_rows),
            "decomposition": dec_df, "composition": comp_df}
