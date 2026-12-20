"""Composition-target machinery shared by Aim 1 (script 12) and Aim 2 (script 21).

Everything here works from `results/tables/cell_counts_by_sample.tsv` and `data/processed/sample_sheet.tsv`
only - no h5ad, no per-cell data. Patient is the unit: one (k, N) per sample, one difference per patient.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import stats as S
from .aim import composition_counts, declared_pairs, subtype_counts_in_parent

PAIR_COLUMNS = ["cohort", "target_id", "contrast", "analysis", "patient", "sample_case", "sample_control",
                "k_case", "n_parent_usable_case", "n_parent_all_case", "n_excluded_case", "pct_excluded_case",
                "k_control", "n_parent_usable_control", "n_parent_all_control", "n_excluded_control",
                "pct_excluded_control", "N_case", "N_control", "logit_case", "logit_control",
                "logit_se_case", "logit_se_control", "diff_logit", "diff_pp", "zero_in_both", "zero_in_one",
                "passes_min200_both", "passes_min_parent_both", "included", "exclusion_reason"]


def build_pair_table(cell_counts: pd.DataFrame, sheet: pd.DataFrame, cohort: str, contrast: str,
                     target_id: str, numerator_labels, parent_cell_type: str, excluded_labels,
                     min_parent_cells: int, retain_excluded: bool, analysis: str) -> pd.DataFrame:
    """One row per declared pair with both members' counts, the logit difference and the inclusion flags."""
    counts = composition_counts(cell_counts, cohort, numerator_labels, parent_cell_type, excluded_labels,
                               retain_excluded=retain_excluded)
    by_sample = counts.set_index("sample")
    rows = []
    for p in declared_pairs(sheet, cohort, contrast):
        case, ctrl = p["sample_case"], p["sample_control"]
        if case not in by_sample.index or ctrl not in by_sample.index:
            rows.append({"cohort": cohort, "target_id": target_id, "contrast": contrast, "analysis": analysis,
                         "patient": p["patient"], "sample_case": case, "sample_control": ctrl,
                         "included": False, "exclusion_reason": "compartment absent in a member"})
            continue
        a, b = by_sample.loc[case], by_sample.loc[ctrl]
        n200 = bool(p["passes_min200_case"] and p["passes_min200_control"])
        minpar = bool(a["N"] >= min_parent_cells and b["N"] >= min_parent_cells)
        zero_both = bool(a["k"] == 0 and b["k"] == 0)
        reasons = []
        if not n200:
            reasons.append("a member has < 200 annotated cells")
        if not minpar:
            reasons.append(f"a member has < {min_parent_cells} parent cells in the analysis denominator")
        inc = n200 and minpar
        d = (0.0 if zero_both else
             S.logit_fraction(a["k"], a["N"]) - S.logit_fraction(b["k"], b["N"])) if inc else np.nan
        rows.append({
            "cohort": cohort, "target_id": target_id, "contrast": contrast, "analysis": analysis,
            "patient": p["patient"], "sample_case": case, "sample_control": ctrl,
            "k_case": int(a["k"]), "n_parent_usable_case": int(a["n_parent_usable"]),
            "n_parent_all_case": int(a["n_parent_all"]), "n_excluded_case": int(a["n_excluded_labels"]),
            "pct_excluded_case": float(a["pct_excluded_labels"]),
            "k_control": int(b["k"]), "n_parent_usable_control": int(b["n_parent_usable"]),
            "n_parent_all_control": int(b["n_parent_all"]), "n_excluded_control": int(b["n_excluded_labels"]),
            "pct_excluded_control": float(b["pct_excluded_labels"]),
            "N_case": int(a["N"]), "N_control": int(b["N"]),
            "logit_case": S.logit_fraction(a["k"], a["N"]), "logit_control": S.logit_fraction(b["k"], b["N"]),
            "logit_se_case": S.logit_se(a["k"], a["N"]), "logit_se_control": S.logit_se(b["k"], b["N"]),
            "diff_logit": d,
            "diff_pp": (100.0 * (a["k"] / a["N"] - b["k"] / b["N"])) if (a["N"] > 0 and b["N"] > 0) else np.nan,
            "zero_in_both": zero_both, "zero_in_one": bool((a["k"] == 0) != (b["k"] == 0)),
            "passes_min200_both": n200, "passes_min_parent_both": minpar, "included": inc,
            "exclusion_reason": "; ".join(reasons)})
    df = pd.DataFrame(rows)
    for c in PAIR_COLUMNS:
        if c not in df.columns:
            df[c] = np.nan
    return df[PAIR_COLUMNS]


def paired_from_table(pair_table: pd.DataFrame) -> S.PairedDifferences:
    inc = pair_table[pair_table.included.astype(bool)]
    return S.paired_logit_differences([
        {"patient": r.patient, "k_t": r.k_case, "n_t": r.N_case, "k_n": r.k_control, "n_n": r.N_control}
        for r in inc.itertuples()])


