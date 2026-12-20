"""Tests for the reporting fixes required by `docs/stats-audit/round-1.md` and the G2 domain review.

Everything here is a pure-function test on synthetic frames: the notes must carry the numbers the audit
asks for, must avoid the wording the domain review forbids, and must not depend on any verdict.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from lib import audit_notes as AN  # noqa: E402


def _pairs(k_case, k_control, n_case=200, n_control=300, included=True):
    return pd.DataFrame({"patient": [f"P{i}" for i in range(len(k_case))], "k_case": k_case,
                         "N_case": [n_case] * len(k_case), "k_control": k_control,
                         "N_control": [n_control] * len(k_case),
                         "zero_in_one": [bool(a == 0) != bool(b == 0) for a, b in zip(k_case, k_control)],
                         "included": [included] * len(k_case)})


# ---------------------------------------------------------------- R1 (Major 4; domain review A2)

def test_arm_numerator_note_prints_both_arms_and_avoids_expansion_wording():
    note = AN.arm_numerator_note(_pairs([69, 42, 120], [1, 0, 4]), "Myofibroblasts")
    assert "cells 42-120 in tumour" in note
    assert "against 0-4 in matched normal" in note
    assert "zero in 1 of 3 normal samples" in note
    assert "annotation circularity" in note
    # the only occurrence of the forbidden words is the clause that forbids them
    assert note.count("expansion") == 1 and "no fold-change or 'expansion' wording applies" in note


def test_arm_numerator_note_uses_included_pairs_only():
    df = _pairs([5, 69], [900, 1])
    df.loc[0, "included"] = False
    note = AN.arm_numerator_note(df, "Myofibroblasts")
    assert "cells 69 in tumour" in note and "against 1 in matched normal" in note


def test_continuity_note_counts_zero_in_one_pairs():
    note = AN.continuity_note(_pairs([69, 42, 78, 32, 65, 26, 120, 12, 64], [1, 1, 0, 0, 0, 1, 4, 1, 0]))
    assert "4 of 9 included pairs" in note and "continuity correction" in note


def test_blinding_note_names_r1_and_who_had_seen_the_numerators():
    assert "R1 numerators were seen by the auditor" in AN.BLINDING_NOTE
    assert "orchestrator had not seen them" in AN.BLINDING_NOTE


def test_contractile_annex_note_counts_evaluable_tumours():
    ps = pd.DataFrame({"higher_CONTRACTILE_ANNEX": [True, True, True, True, False, np.nan],
                       "evaluable": [True, True, True, True, True, False]})
    assert "higher in myofibroblasts in 4 of 5 evaluable tumours" in AN.contractile_annex_note(ps)


# ---------------------------------------------------------------- C3 wording (Minor 3; domain review)

def test_c3_note_reports_a_failure_with_the_sibling_caveat_and_keeps_the_frozen_consequence():
    c3 = pd.DataFrame([{"population": "Myofibroblasts", "c3_pass": False, "n_failing_samples": 1,
                        "n_evaluable_samples": 8}])
    note = AN.c3_failure_note(c3, "Myofibroblasts", AN.MYOFIBROBLAST_SIBLING_NOTE)
    assert "failed for `Myofibroblasts` in 1 of 8 evaluable samples" in note
    assert "frozen consequence stands" in note
    assert "Pericytes" in note and "by construction" in note


def test_c3_note_for_a_passing_population_states_the_counterfactual_not_a_failure():
    c3 = pd.DataFrame([{"population": "SPP1+", "c3_pass": True, "n_failing_samples": 0,
                        "n_evaluable_samples": 21}])
    note = AN.c3_failure_note(c3, "SPP1+")
    assert "C3 passed for `SPP1+` (21 evaluable samples)" in note
    assert "would have made this row not testable" in note
    assert "failed" not in note


# ---------------------------------------------------------------- R2 / R5a evaluability (Minor 2)

def test_evaluability_note_says_the_bar_was_unattainable_and_gives_the_counts():
    row = pd.Series({"n_evaluable_tumour_samples": 5, "n_patients": 10, "n_supporting_pairs": 4,
                     "min_supporting_pairs": 8})
    note = AN.evaluability_note(row, AN.R2_COMPARATOR_NOTE)
    assert "5 of 10 tumour samples evaluable, 4 of them supporting, against a bar of 8 of 10" in note
    assert "unattainable" in note
    assert "evaluability outcome, not evidence against the label" in note
    assert "Stromal 2" in note and "MFAP5" in note


def test_evaluability_note_for_r5a_reports_nine_evaluable_and_the_continuum():
    """Round 2, R1: with the bar attainable (9 evaluable, bar 8) the evaluability clause must NOT print."""
    row = pd.Series({"n_evaluable_tumour_samples": 9, "n_patients": 10, "n_supporting_pairs": 7,
                     "min_supporting_pairs": 8})
    note = AN.evaluability_note(row, AN.R5A_CONTINUUM_NOTE)
    assert "7 of 9 evaluable tumour samples support, against a bar of 8 of 10" in note
    assert "the bar was attainable" in note and "unattainable" not in note
    assert "the rule is simply not met and the direction is not against the label" in note
    assert "evaluability outcome" not in note
    assert "Pro-inflammatory" in note and "continuum" in note


# ---------------------------------------------------------------- expression rows (Major 3)

def test_family_p_note_puts_the_patient_level_evidence_beside_the_model_p():
    note = AN.family_p_note("simes", 9, 9, 0.00390625)
    assert "9 of 9 pairs in the predicted direction" in note
    assert "exact signed-rank p = 0.003906" in note
    assert "not patient-level evidence at that order of magnitude" in note


def test_family_p_note_survives_missing_pair_counts():
    note = AN.family_p_note("wald_p_SPP1", np.nan, np.nan, np.nan)
    assert "pair directions NA" in note and "no exact p" in note


def test_simes_driver_note_names_the_smallest_p_gene():
    g = pd.DataFrame({"gene": ["FAP", "CTHRC1", "POSTN"], "pvalue": [1e-10, 4.8e-35, 2e-4]})
    assert "driven by CTHRC1" in AN.simes_driver_note(g, k_set=5)


def test_zero_baseline_note_forbids_a_fold_change():
    note = AN.zero_baseline_note("SPP1", 6, 9, 9)
    assert "0 UMI in 6 of 9 normal pseudobulks" in note and "at most 9 UMI" in note
    assert "direction only" in note and "No fold change may be quoted" in note.replace("no fold", "No fold")


# ---------------------------------------------------------------- correlation rows (Major 5, Minor 9)

@pytest.mark.parametrize("n,expected", [(19, 0.46), (23, 0.41)])
def test_rho_threshold_is_n_used_specific(n, expected):
    assert AN.rho_threshold(n) == pytest.approx(expected, abs=0.01)


def test_correlation_note_has_the_three_strings_the_audit_requires():
    note = AN.correlation_note(0.5748, 19, 23, 0.016398, 0.06, 0.88, 20)
    assert "n_used 19 of 23 tumours" in note
    assert "q = 0.0164" in note
    assert "irrespective of p" in note
    assert "not a nominal result" in note
    assert "|rho| >= 0.46" in note
    assert "across tumours, not across pairs" in note


# ---------------------------------------------------------------- KUL3 rows (Minor 5, 6; R12)

def test_not_testable_note_prints_the_estimate_and_denies_a_null_reading():
    note = AN.not_testable_estimate_note(4.09, 1.2, 7.0, 4, 5)
    assert "the estimate is 4.09" in note and "on 4 usable pairs" in note
    assert "not testable is an inclusion outcome, not a null" in note
    assert "absence of a label is not absence of signal" in note


def test_fixed_notes_carry_the_required_wording():
    assert "heuristic" in AN.Z_UNIT_NOTE and "z units" in AN.Z_UNIT_NOTE
    assert "no test is applied in KUL3" in AN.KUL3_P_NOTE
    assert AN.R4_UNINFORMATIVE_NOTE.startswith("uninformative, not negative")
    assert "not evidence against tumour enrichment" in AN.R4_UNINFORMATIVE_NOTE


# ---------------------------------------------------------------- R11 gate and R7 context (Minor items)

def test_gate_evaluability_note_states_the_biased_subset():
    g = pd.DataFrame([{"n_both": 6, "n_pass": 6}])
    note = AN.gate_evaluability_note(g, 22)
    assert "evaluated in 6 of 22 tumours" in note and "passed in 6" in note
    assert "biased subset" in note


def test_unknown_and_loo_note_carries_both_arms_and_the_loo_range():
    note = AN.unknown_and_loo_note(43.0, 8.0, 1.78, 3.28)
    assert "43.0 % in tumour and 8.0 % in matched normal" in note
    assert "annotation-failure channel" in note
    assert "leave-one-patient-out range of the estimate: 1.78 to 3.28" in note


def test_unknown_and_loo_note_is_empty_without_numbers():
    assert AN.unknown_and_loo_note(np.nan, np.nan, np.nan, np.nan) == ""


def test_not_testable_note_tolerates_a_missing_pair_count():
    """Regression: KUL3 expression rows carry no n_pairs_used (NaN); the note must not crash (2026-12-19)."""
    txt = AN.not_testable_estimate_note(0.86, -0.16, 1.81, float("nan"), 6)
    assert "unrecorded number" in txt and "0.86" in txt
    assert "5 usable pairs" in AN.not_testable_estimate_note(4.27, 1.66, 5.53, 5.0, 6)


def test_not_testable_note_tolerates_a_missing_required_count():
    """Regression: n_pairs_total can also be missing on expression rows (2026-12-19)."""
    txt = AN.not_testable_estimate_note(0.86, -0.16, 1.81, float("nan"), float("nan"))
    assert txt.count("unrecorded number") == 2


# ---------------------------------------------------------------- round 2 (final audit) wording items

def test_arm_numerator_note_drops_the_floor_clause_when_no_normal_is_zero():
    """Round 2, R3: R4's SPP1+ label is present in every normal sample (2-35 cells)."""
    note = AN.arm_numerator_note(_pairs([64, 293, 345], [35, 10, 28]), "SPP1+")
    assert "zero in 0 of 3 normal samples" in note
    assert "present in every matched normal sample" in note
    assert "nearly absent from normal mucosa" not in note
    assert "expansion" not in note
    assert "annotation-circularity caveat" in note


