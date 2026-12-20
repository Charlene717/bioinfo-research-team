"""The four ordered precedence lists of `docs/study-plan.md` §7.4.1-§7.4.4, plus the Aim-2
consistency labels of §7.5, as pure functions.

One function per list. Each takes the computed quantities and returns `(verdict, verdict_rule_id, notes)`
where `verdict_rule_id` is "<section>-<row>" (`config: stats.verdict_rule_id_format`), e.g. "7.4.2-2" vs
"7.4.2-7" for the two rows that share the label *inconclusive (underpowered)* (round-3 C14).

Global rule (plan §7.4 preamble, round-3 C1): **an estimate of exactly 0 has no sign** and therefore
fails any sign-agreement requirement. `sign_agrees()` implements that once for all four lists.

The verdict label strings are returned exactly as the plan writes them, because they are what the
scorecard, the figures and the summaries print. `VERDICT_LABELS` maps each config token
(`config: stats.verdict_precedence*`) to the printed label, so the generator can assert that the
config's ordered token list and the order implemented here agree (`check_precedence_order`).
"""
from __future__ import annotations

import math
from pathlib import Path


def _load_zero_tolerance() -> float:
    """`config: stats.zero_tolerance_abs` (amendment 2, D17): |estimate| <= this has no sign."""
    import yaml

    cfg_path = Path(__file__).resolve().parents[2] / "config" / "config.yaml"
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    return float(cfg["stats"]["zero_tolerance_abs"])


ZERO_TOLERANCE = _load_zero_tolerance()

# config token -> printed verdict label (plan §7.4)
VERDICT_LABELS = {
    "not_testable": "not testable",
    "inconclusive_underpowered_by_design": "inconclusive (underpowered by design)",
    "inconclusive_control_failed": "inconclusive (control failed)",
    "reproduced": "reproduced",
    "inconclusive_transform_sensitive": "inconclusive (transform-sensitive)",
    "inconclusive_estimator_sensitive": "inconclusive (estimator-sensitive)",
    "not_reproduced": "not reproduced",
    "inconclusive_nominal_only": "inconclusive (nominal only)",
    "inconclusive_underpowered": "inconclusive (underpowered)",
    "inconclusive_stress_sensitive": "inconclusive (stress-sensitive)",
    "not_testable_as_test_of_qi2022fap": "not testable as a test of qi2022fap",
    "label_consistent": "label-consistent",
    "label_inconsistent": "label-inconsistent",
    "label_unclear": "label-unclear",
}

# The order each function below implements, as config tokens. The generator compares these with
# config: stats.verdict_precedence* and fails loudly if the frozen config and the code disagree.
IMPLEMENTED_ORDER = {
    "composition": ["not_testable", "inconclusive_underpowered_by_design", "inconclusive_control_failed",
                    "reproduced", "inconclusive_transform_sensitive", "inconclusive_estimator_sensitive",
                    "not_reproduced", "inconclusive_nominal_only", "inconclusive_underpowered"],
    "expression": ["not_testable", "inconclusive_underpowered", "inconclusive_control_failed", "reproduced",
                   "inconclusive_stress_sensitive", "not_reproduced", "inconclusive_underpowered"],
    "correlation": ["not_testable_as_test_of_qi2022fap", "inconclusive_underpowered_by_design",
                    "inconclusive_control_failed", "reproduced", "not_reproduced", "inconclusive_underpowered"],
    "annotation_sanity": ["not_testable", "label_consistent", "label_inconsistent", "label_unclear"],
}


def check_precedence_order(cfg_stats: dict) -> list[str]:
    """Compare the config's ordered token lists with IMPLEMENTED_ORDER. Returns a list of problems."""
    keys = {"composition": "verdict_precedence", "expression": "verdict_precedence_expression",
            "correlation": "verdict_precedence_correlation",
            "annotation_sanity": "verdict_precedence_annotation_sanity"}
    problems = []
    for name, key in keys.items():
        want = IMPLEMENTED_ORDER[name]
        got = list(cfg_stats.get(key, []))
        # the expression list repeats `inconclusive_underpowered` (rows 2 and 7) - compare as written
        if got != want:
            problems.append(f"{key}: config order {got} != implemented order {want}")
    return problems