def estimate_paired(pd_obj: S.PairedDifferences, cfg: dict, m_family: int, compute_count_model: bool = True,
                    compute_gee: bool = False, compute_bca: bool = False, aim_cfg: dict | None = None) -> dict:
    """All estimators of plan §7.2 for one composition target / sensitivity row."""
    st = cfg["stats"]
    seed = int(cfg["seed"])
    out = {"n_pairs_total": pd_obj.n_pairs_total, "n_pairs_used": pd_obj.n_used,
           "n_pairs_zero_both": pd_obj.n_pairs_zero_both, "n_pairs_zero_one": pd_obj.n_pairs_zero_one,
           "n_pairs_zero_diff_nonzero_counts": pd_obj.n_pairs_zero_diff_nonzero_counts}
    test = S.wilcoxon_exact(pd_obj.diff, seed=seed)
    out.update({"p_exact": test["p"], "test_used": test["test_used"],
                "ties_in_abs_diff": test["ties_in_abs_diff"],
                "n_concordant_pairs": test["n_concordant_pairs_positive"],
                "n_discordant_pairs_sign": test["n_concordant_pairs_negative"]})
    out["effect"] = S.hodges_lehmann(pd_obj.diff)
    ci = S.walsh_interval(pd_obj.diff, target_level=0.95)
    out.update({"ci_low": ci["ci_low"], "ci_high": ci["ci_high"], "ci_level_exact": ci["ci_level_exact"],
                "ci_order_k": ci["k_order"], "ci_level_note": ci["ci_level_note"]})
    lo, hi = S.leave_one_out_range(pd_obj.d_used)
    out.update({"loo_min": lo, "loo_max": hi})
    out["p_min_attainable"] = S.p_min_attainable(pd_obj.n_used)
    out["bh_threshold_rank1"] = S.bh_threshold_rank1(float(st["fdr"]), int(m_family))
    out.update(S.precision_weighted_estimate(pd_obj))
    out["raw_diff_pp_median"] = float(np.nanmedian(
        100.0 * (pd_obj.k_t / np.where(pd_obj.n_t > 0, pd_obj.n_t, np.nan)
                 - pd_obj.k_n / np.where(pd_obj.n_n > 0, pd_obj.n_n, np.nan)))) if pd_obj.n_pairs_total else np.nan
    out["logit_se_max"] = float(np.nanmax([S.logit_se(k, n) for k, n in
                                           list(zip(pd_obj.k_t, pd_obj.n_t)) + list(zip(pd_obj.k_n, pd_obj.n_n))])) \
        if pd_obj.n_pairs_total else np.nan
    if compute_count_model:
        out.update(S.count_model(pd_obj, usable_if=st["count_model"]["usable_if"],
                                 scale=str(st["count_model"]["scale"]),
                                 drop_zero_both=bool(st["count_model"]["drop_zero_both"])))
    if compute_gee:
        cap = int((aim_cfg or {}).get("estimation", {}).get("gee_max_expanded_rows", 2_000_000))
        out.update(S.gee_sensitivity(pd_obj, cov_type=str(st["gee"]["cov_type"]),
                                     cov_struct=str(st["gee"]["cov_struct"]), max_rows=cap))
    if compute_bca:
        out.update(S.bca_bootstrap_median(pd_obj.d_used, n_resamples=int(st["bootstrap"]["n_resamples"]),
                                          seed=seed))
    return out


def clr_pairs(cell_counts: pd.DataFrame, sheet: pd.DataFrame, cohort: str, contrast: str,
              numerator_labels, parent_cell_type: str, excluded_labels,
              pair_table: pd.DataFrame) -> tuple[np.ndarray, list]:
    """CLR coordinate of the target subtype among all subtypes of the parent compartment (Sensitivity 1)."""
    diffs, patients = [], []
    for r in pair_table[pair_table.included.astype(bool)].itertuples():
        a = subtype_counts_in_parent(cell_counts, cohort, r.sample_case, parent_cell_type, excluded_labels)
        b = subtype_counts_in_parent(cell_counts, cohort, r.sample_control, parent_cell_type, excluded_labels)
        labels = sorted(set(a) | set(b))
        a = {k: a.get(k, 0) for k in labels}
        b = {k: b.get(k, 0) for k in labels}
        diffs.append(S.clr_component(a, numerator_labels) - S.clr_component(b, numerator_labels))
        patients.append(r.patient)
    return np.asarray(diffs, float), patients


def unpaired_secondary(cell_counts: pd.DataFrame, sheet: pd.DataFrame, cohort: str, numerator_labels,
                       parent_cell_type: str, excluded_labels, min_parent_cells: int,
                       target_level: float = 0.95) -> dict:
    """13 tumour-only patients vs the 10 normals (plan §7.2), never a verdict.

    The 10 paired tumour samples are excluded from the tumour arm via `design_role == tumour_only`, so
    no patient is counted twice (this is one of the mistakes the `proportions` trap guards against).
    """
    counts = composition_counts(cell_counts, cohort, numerator_labels, parent_cell_type, excluded_labels)
    s = sheet[sheet.cohort == cohort]
    tumour_only = set(s.loc[s["design_role"].astype(str) == "tumour_only", "sample"].astype(str))
    normals = set(s.loc[s["class"] == "Normal", "sample"].astype(str))
    ok = counts[(counts.N >= min_parent_cells)]
    passing = set(s.loc[s["passes_min200"], "sample"].astype(str))
    x = [S.logit_fraction(r.k, r.N) for r in ok.itertuples()
         if r.sample in tumour_only and r.sample in passing]
    y = [S.logit_fraction(r.k, r.N) for r in ok.itertuples()
         if r.sample in normals and r.sample in passing]
    res = S.unpaired_shift(x, y, target_level=target_level)
    res["n_tumour_only_used"] = len(x)
    res["n_normals_used"] = len(y)
    return res
