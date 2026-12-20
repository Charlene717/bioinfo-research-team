"""Row-level caveat notes required by the round-1 statistics audit and the G2 domain review.

Every function here is pure: it takes numbers or a small frame and returns the sentence that goes into a
scorecard `notes` cell or a summary bullet. Nothing here changes a verdict, a label or a threshold; the
frozen rule outcomes are passed in and reproduced verbatim. The wording constraints come from
`docs/stats-audit/round-1.md` (Major 3, 4, 5; Minor 1, 2, 3, 8) and `docs/domain-review.md`
("Results review - Aims 1-2", concerns A1, A2, B1, B2, B4, R2/R5a, C3-Myofibroblasts, R4, R12).
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

BLINDING_NOTE = ("R1 numerators were seen by the auditor before amendment 3 (the per-sample Myofibroblast "
                 "counts of c3_ambient_annex_SMC.tsv; c6-stop-assessment §0); the orchestrator had not seen "
                 "them and the domain expert read them after the outcome")


def _int(v, default=0) -> int:
    try:
        if v is None or (isinstance(v, float) and not np.isfinite(v)):
            return int(default)
        return int(float(v))
    except (TypeError, ValueError):
        return int(default)


def _rng(values) -> str:
    v = [int(x) for x in values]
    return f"{min(v)}-{max(v)}" if v and min(v) != max(v) else (str(v[0]) if v else "NA")


# --------------------------------------------------------------------------------------
# R1 (round 1, Major 4; domain review A2)
# --------------------------------------------------------------------------------------

def arm_numerator_note(per_patient: pd.DataFrame, population: str) -> str:
    """Per-arm numerator ranges of a composition target, from its included primary pairs.

    Direction-only wording: the domain review forbids 'expansion' / 'N-fold' for a label that is
    near-absent from one arm (annotation circularity, concern A2).
    """
    if per_patient is None or per_patient.empty:
        return ""
    inc = per_patient[per_patient.included.astype(str).str.lower().isin(("true", "1"))]
    if inc.empty:
        return ""
    k_t, k_n = _rng(inc.k_case), _rng(inc.k_control)
    n_t, n_n = _rng(inc.N_case), _rng(inc.N_control)
    zero_n = int((inc.k_control.astype(float) == 0).sum())
    txt = (f"per-arm numerators: `{population}` cells {k_t} in tumour (parent {n_t}) against {k_n} in "
           f"matched normal (parent {n_n}), zero in {zero_n} of {len(inc)} normal samples")
    if zero_n == 0:
        # round 2, R3: the "nearly absent from normal mucosa" clause does not fit a label present in every
        # normal sample (e.g. R4's SPP1+, 2-35 cells per normal); only the counts are printed there
        return (f"{txt}; the label is present in every matched normal sample, so the floor wording does not "
                f"apply; the labels were still derived from these same data with both classes clustered "
                f"together, which is an annotation-circularity caveat on any composition contrast")
    return (f"{txt}; the magnitude "
            f"reflects a label nearly absent from normal mucosa (annotation circularity: the labels were "
            f"derived from these same data with both classes clustered together), so the direction is the "
            f"reportable part and no fold-change or 'expansion' wording applies")


def continuity_note(per_patient: pd.DataFrame) -> str:
    if per_patient is None or per_patient.empty:
        return ""
    inc = per_patient[per_patient.included.astype(str).str.lower().isin(("true", "1"))]
    zero_one = int(inc.zero_in_one.astype(str).str.lower().isin(("true", "1")).sum()) if not inc.empty else 0
    return (f"magnitude depends on the +0.5 continuity correction: {zero_one} of {len(inc)} included pairs "
            f"have a zero count in one member")


def c3_failure_note(c3_summary: pd.DataFrame, population: str, sibling_note: str = "") -> str:
    """C3 ambient-annex outcome for one population, with the comparator caveat (round 1, Minor 3)."""
    if c3_summary is None or c3_summary.empty or "population" not in c3_summary.columns:
        return ""
    sub = c3_summary[c3_summary.population.astype(str) == population]
    if sub.empty:
        return ""
    r = sub.iloc[0]
    passed = str(r["c3_pass"]).strip().lower() in ("true", "1")
    n_fail, n_eval = _int(r.get("n_failing_samples")), _int(r.get("n_evaluable_samples"))
    if passed:
        return (f"C3 passed for `{population}` ({n_eval} evaluable samples); a C3 failure would have made "
                f"this row not testable")
    txt = (f"C3 (ambient / purity annex) failed for `{population}` in {n_fail} of {n_eval} evaluable samples "
           f"- the frozen consequence stands")
    return f"{txt}; {sibling_note}" if sibling_note else txt


MYOFIBROBLAST_SIBLING_NOTE = ("in the failing sample the only qualifying sibling is `Pericytes`, which shares "
                              "the contractile genes (ACTA2 / TAGLN / MYL9) with myofibroblasts by "
                              "construction, so the comparison carries little information about whether the "
                              "label is ambient-dominated (domain review)")


def contractile_annex_note(per_sample: pd.DataFrame) -> str:
    """CONTRACTILE_ANNEX outcome, which §7.2 R2 attaches as a caveat to R1, R10 and R11 (Major 4 item 3)."""
    if per_sample is None or per_sample.empty or "higher_CONTRACTILE_ANNEX" not in per_sample.columns:
        return ""
    sub = per_sample[per_sample.higher_CONTRACTILE_ANNEX.notna()
                     & per_sample.evaluable.astype(str).str.lower().isin(("true", "1"))]
    if sub.empty:
        return ""
    n_hi = int(sub.higher_CONTRACTILE_ANNEX.astype(str).str.lower().isin(("true", "1")).sum())
    return (f"CONTRACTILE_ANNEX higher in myofibroblasts in {n_hi} of {len(sub)} evaluable tumours - "
            f"pericyte / smooth-muscle contamination caveat (plan §7.2 R2), carried on R1, R10 and R11")


# --------------------------------------------------------------------------------------
# annotation-sanity rows (round 1, Minor 1 and 2; domain review R2 / R5a)
# --------------------------------------------------------------------------------------

def evaluability_note(summary_row: pd.Series, comparator_desc: str = "") -> str:
    """'label-unclear' is an evaluability outcome when the bar cannot be reached (Minor 2, domain review)."""
    if summary_row is None or len(summary_row) == 0:
        return ""
    n_eval = _int(summary_row.get("n_evaluable_tumour_samples"))
    n_pat = _int(summary_row.get("n_patients"))
    n_sup = _int(summary_row.get("n_supporting_pairs"))
    bar = _int(summary_row.get("min_supporting_pairs"))
    # round 2, R1: the "evaluability outcome" clause is printed ONLY when the bar could not be reached
    unattainable = bool(bar and n_eval and n_eval < bar)
    if unattainable:
        txt = (f"evaluability: {n_eval} of {n_pat} tumour samples evaluable, {n_sup} of them supporting, "
               f"against a bar of {bar} of {n_pat}; the bar was unattainable with this number of evaluable "
               f"samples, so the label is an evaluability outcome, not evidence against the label")
    else:
        txt = (f"evaluability: {n_sup} of {n_eval} evaluable tumour samples support, against a bar of {bar} "
               f"of {n_pat}; the bar was attainable, so the rule is simply not met and the direction is not "
               f"against the label")
    return f"{txt}; {comparator_desc}" if comparator_desc else txt


R2_COMPARATOR_NOTE = ("the comparator `Stromal 1/2/3` has few cells in the tumours where R1 is large (the two "
                      "targets are arithmetically coupled), and it is itself partly CAF-like - `Stromal 2` "
                      "carries MMP11 / POSTN / TGFBI and `Stromal 3` is the MFAP5+ adventitial population "
                      "(stromal_subtype_top_markers_SMC.tsv), so a contractile label need not beat it on "
                      "collagen (domain review)")

R5A_CONTINUUM_NOTE = ("in the non-supporting tumour samples the sibling with higher SPP1 is the monocyte-like "
                      "`Pro-inflammatory` label, consistent with a monocyte-to-macrophage continuum rather "
                      "than a label failure (domain review B3)")


# --------------------------------------------------------------------------------------
# expression rows (round 1, Major 3)
# --------------------------------------------------------------------------------------

def family_p_note(p_family_source: str, k_up, n_pairs, p_exact) -> str:
    """The model-based family p beside the patient-level evidence it is not (Major 3)."""
    k, n = _int(k_up, -1), _int(n_pairs, -1)
    pair_txt = (f"{k} of {n} pairs in the predicted direction" if k >= 0 and n > 0 else "pair directions NA")
    p_txt = (f"exact signed-rank p = {float(p_exact):.4g}" if p_exact is not None
             and np.isfinite(float(p_exact)) else "no exact p")
    return (f"family p is the pre-specified {p_family_source or 'model-based'} p; it reflects the model's "
            f"dispersion assumptions, not patient-level evidence at that order of magnitude; patient-level "
            f"evidence is {pair_txt}, {p_txt}")


def simes_driver_note(per_gene: pd.DataFrame, k_set: int | None = None) -> str:
    """Name the gene whose p drives a Simes family p (Major 3)."""
    if per_gene is None or per_gene.empty or "pvalue" not in per_gene.columns:
        return ""
    sub = per_gene[np.isfinite(per_gene.pvalue.astype(float))]
    if sub.empty:
        return ""
    r = sub.sort_values("pvalue").iloc[0]
    k = k_set if k_set else len(sub)
    return (f"the Simes family p is driven by {r['gene']} (raw p = {float(r['pvalue']):.3g}; Simes = "
            f"{k} x the smallest p when the smallest p dominates)")


def zero_baseline_note(gene: str, n_zero: int, n_total: int, max_umi=None) -> str:
    """R5b / CXCL13-type floor artefact: the magnitude is not an effect size (Major 3; domain review B1)."""
    extra = f", at most {int(max_umi)} UMI in any normal" if max_umi is not None and np.isfinite(float(max_umi)) else ""
    return (f"normal-arm baseline is zero: {gene} has 0 UMI in {n_zero} of {n_total} normal pseudobulks{extra}, "
            f"so the log2FC magnitude is not interpretable - direction only ('detected in tumour, undetected "
            f"in normal'); no fold change may be quoted")


# --------------------------------------------------------------------------------------
# correlation rows (round 1, Major 5 and Minor 9)
# --------------------------------------------------------------------------------------

def rho_threshold(n_used: int) -> float:
    """|rho| needed for a two-sided p < 0.05 at this n (t approximation), i.e. the n_used-specific value."""
    n = int(n_used)
    if n < 4:
        return float("nan")
    from scipy import stats as ss
    t = float(ss.t.ppf(0.975, n - 2))
    return float(t / math.sqrt(t * t + n - 2))


def correlation_note(rho, n_used, n_total, q_bh, ci_low, ci_high, min_n_used) -> str:
    """The wording Major 5 asks for: the rule is right, the words were not."""
    thr = rho_threshold(n_used)
    return (f"rho = {float(rho):.3g} (bootstrap interval {float(ci_low):.3g} to {float(ci_high):.3g}), "
            f"n_used {int(n_used)} of {int(n_total)} tumours (dropped for too few usable cells, an "
            f"outcome-independent rule fixed before the data), BH q = {float(q_bh):.3g}. The plan "
            f"pre-declares fewer than {int(min_n_used)} usable tumours as inconclusive (underpowered by "
            f"design) irrespective of p, so this is neither support for nor evidence against the target, "
            f"and it is not a nominal result; at n_used = {int(n_used)} a two-sided p < 0.05 needs "
            f"|rho| >= {thr:.2f}. This is across tumours, not across pairs. A shared sample-level yield "
            f"component can move both fractions together.")


# --------------------------------------------------------------------------------------
# KUL3 rows (round 1, Minor 5, 6; domain review R12)
# --------------------------------------------------------------------------------------

def gate_evaluability_note(gate_summary: pd.DataFrame, n_tumours_total) -> str:
    """How many tumours the R11 FAP gate could be evaluated in (round 1, Minor; domain review R11)."""
    if gate_summary is None or gate_summary.empty or "n_both" not in gate_summary.columns:
        return ""
    r = gate_summary.iloc[0]
    n_both, n_pass = _int(r.get("n_both")), _int(r.get("n_pass"))
    total = _int(n_tumours_total, n_both)
    return (f"gate evaluability: the FAP gate could be evaluated in {n_both} of {total} tumours (both "
            f"stromal pseudobulks >= the cell minimum) and passed in {n_pass} of them; those {n_both} are "
            f"the subset of tumours that still have non-myofibroblast fibroblasts, which is a biased subset")


def unknown_and_loo_note(unknown_t, unknown_n, loo_min, loo_max) -> str:
    """`Unknown` share per arm and the leave-one-patient-out range beside a composition row."""
    bits = []
    if unknown_t is not None and np.isfinite(float(unknown_t)):
        bits.append(f"`Unknown` share of the parent compartment: {float(unknown_t):.1f} % in tumour and "
                    f"{float(unknown_n):.1f} % in matched normal, which is an annotation-failure channel "
                    f"that can move the fraction without any change in biology")
    if loo_min is not None and np.isfinite(float(loo_min)):
        bits.append(f"leave-one-patient-out range of the estimate: {float(loo_min):.3g} to "
                    f"{float(loo_max):.3g}, so no single patient drives the direction")
    return "; ".join(bits)


def _n_txt(n) -> str:
    """Integer text for a pair count; 'an unrecorded number of' when the count is missing (expression rows)."""
    try:
        f = float(n)
    except (TypeError, ValueError):
        return "an unrecorded number of"
    return str(int(f)) if np.isfinite(f) else "an unrecorded number of"


def not_testable_estimate_note(effect, ci_low, ci_high, n_used, n_needed) -> str:
    """Print the estimate beside a 'not testable' label so it is not read as absence of signal (R12)."""
    if effect is None or not np.isfinite(float(effect)):
        return "no estimate available"
    return (f"not testable is an inclusion outcome, not a null: the estimate is {float(effect):.3g} "
            f"(interval {float(ci_low):.3g} to {float(ci_high):.3g}) on {_n_txt(n_used)} usable pairs, below the "
            f"{_n_txt(n_needed)} eligible pairs the plan requires for a consistency label; absence of a label is "
            f"not absence of signal")


Z_UNIT_NOTE = ("score HL is in cohort-specific z units (standardised within each cohort), so interval overlap "
               "between cohorts is a heuristic and is reported as such (plan §7.5, amendment 2)")

KUL3_P_NOTE = ("descriptive; no test is applied in KUL3 (plan §7.5): p and interval are printed for the "
               "reader, no threshold is applied and no q is computed")

R4_UNINFORMATIVE_NOTE = ("uninformative, not negative: the normal-arm `SPP1+` label carries cells with no SPP1 "
                         "transcript (domain review B2), which shrinks the paired difference towards zero; "
                         "this row is not evidence against tumour enrichment of SPP1+ macrophages")
