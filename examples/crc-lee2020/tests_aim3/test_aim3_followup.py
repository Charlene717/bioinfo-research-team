"""Tests for the Aim-3 reporting fixes asked for after the round-1 audit (item D).

All pure-function tests: which plan criterion decided a ledger row, what the row does and does not show,
why a 3c row has the number of scorable pairs it has, and that the domain review's five hypotheses enter
the ledger legally (frozen verdict vocabulary, no forbidden words, every column present).
"""
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from lib_aim3 import assoc, common3, lr, trend  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
AIM3 = yaml.safe_load((ROOT / "config" / "aim-3.yaml").read_text(encoding="utf-8"))
CFG3 = {**CFG, "aim": AIM3}


# ---------------------------------------------------------------- 3d: which criterion is unmet

def test_3d_is_inconclusive_by_criterion_when_no_verdict_exists():
    v, why = common3.outcome_3d(direction_unchanged=True, n_patients_paired=10, verdict_exists=False,
                                purity_by_resolution={0.4: 0.8428, 0.8: 0.9054})
    assert v == "inconclusive"
    assert "no verdict was issued" in why
    assert "inconclusive BY CRITERION, not by the numbers" in why
    assert "10 paired patients" in why
    assert "resolution 0.4: match purity 0.843" in why and "resolution 0.8: match purity 0.905" in why
    assert "sets no numeric purity bar" in why


def test_3d_support_and_contradict_branches_need_a_verdict_to_exist():
    v, _ = common3.outcome_3d(True, 10, True, {0.4: 0.9})
    assert v == "support"
    v, why = common3.outcome_3d(False, 10, True, {0.4: 0.9})
    assert v == "contradict" and "depends on the label definition" in why


def test_3d_outcome_labels_stay_inside_the_frozen_ledger_vocabulary():
    for args in [(True, 10, False, {0.4: 0.9}), (True, 10, True, {0.4: 0.9}), (False, 10, True, {0.4: 0.9})]:
        assert common3.outcome_3d(*args)[0] in common3.LEDGER_VERDICTS


# ---------------------------------------------------------------- 3a: what was and was not shown

def _rows():
    return [{"pair": "a__b", "partial_rho_adjusted": 0.3085, "partial_ci_low": -0.6869,
             "partial_ci_high": 0.8983, "partial_loo_sign_stable": False, "rho_unadjusted": 0.3105,
             "rho_ci_low": -0.1692},
            {"pair": "a__c", "partial_rho_adjusted": 0.4673, "partial_ci_low": -0.4302,
             "partial_ci_high": 0.9317, "partial_loo_sign_stable": True, "rho_unadjusted": 0.5526,
             "rho_ci_low": 0.0303},
            {"pair": "b__c", "partial_rho_adjusted": -0.1732, "partial_ci_low": -0.9696,
             "partial_ci_high": 0.8976, "partial_loo_sign_stable": False, "rho_unadjusted": 0.1053,
             "rho_ci_low": -0.4523}]


def test_3a_interpretation_separates_the_criterion_from_a_claim_of_no_association():
    rows = _rows()
    verdict, reason = assoc.support_3a(rows, {"a__b": 0, "a__c": -1, "b__c": 1})
    text = assoc.interpretation_3a(rows, verdict, reason)
    assert verdict == "contradict"                       # the plan's instability wording
    assert "Criterion (plan §7.6 3a)" in text
    assert "What was shown: the partial rho is positive for 2 of 3 pairs" in text
    assert "leave-one-out sign is unstable for 2 of 3" in text
    assert "What was NOT shown: that the three fractions do not co-vary" in text
    assert "uninformative about the absence of an association" in text
    assert "not a statement that the hypothesis is false" in text


def test_3a_interpretation_quotes_the_interval_widths():
    text = assoc.interpretation_3a(_rows(), "contradict", "reason")
    assert "1.36 to 1.87" in text                        # min and max bootstrap interval width


def test_3a_interpretation_handles_an_empty_table():
    assert "neither branch" in assoc.interpretation_3a([], "inconclusive", "")


# ---------------------------------------------------------------- 3c: scorability