# --------------------------------------------------------------------------------------
# sign helpers (plan §7.4 preamble; config: stats.zero_estimate_has_no_sign)
# --------------------------------------------------------------------------------------

def sign_of(value, tol: float | None = None) -> int:
    """+1, -1 or 0. An estimate with |value| <= `config: stats.zero_tolerance_abs` (1e-8) - i.e. "exactly 0"
    including floating-point residue of a model fit - or NaN has no sign (amendment 2, D17 / m-5);
    +/-inf keeps its direction."""
    if value is None:
        return 0
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 0
    t = ZERO_TOLERANCE if tol is None else float(tol)
    if math.isnan(v) or abs(v) <= t:
        return 0
    return 1 if v > 0 else -1


def sign_agrees(reference, other) -> bool:
    """`other` agrees with `reference` iff both have a sign and the signs are equal (round-3 C1)."""
    s_ref, s_oth = sign_of(reference), sign_of(other)
    return s_ref != 0 and s_oth != 0 and s_ref == s_oth


def interval_excludes_zero(ci_low, ci_high) -> int:
    """+1 if the interval lies entirely above 0, -1 if entirely below, 0 if it contains 0 / is unknown."""
    try:
        lo, hi = float(ci_low), float(ci_high)
    except (TypeError, ValueError):
        return 0
    if math.isnan(lo) or math.isnan(hi):
        return 0
    if lo > 0 and hi > 0:
        return 1
    if lo < 0 and hi < 0:
        return -1
    return 0


def interval_inside(ci_low, ci_high, margin: float) -> bool:
    """True iff the whole interval lies strictly inside (-margin, +margin)."""
    try:
        lo, hi = float(ci_low), float(ci_high)
    except (TypeError, ValueError):
        return False
    if math.isnan(lo) or math.isnan(hi):
        return False
    return lo > -margin and hi < margin


# --------------------------------------------------------------------------------------
# §7.4.1 Composition targets (R1, R4, R7)
# --------------------------------------------------------------------------------------

