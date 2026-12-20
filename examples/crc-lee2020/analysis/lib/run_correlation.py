"""Correlation targets R10 / R11 for one cohort (shared by analysis/15 [SMC] and 25 [KUL3 descriptive]).

Plan §7.2 / §7.4.3: Spearman rho across tumour samples, two-sided Monte-Carlo permutation p, the numeric
*FAP* gate for R11. In KUL3 these are descriptive only: no consistency label is computed (round-3 C12).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import stats as S
from .aim import (composition_counts, cp10k, load_cell_counts, load_pseudobulk_genes, load_sample_sheet,
                  resolve_gene_set, score_gene_set)

FRACTIONS = {"myofibroblast_of_stromal": "R1", "spp1_of_myeloid": "R4", "treg_of_t": "R7"}
TARGETS = {"R10": ("myofibroblast_of_stromal", "treg_of_t"),
           "R11": ("spp1_of_myeloid", "myofibroblast_of_stromal")}


def fraction_table(cell_counts, cfg, cohort, sheet, min_parent) -> pd.DataFrame:
    excluded = [str(x) for x in cfg["inclusion"]["excluded_subtypes_from_numerator_and_denominator"]]
    tumours = sheet[(sheet.cohort == cohort) & (sheet["class"] == "Tumor") & sheet["passes_min200"]]
    out = pd.DataFrame({"sample": tumours["sample"].astype(str), "patient": tumours["patient"].astype(str)})
    out = out.set_index("sample")
    for name, key in FRACTIONS.items():
        pop = cfg["populations"][key]
        cc = composition_counts(cell_counts, cohort, pop["numerator"], str(pop["denominator_cell_type"]),
                                excluded).set_index("sample")
        out[f"k_{name}"] = [int(cc.loc[s, "k"]) if s in cc.index else np.nan for s in out.index]
        out[f"N_{name}"] = [int(cc.loc[s, "N"]) if s in cc.index else np.nan for s in out.index]
        out[f"frac_{name}"] = out[f"k_{name}"] / out[f"N_{name}"]
        out[f"logit_{name}"] = [S.logit_fraction(k, n) for k, n in zip(out[f"k_{name}"], out[f"N_{name}"])]
        out[f"passes_min_parent_{name}"] = out[f"N_{name}"] >= min_parent
    return out.reset_index()


def r11_gate_eligibility(tumour_cells: dict, myo_cells: dict, cmp_cells: dict, gate_cfg: dict):
    """Tumours "having both pseudobulks" (plan §7.2 R11 gate, amendment 2 / D14 / M-8): tumour with
    >= tumour_min_cells annotated cells AND both the Myofibroblasts and the pooled Stromal 1/2/3 pseudobulk
    with >= both_pseudobulks_min_cells cells. Returns (eligible samples, {excluded sample: reason}) (pure)."""
    tmin = int(gate_cfg["tumour_min_cells"])
    pmin = int(gate_cfg["both_pseudobulks_min_cells"])
    both, excluded = [], {}
    for s, n in tumour_cells.items():
        if n < tmin:
            excluded[s] = f"tumour has {n} < {tmin} cells"
        elif myo_cells.get(s, 0) < pmin or cmp_cells.get(s, 0) < pmin:
            excluded[s] = (f"Myofibroblasts {myo_cells.get(s, 0)} / Stromal 1/2/3 {cmp_cells.get(s, 0)} cells; "
                           f"both need >= {pmin}")
        else:
            both.append(s)
    return both, excluded


def fap_gate(cohort, cfg, groups, sheet, log) -> pd.DataFrame:
    gate_cfg = cfg["stats"]["R11_gate"]
    myo = groups[(groups.level == "Cell_subtype") & (groups.population == "Myofibroblasts")].set_index("sample")
    cmp_ = groups[(groups.level == "pooled") & (groups.population == "Stromal_1_2_3")].set_index("sample")
    t = sheet[(sheet.cohort == cohort) & (sheet["class"] == "Tumor")]
    tumour_cells = {str(r["sample"]): int(r["n_cells"]) for _, r in t.iterrows()}
    both, excluded = r11_gate_eligibility(
        tumour_cells, {str(k): int(v) for k, v in myo["n_cells"].items()},
        {str(k): int(v) for k, v in cmp_["n_cells"].items()}, gate_cfg)
    excl_rows = [{"cohort": cohort, "sample": s, "eligible": False, "note": why} for s, why in excluded.items()]
    if not both:
        return pd.DataFrame(excl_rows + [{"cohort": cohort, "sample": "SUMMARY", "n_both": 0, "n_pass": 0,
                                          "gate_passed": False, "statistic": "none",
                                          "note": "no tumour has both pseudobulks with >= the minimum cells"}])
    ids = [str(myo.loc[s, "group_id"]) for s in both] + [str(cmp_.loc[s, "group_id"]) for s in both]
    raw = load_pseudobulk_genes(cohort, ["FAP"], group_ids=ids)
    expr = cp10k(raw, groups, log1p=True).loc["FAP"]
    umi = raw.loc["FAP"]
    n_detect = int(sum(1 for s in both if float(umi.get(str(myo.loc[s, "group_id"]), 0) or 0) >= 1))
    detected_fraction = n_detect / len(both)
    use_score = detected_fraction < float(gate_cfg["fallback_detection_lt"])
    if use_score:
        sc = score_gene_set(cohort, ids, resolve_gene_set(cfg, "CAF_ACTIVATION"), groups,
                            set_name="CAF_ACTIVATION")
        value = sc["score"]
        statistic = "CAF_ACTIVATION set score (FAP detected in < 50 % of myofibroblast pseudobulks)"
    else:
        value = expr
        statistic = "FAP log1p-CP10K"
    rows = []
    n_pass = 0
    for s in both:
        a = float(value.get(str(myo.loc[s, "group_id"]), np.nan))
        b = float(value.get(str(cmp_.loc[s, "group_id"]), np.nan))
        higher = bool(np.isfinite(a) and np.isfinite(b) and a > b)
        n_pass += int(higher)
        rows.append({"cohort": cohort, "sample": s, "eligible": True, "statistic": statistic,
                     "value_myofibroblasts": a,
                     "value_stromal_1_2_3": b, "higher_in_myofibroblasts": higher,
                     "fap_umi_myofibroblasts": float(umi.get(str(myo.loc[s, "group_id"]), np.nan)),
                     "n_cells_myofibroblasts": int(myo.loc[s, "n_cells"]),
                     "n_cells_stromal_1_2_3": int(cmp_.loc[s, "n_cells"])})
    passed = bool(3 * n_pass >= 2 * len(both))
    rows.extend(excl_rows)
    rows.append({"cohort": cohort, "sample": "SUMMARY", "statistic": statistic, "n_both": len(both),
                 "n_pass": n_pass, "n_fap_detected": n_detect, "fap_detected_fraction": detected_fraction,
                 "rule": str(gate_cfg["rule_integer"]), "gate_passed": passed,
                 "substitution_used": use_score,
                 "note": "substitution recorded as a plan §14 deviation" if use_score else ""})
    if log:
        log.info("R11 FAP gate: statistic=%s n_pass=%d of n_both=%d -> 3*n_pass >= 2*n_both is %s",
                 statistic, n_pass, len(both), passed)
    return pd.DataFrame(rows)



def run_correlation(cfg: dict, cohort: str, groups: pd.DataFrame, log) -> tuple[pd.DataFrame, pd.DataFrame,
                                                                               pd.DataFrame]:
    """Returns (per-tumour fractions, FAP-gate table, target rows)."""
    sp = cfg["stats"]["spearman"]
    min_parent = int(cfg["inclusion"]["min_parent_cells"])
    sheet = load_sample_sheet()
    cell_counts = load_cell_counts()
    frac = fraction_table(cell_counts, cfg, cohort, sheet, min_parent)
    gate = fap_gate(cohort, cfg, groups, sheet, log)
    gate_sum = gate[gate["sample"] == "SUMMARY"]
    gate_passed = bool(gate_sum["gate_passed"].iloc[0]) if not gate_sum.empty else False
    rows = []
    for tid, (xa, xb) in TARGETS.items():
        ok = frac[frac[f"passes_min_parent_{xa}"] & frac[f"passes_min_parent_{xb}"]]
        res = S.permutation_spearman(ok[f"frac_{xa}"].to_numpy(float), ok[f"frac_{xb}"].to_numpy(float),
                                     n_permutations=int(sp["n_permutations"]),
                                     seed=int(sp["permutation_seed"]),
                                     bootstrap_resamples=int(sp["n_resamples"]))
        rows.append({"cohort": cohort, "target_id": tid, "variable_x": xa, "variable_y": xb,
                     "n_tumours_total": int(len(frac)), "n_used": int(res["n_used"]),
                     "min_n_used": int(sp["min_n_used"]), "rho": res["rho"], "p_perm": res["p_perm"],
                     "b_permutations_ge_obs": res["b"], "B": res["B"], "mc_ci_low": res["mc_ci_low"],
                     "mc_ci_high": res["mc_ci_high"], "boot_ci_low": res["boot_ci_low"],
                     "boot_ci_high": res["boot_ci_high"], "ci_used_for_verdict": bool(sp["ci_used_for_verdict"]),
                     "gate_applies": tid == "R11", "gate_passed": gate_passed if tid == "R11" else True,
                     "effect_measure": "Spearman rho across tumours",
                     # round 2, R2: the n_used-specific |rho| threshold is printed by the scorecard's
                     # correlation note; the old design-n clause (n = 23) contradicted it and is removed
                     "notes": "a null result is not evidence of no association (plan §7.2); the |rho| a "
                              "two-sided p < 0.05 needs at the realised n_used is printed in the scorecard "
                              "row"})
        log.info("[%s|%s] rho=%.4g p_perm=%.5g n_used=%d/%d (b=%s)", tid, cohort, res["rho"], res["p_perm"],
                 res["n_used"], len(frac), res["b"])
    return frac, gate, pd.DataFrame(rows)