def test_scorability_note_shows_the_chain_of_counts():
    note = lr.scorability_note(n_declared=10, n_case_both=2, n_control_both=0, n_contributing=0,
                               min_cells=20)
    assert "scorable pairs: 0 of 10 declared pairs" in note
    assert ">= 20-cell pseudobulk minimum in the same sample in 2 case samples and 0 matched-normal" in note
    assert "evaluability outcome" in note and "not a measured absence" in note


def test_3c_not_evaluable_statement_declines_the_unplanned_unpaired_table():
    txt = lr.NOT_EVALUABLE_PAIRED
    assert "not evaluable in this paired design" in txt
    assert "NOT part of the plan's §7.6 3c specification" in txt
    assert "would need a plan amendment" in txt
    assert "not that co-occurrence is absent" in txt


# ---------------------------------------------------------------- the domain review's hypotheses

def test_domain_review_hypotheses_are_legal_ledger_rows():
    assert len(common3.DOMAIN_REVIEW_HYPOTHESES) == 5
    ids = [r["analysis"] for r in common3.DOMAIN_REVIEW_HYPOTHESES]
    assert ids == ["H-1", "H-2", "H-3", "H-4", "H-5"]
    for r in common3.DOMAIN_REVIEW_HYPOTHESES:
        row = common3.ledger_row(**r)                    # raises if the verdict is outside the vocabulary
        assert set(row) == set(common3.LEDGER_COLUMNS)
        assert row["mechanism_established"] == "NO"
        assert row["criterion_and_what_was_shown"]


def test_only_h4_is_linked_to_an_analysis_the_rest_are_marked_untested():
    by_id = {r["analysis"]: r for r in common3.DOMAIN_REVIEW_HYPOTHESES}
    assert by_id["H-4"]["verdict"] == "inconclusive"
    assert "3d bears on it" in by_id["H-4"]["criterion_and_what_was_shown"]
    for h in ("H-1", "H-2", "H-3", "H-5"):
        assert by_id[h]["verdict"] == "not run"
        assert "NOT tested by any analysis in this plan" in by_id[h]["criterion_and_what_was_shown"]


def test_the_new_ledger_text_carries_no_forbidden_vocabulary():
    words = common3.forbidden_words(CFG3)
    for r in common3.DOMAIN_REVIEW_HYPOTHESES:
        for key, value in r.items():
            assert not common3.find_forbidden(str(value), words), (r["analysis"], key)
    v, why = common3.outcome_3d(True, 10, False, {0.4: 0.84})
    assert not common3.find_forbidden(why, words)
    assert not common3.find_forbidden(assoc.interpretation_3a(_rows(), v, "reason"), words)
    assert not common3.find_forbidden(lr.NOT_EVALUABLE_PAIRED, words)
    assert not common3.find_forbidden(lr.scorability_note(10, 2, 0, 0, 20), words)


def test_the_criterion_column_is_part_of_the_ledger_contract():
    assert "criterion_and_what_was_shown" in common3.LEDGER_COLUMNS
    # and it sits beside the verdict so a reader cannot see one without the other
    i = common3.LEDGER_COLUMNS.index("verdict")
    assert common3.LEDGER_COLUMNS[i + 1] == "criterion_and_what_was_shown"


# ================================================================ round 2 (final audit) items