def verdict_composition(*, label_present: bool, c5_pass: bool, n_used: int, usable_pairs_for_verdict: int,
                        p_min_attainable: float, p_min_screen: float, c2_pass: bool, c8_pass: bool,
                        predicted_sign: int, hl: float, ci_low: float, ci_high: float, q_bh: float,
                        fdr: float, effect_weighted: float, effect_count_model: float,
                        minimal_interesting_effect: float, below_mie_note: str = "") -> tuple[str, str, str]:
    """Plan §7.4.1, first matching row wins. Returns (verdict, verdict_rule_id, notes)."""
    notes = []

    # row 1 - not testable
    if not label_present or not c5_pass:
        why = "label absent in this cohort" if not label_present else "control C5 failed"
        return VERDICT_LABELS["not_testable"], "7.4.1-1", why

    # row 2 - inconclusive (underpowered by design): n_used < 9, equivalently p_min_attainable > 0.05/m
    screen_fail = (p_min_attainable is not None and not math.isnan(float(p_min_attainable))
                   and float(p_min_attainable) > float(p_min_screen))
    if int(n_used) < int(usable_pairs_for_verdict) or screen_fail:
        return (VERDICT_LABELS["inconclusive_underpowered_by_design"], "7.4.1-2",
                f"n_used = {n_used} < {usable_pairs_for_verdict}; p_min_attainable = {p_min_attainable:.5g} "
                f"vs screen {p_min_screen:.5g}")

    # row 3 - inconclusive (control failed)
    if not c2_pass or not c8_pass:
        failed = ", ".join([n for n, ok in (("C2", c2_pass), ("C8", c8_pass)) if not ok])
        return VERDICT_LABELS["inconclusive_control_failed"], "7.4.1-3", f"{failed} failed"

    excl = interval_excludes_zero(ci_low, ci_high)
    q_ok = (q_bh is not None and not math.isnan(float(q_bh)) and float(q_bh) < float(fdr))
    hl_pred = sign_of(hl) == int(predicted_sign) and sign_of(hl) != 0
    weighted_ok = sign_agrees(hl, effect_weighted)
    count_ok = sign_agrees(hl, effect_count_model)

    row4_but_signs = hl_pred and q_ok and excl == int(predicted_sign)
    row6b_but_signs = excl == -int(predicted_sign)

    # row 4 - reproduced
    if row4_but_signs and weighted_ok and count_ok:
        # plan §7.4.1 row 4 / round-3 O2: the verdict is unchanged, but note a sub-threshold interval
        if interval_inside(ci_low, ci_high, minimal_interesting_effect):
            notes.append(below_mie_note or "effect below the minimal interesting effect")
        return VERDICT_LABELS["reproduced"], "7.4.1-4", "; ".join(notes)

    # row 5 - transform- / estimator-sensitive
    if (row4_but_signs or row6b_but_signs) and not (weighted_ok and count_ok):
        if not count_ok:
            if not weighted_ok:
                notes.append("count and weighted both disagree")
            return (VERDICT_LABELS["inconclusive_transform_sensitive"], "7.4.1-5a",
                    "; ".join(notes + [f"count-model estimate {effect_count_model} fails to agree with HL {hl}"]))
        return (VERDICT_LABELS["inconclusive_estimator_sensitive"], "7.4.1-5b",
                f"precision-weighted estimate {effect_weighted} fails to agree with HL {hl}")

    # row 6 - not reproduced
    if interval_inside(ci_low, ci_high, minimal_interesting_effect):
        return (VERDICT_LABELS["not_reproduced"], "7.4.1-6a",
                f"exact interval entirely inside (-{minimal_interesting_effect}, +{minimal_interesting_effect})")
    if row6b_but_signs and weighted_ok and count_ok:
        return (VERDICT_LABELS["not_reproduced"], "7.4.1-6b",
                "interval excludes 0 in the opposite direction, all three estimates agreeing in sign")

    # row 7 - inconclusive (nominal only)
    if excl == int(predicted_sign) and not q_ok:
        return (VERDICT_LABELS["inconclusive_nominal_only"], "7.4.1-7",
                f"interval excludes 0 in the predicted direction but q = {q_bh} >= {fdr}")

    # row 8 - catch-all
    return VERDICT_LABELS["inconclusive_underpowered"], "7.4.1-8", "everything else (§7.4.1 row 8 catch-all)"


# --------------------------------------------------------------------------------------
# §7.4.2 Expression targets (R3, R5b, R9)
# --------------------------------------------------------------------------------------