def test_arm_numerator_note_keeps_the_floor_clause_when_a_normal_is_zero():
    note = AN.arm_numerator_note(_pairs([69, 42, 120], [1, 0, 4]), "Myofibroblasts")
    assert "nearly absent from normal mucosa" in note
    assert "present in every matched normal sample" not in note


def test_the_stale_design_n_rho_clause_is_gone_from_the_correlation_rows():
    """Round 2, R2: 'at n = 23 … |rho| >~ 0.42' contradicted the n_used-specific sentence beside it."""
    src = (ROOT / "analysis" / "lib" / "run_correlation.py").read_text(encoding="utf-8")
    assert "0.42" not in src
    assert "a null result is not evidence of no association" in src


def test_the_underpowered_by_design_ledger_reason_speaks_of_tumours_not_pairs():
    """Round 2, R2: R10/R11 are across tumours."""
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "analysis"))
    from lib.report import LEDGER_BY_VERDICT

    bucket, reason = LEDGER_BY_VERDICT["inconclusive (underpowered by design)"]
    assert bucket == "inconclusive"
    assert "pairs" not in reason
    assert "20 usable tumours" in reason and "19 of 23" in reason


def test_the_false_logit_invariance_claim_is_corrected():
    """Round 2, A6: Spearman is NOT invariant to logit((k+0.5)/(N+1)) across samples with different N."""
    src = (ROOT / "analysis" / "15_aim1_correlation.py").read_text(encoding="utf-8")
    assert "Spearman is invariant to the monotone logit transform); the logits" not in src
    assert "was WRONG" in src
    assert "not a monotone function of k/N across samples" in src