def test_3c_permutation_p_is_blanked_with_a_note_and_the_column_is_kept():
    """A1: the null drew score levels while the statistic is a difference, so the p is not reported."""
    src = (ROOT / "analysis" / "32_aim3c_lr_cooccurrence.py").read_text(encoding="utf-8")
    assert '"p_permutation_nominal": np.nan' in src          # blanked, column kept
    assert "PERMUTATION_P_BLANKED_NOTE" in src
    assert "deviation A3-13" in src
    sys.path.insert(0, str(ROOT / "analysis"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("_c3", ROOT / "analysis" / "32_aim3c_lr_cooccurrence.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    note = mod.PERMUTATION_P_BLANKED_NOTE
    assert "score levels" in note and "tumour-minus-normal difference" in note
    assert "not a valid p" in note and "not reported" in note


def test_support_3c_reason_no_longer_claims_the_null_was_not_computable():
    v, why = lr.support_3c(0, 2, 0, 0, True, float("nan"),
                           {"smc_min_pairs_up": 8, "kul3_core_min_pairs_up": 4})
    assert v == "inconclusive"
    assert "not reported (invalid as implemented; deviation A3-13)" in why
    assert "not computable" not in why


def test_a3_13_and_a3_13b_are_recorded_in_the_deviations_file():
    txt = (ROOT / "docs" / "deviations-proposed-aim3.md").read_text(encoding="utf-8")
    assert "**A3-13**" in txt and "**A3-13b**" in txt
    assert "not a valid p" in txt
    assert "vanishes after adjustment" in txt


def test_3b_border_content_note_states_the_cms_zero_construction():
    """A2: CMS share is 0 in every border sample by annotation construction."""
    content = pd.DataFrame([
        {"sample": "KUL01-T", "patient": "KUL01", "class": "Tumor", "frac_cells_with_CMS_subtype": 0.38,
         "colonocyte_terminal_score": -0.679},
        {"sample": "KUL01-B", "patient": "KUL01", "class": "Border", "frac_cells_with_CMS_subtype": 0.0,
         "colonocyte_terminal_score": -0.680},
        {"sample": "KUL01-N", "patient": "KUL01", "class": "Normal", "frac_cells_with_CMS_subtype": 0.0,
         "colonocyte_terminal_score": 1.840},
        {"sample": "KUL19-T", "patient": "KUL19", "class": "Tumor", "frac_cells_with_CMS_subtype": 0.18,
         "colonocyte_terminal_score": -0.648},
        {"sample": "KUL19-B", "patient": "KUL19", "class": "Border", "frac_cells_with_CMS_subtype": 0.0,
         "colonocyte_terminal_score": 0.078},
        {"sample": "KUL19-N", "patient": "KUL19", "class": "Normal", "frac_cells_with_CMS_subtype": 0.0,
         "colonocyte_terminal_score": 1.054},
    ])
    note = trend.border_content_note(content)
    assert "CMS share is 0 in every border sample by annotation construction" in note
    assert "is not a malignant share" in note
    assert "frac_epithelial mixes normal and malignant epithelium" in note
    assert "tumour-like in KUL01-B (-0.68)" in note
    assert "intermediate in KUL19-B (0.08)" in note
    assert "cannot be distinguished from a dose of tumour tissue" in note


def test_border_content_note_reports_a_missing_score_as_na():
    content = pd.DataFrame([
        {"sample": "KUL28-T", "patient": "KUL28", "class": "Tumor", "frac_cells_with_CMS_subtype": 0.09,
         "colonocyte_terminal_score": -0.667},
        {"sample": "KUL28-B", "patient": "KUL28", "class": "Border", "frac_cells_with_CMS_subtype": 0.0,
         "colonocyte_terminal_score": float("nan")},
        {"sample": "KUL28-N", "patient": "KUL28", "class": "Normal", "frac_cells_with_CMS_subtype": 0.0,
         "colonocyte_terminal_score": -0.058},
    ])
    assert "it is NA in KUL28-B" in trend.border_content_note(content)


def _rows_with_df():
    rows = _rows()
    for r in rows:
        r["n_covariates_informative"] = 6
        r["n_used"] = 19
    return rows


def test_3a_attenuation_is_not_called_a_vanished_association():
    """A3: the most stable pair must not be described as 'does not survive adjustment'."""
    rows = _rows_with_df()
    verdict, reason = assoc.support_3a(rows, {"a__b": 0, "a__c": -1, "b__c": 1})
    assert verdict == "contradict"                    # unchanged: the leave-one-out clause fires
    assert "attenuated, not vanished" in reason
    assert "6 rank covariates at 12 residual df" in reason
    assert "deviation A3-13b" in reason
    assert "leave-one-out instability clause" in reason


def test_3a_text_reports_the_covariate_columns_and_residual_df():
    rows = _rows_with_df()
    text = assoc.interpretation_3a(rows, "contradict", "reason")
    assert "19 usable tumours and 6 covariate columns (12 residual df)" in text
    assert "four covariates" not in text


def test_3a_text_carries_the_rho_scale_note():
    """A6: R10 uses fractions, 3a continuity-corrected logits, so the two rho values differ."""
    text = assoc.interpretation_3a(_rows_with_df(), "contradict", "reason")
    assert "R10 (Aim 1) computes Spearman rho on the within-compartment FRACTIONS" in text
    assert "not a monotone function of k/N" in text
    assert "the R10 verdict uses fractions and is unaffected" in text


def test_3d_purity_text_lists_every_matched_cluster():
    """A4: res 0.8 matched three clusters to Myofibroblasts; all three purities are printed."""
    v, why = common3.outcome_3d(True, 10, False, {0.4: [0.8428], 0.8: [0.9054, 0.9462, 0.9930]},
                                rule_version="Under the plan's §6 inclusion rule the same comparison uses 9 "
                                             "pairs (resolution 0.4: HL 5.476 over 9 pairs).")
    assert v == "inconclusive"
    assert "resolution 0.4: match purity 0.843" in why
    assert "resolution 0.8: match purity 0.905, 0.946, 0.993 (3 matched clusters)" in why
    assert "10 paired patients" in why
    assert "patients with both a tumour and a matched-normal re-derived fraction" in why
    assert "§6 inclusion rule the same comparison uses 9 pairs" in why


def test_3d_text_says_it_is_not_independent_evidence():
    _, why = common3.outcome_3d(True, 10, False, {0.4: 0.84})
    assert "re-uses the same data" in why
    assert "not independent evidence" in why
    assert "fed nothing back into Aims 1-2" in why


def test_h4_says_the_reclustering_is_not_independent():
    by_id = {r["analysis"]: r for r in common3.DOMAIN_REVIEW_HYPOTHESES}
    assert "re-uses these same cells" in by_id["H-4"]["criterion_and_what_was_shown"]


def test_ledger_verdict_cell_qualifies_without_touching_the_frozen_word():
    cell = common3.ledger_verdict_cell("3a", "contradict",
                                       common3.ledger_qualifier("3a", "contradict"))
    assert cell == "contradict (plan's leave-one-out instability clause; uninformative about absence)"
    assert common3.ledger_verdict_cell("3d", "inconclusive",
                                       common3.ledger_qualifier("3d", "inconclusive")).startswith(
        "inconclusive (by criterion:")
    assert common3.ledger_verdict_cell("3b", "inconclusive",
                                       common3.ledger_qualifier("3b", "inconclusive")) == "inconclusive"
    # the frozen vocabulary word is always the first token, so a reader and a grep still see it
    for (a, _v0), q in common3.LEDGER_QUALIFIERS.items():
        for v in common3.LEDGER_VERDICTS:
            assert common3.ledger_verdict_cell(a, v, q).split(" (")[0] == v


def test_the_3a_qualifier_only_names_the_instability_clause_when_it_fired():
    """The clause named in the cell must be the clause that actually decided the row."""
    assert "leave-one-out instability" in common3.ledger_qualifier("3a", "contradict")
    assert "leave-one-out instability" not in common3.ledger_qualifier("3a", "inconclusive")
    assert "three-part support criterion is not met" in common3.ledger_qualifier("3a", "inconclusive")
    assert common3.ledger_qualifier("3a", "support") == ""
    # the 3c qualifier is supplied by the caller from the scorable-pair counts
    assert common3.ledger_qualifier("3c", "inconclusive", {"3c": "not evaluable as specified: x"}) == (
        "not evaluable as specified: x")


def test_round2_text_carries_no_forbidden_vocabulary():
    words = common3.forbidden_words(CFG3)
    _, why = common3.outcome_3d(True, 10, False, {0.4: [0.84, 0.91]}, rule_version="9 pairs")
    assert not common3.find_forbidden(why, words)
    assert not common3.find_forbidden(assoc.RHO_SCALE_NOTE, words)
    assert not common3.find_forbidden(common3.NOT_INDEPENDENT_3D, words)
    for q in common3.LEDGER_QUALIFIERS.values():
        assert not common3.find_forbidden(q, words)
    assert not common3.find_forbidden(common3.ledger_qualifier("3a", "contradict"), words)