def verdict_expression(*, population_present: bool, c5_pass: bool, n_complete_pairs: int,
                       min_complete_pairs: int, c2_pass: bool, c8_pass: bool, c3_pass: bool,
                       c3_applies: bool, q_bh: float, fdr: float, set_rule_met: bool,
                       score_hl_sign_ok: bool, stress_set_rule_met: bool, half_set_down: bool,
                       all_intervals_inside_margin: bool, margin: float) -> tuple[str, str, str]:
    """Plan §7.4.2, first matching row wins. `score_hl_sign_ok` is True for R5b by construction
    (its row-4 clause is the *SPP1* log2FC sign, which is part of `set_rule_met`)."""
    if not population_present or not c5_pass:
        why = "population or comparator absent" if not population_present else "control C5 failed"
        return VERDICT_LABELS["not_testable"], "7.4.2-1", why

    if int(n_complete_pairs) < int(min_complete_pairs):
        return (VERDICT_LABELS["inconclusive_underpowered"], "7.4.2-2",
                f"{n_complete_pairs} complete pairs < {min_complete_pairs}")

    if not c2_pass or not c8_pass or (c3_applies and not c3_pass):
        failed = [n for n, ok in (("C2", c2_pass), ("C8", c8_pass)) if not ok]
        if c3_applies and not c3_pass:
            failed.append("C3 (SPP1+)")
        return VERDICT_LABELS["inconclusive_control_failed"], "7.4.2-3", f"{', '.join(failed)} failed"

    q_ok = (q_bh is not None and not math.isnan(float(q_bh)) and float(q_bh) < float(fdr))
    row4_main = q_ok and bool(set_rule_met) and bool(score_hl_sign_ok)

    if row4_main and bool(stress_set_rule_met):
        return VERDICT_LABELS["reproduced"], "7.4.2-4", ""

    if row4_main and not bool(stress_set_rule_met):
        return (VERDICT_LABELS["inconclusive_stress_sensitive"], "7.4.2-5",
                "main analysis meets row 4 but the stress-adjusted model does not meet the set rule "
                "(or could not be fitted / returned NA for a needed gene)")

    if bool(half_set_down) or bool(all_intervals_inside_margin):
        why = ("at least half of the set is significantly down" if half_set_down
               else f"every set gene's 95 % Wald interval lies inside (-{margin}, +{margin})")
        return VERDICT_LABELS["not_reproduced"], "7.4.2-6", why

    return VERDICT_LABELS["inconclusive_underpowered"], "7.4.2-7", "anything else (§7.4.2 row 7 catch-all)"


# --------------------------------------------------------------------------------------
# §7.4.3 Correlation targets (R10, R11)
# --------------------------------------------------------------------------------------

def verdict_correlation(*, gate_applies: bool, gate_passed: bool, n_used: int, min_n_used: int,
                        c2_pass: bool, rho: float, p_perm: float, q_bh: float, fdr: float) -> tuple[str, str, str]:
    """Plan §7.4.3, first matching row wins."""
    if gate_applies and not gate_passed:
        return (VERDICT_LABELS["not_testable_as_test_of_qi2022fap"], "7.4.3-1",
                "the numeric FAP gate failed; stays in the family with p = 1, reported as a descriptive "
                "Lee-label correlation")

    if int(n_used) < int(min_n_used):
        return (VERDICT_LABELS["inconclusive_underpowered_by_design"], "7.4.3-2",
                f"n_used = {n_used} < {min_n_used} of 23; the permutation p is still computed and enters BH")

    if not c2_pass:
        return VERDICT_LABELS["inconclusive_control_failed"], "7.4.3-3", "C2 failed for a parent compartment"

    q_ok = (q_bh is not None and not math.isnan(float(q_bh)) and float(q_bh) < float(fdr))
    if sign_of(rho) > 0 and q_ok:
        return VERDICT_LABELS["reproduced"], "7.4.3-4", ""

    p_ok = (p_perm is not None and not math.isnan(float(p_perm)) and float(p_perm) < float(fdr))
    if sign_of(rho) < 0 and p_ok:
        return VERDICT_LABELS["not_reproduced"], "7.4.3-5", "association in the opposite direction"

    return VERDICT_LABELS["inconclusive_underpowered"], "7.4.3-6", "anything else (§7.4.3 row 6 catch-all)"


# --------------------------------------------------------------------------------------
# §7.4.4 Annotation-sanity targets (R2, R5a, R8) - separate vocabulary, never "reproduced"
# --------------------------------------------------------------------------------------

def verdict_annotation_sanity(*, label_present: bool, comparator_present: bool, c5_pass: bool,
                              complete_pairs_rule_applies: bool, n_complete_pairs: int,
                              min_complete_pairs: int, c3_applies: bool, c3_pass: bool,
                              set_rule_met: bool, direction_against_label: bool) -> tuple[str, str, str]:
    """Plan §7.4.4 with the round-3 C11 counting rules, first matching row wins."""
    if not label_present or not comparator_present or not c5_pass:
        why = ("label absent" if not label_present else
               "comparator absent" if not comparator_present else "control C5 failed")
        return VERDICT_LABELS["not_testable"], "7.4.4-1", why
    if complete_pairs_rule_applies and int(n_complete_pairs) < int(min_complete_pairs):
        return (VERDICT_LABELS["not_testable"], "7.4.4-1",
                f"{n_complete_pairs} complete pairs < {min_complete_pairs} (R8 rule)")
    if c3_applies and not c3_pass:
        return (VERDICT_LABELS["not_testable"], "7.4.4-1",
                "C3 failed for SPP1+ (the annotation vocabulary has no control-failed label; round-3 C11e)")
    if bool(set_rule_met):
        return VERDICT_LABELS["label_consistent"], "7.4.4-2", ""
    if bool(direction_against_label):
        return VERDICT_LABELS["label_inconsistent"], "7.4.4-3", "direction against the label's definition"
    return (VERDICT_LABELS["label_unclear"], "7.4.4-4",
            "the rule is not met and the direction is not against the label")


# --------------------------------------------------------------------------------------
# §7.5 Aim-2 consistency labels (KUL3). No verdict, no test, "replicated" is never used.
# --------------------------------------------------------------------------------------

CONSISTENCY_LABELS = {
    "directionally_consistent": "directionally consistent",
    "not_consistent": "not consistent",
    "inconclusive": "inconclusive",
    "not_testable": "not testable",
    "no_label_computed": "no consistency label computed",
}


def consistency_label(*, label_present: bool, thresholds_met: bool, n_used: int, min_n_used_for_interval: int,
                      kul_effect: float, kul_ci_low: float, kul_ci_high: float,
                      smc_effect: float, smc_ci_low: float, smc_ci_high: float) -> tuple[str, str, str]:
    """Plan §7.5. Returns (label, rule_id, notes).

    *Directionally consistent* = same sign as SMC AND overlapping exact intervals. *Not consistent* =
    opposite sign with non-overlapping intervals. *Inconclusive* = anything else (a point estimate of
    exactly 0 on either side has no sign and maps to inconclusive). *Not testable* = label missing,
    thresholds unmet, or n_used <= min_n_used_for_interval - 1.
    """
    if not label_present:
        return CONSISTENCY_LABELS["not_testable"], "7.5-not_testable", "label missing in KUL3"
    if not thresholds_met:
        return CONSISTENCY_LABELS["not_testable"], "7.5-not_testable", "sample inclusion thresholds unmet"
    if int(n_used) < int(min_n_used_for_interval):
        return (CONSISTENCY_LABELS["not_testable"], "7.5-not_testable",
                f"n_used = {n_used} after zero-dropping: no useful exact interval exists")
    s_kul, s_smc = sign_of(kul_effect), sign_of(smc_effect)
    if s_kul == 0 or s_smc == 0:
        return (CONSISTENCY_LABELS["inconclusive"], "7.5-inconclusive",
                "a point estimate of exactly 0 has no sign")
    try:
        overlap = (float(kul_ci_low) <= float(smc_ci_high)) and (float(smc_ci_low) <= float(kul_ci_high))
    except (TypeError, ValueError):
        overlap = False
    if math.isnan(float(kul_ci_low)) or math.isnan(float(smc_ci_low)):
        overlap = False
    if s_kul == s_smc and overlap:
        return CONSISTENCY_LABELS["directionally_consistent"], "7.5-consistent", ""
    if s_kul != s_smc and not overlap:
        return CONSISTENCY_LABELS["not_consistent"], "7.5-not_consistent", "opposite sign, non-overlapping intervals"
    if s_kul == s_smc:
        return CONSISTENCY_LABELS["inconclusive"], "7.5-inconclusive", "same sign, non-overlapping intervals"
    return CONSISTENCY_LABELS["inconclusive"], "7.5-inconclusive", "opposite sign with overlapping intervals"
