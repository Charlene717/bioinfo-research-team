"""Unit tests for the four ordered precedence lists of plan §7.4.1-§7.4.4 and the §7.5 consistency labels.

Every row of every list is covered, plus the boundary cases the audits name:
  * (n_used = 10, p = 0.02, q = 0.08, interval (0.1, 1.3))      -> inconclusive (nominal only)  [§11 task 8]
  * 10 inclusion-passing pairs of which 2 are zero-in-both      -> inconclusive (underpowered by design)
  * a count-model or precision-weighted estimate of exactly 0   -> transform- / estimator-sensitive [C1]
  * an NA set gene, a C3 failure for SPP1+, R8 with < 7 pairs, the R11 gate, and the KUL3 n_used <= 4 rule.
A synthetic grid (plan §11 task 8) asserts that EXACTLY ONE verdict comes back for every outcome.
"""
import itertools
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from lib import verdicts as V  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
ST = CFG["stats"]
FDR = float(ST["fdr"])
MIE = float(ST["minimal_interesting_effect_logit"])
SCREEN = 0.05 / int(ST["families"]["m_fixed"])


def comp(**kw):
    """verdict_composition with the plan's defaults; only the varied fields need to be passed."""
    base = dict(label_present=True, c5_pass=True, n_used=10,
                usable_pairs_for_verdict=int(CFG["inclusion"]["usable_pairs_for_verdict_smc"]),
                p_min_attainable=2 / 2 ** 10, p_min_screen=SCREEN, c2_pass=True, c8_pass=True,
                predicted_sign=1, hl=0.9, ci_low=0.2, ci_high=1.6, q_bh=0.01, fdr=FDR,
                effect_weighted=0.8, effect_count_model=0.7, minimal_interesting_effect=MIE,
                below_mie_note=str(ST["reproduced_below_mie_note"]))
    base.update(kw)
    return V.verdict_composition(**base)


# ---------------------------------------------------------------- config / code agreement

def test_config_and_code_precedence_orders_agree():
    assert V.check_precedence_order(ST) == []


def test_zero_has_no_sign():
    assert V.sign_of(0.0) == 0 and not V.sign_agrees(1.0, 0.0) and not V.sign_agrees(0.0, 1.0)
    assert V.sign_agrees(1.0, 2.0) and not V.sign_agrees(1.0, -2.0)


# ---------------------------------------------------------------- §7.4.1 composition, row by row

def test_row1_not_testable_label_absent_or_c5():
    assert comp(label_present=False)[1] == "7.4.1-1"
    assert comp(c5_pass=False)[1] == "7.4.1-1"


def test_row2_underpowered_by_design_at_n_used_8():
    """10 inclusion-passing pairs of which 2 are zero-in-both -> n_used = 8 -> row 2, whatever the p."""
    v, rid, note = comp(n_used=8, p_min_attainable=2 / 2 ** 8, q_bh=0.001, ci_low=0.5, ci_high=2.0)
    assert v == "inconclusive (underpowered by design)" and rid == "7.4.1-2"
    assert "n_used = 8" in note


def test_row2_fires_on_the_attainability_screen_even_at_n_used_9():
    v, rid, _ = comp(n_used=9, p_min_attainable=0.0078)       # > 0.00625
    assert rid == "7.4.1-2" and v == "inconclusive (underpowered by design)"


def test_row3_control_failed():
    assert comp(c2_pass=False)[1] == "7.4.1-3"
    assert comp(c8_pass=False)[1] == "7.4.1-3"
    # row 2 precedes row 3
    assert comp(c2_pass=False, n_used=7, p_min_attainable=2 / 2 ** 7)[1] == "7.4.1-2"


def test_row4_reproduced_and_the_below_mie_note():
    v, rid, note = comp()
    assert v == "reproduced" and rid == "7.4.1-4" and note == ""
    v, rid, note = comp(hl=0.3, ci_low=0.1, ci_high=0.4, effect_weighted=0.25, effect_count_model=0.2)
    assert v == "reproduced" and rid == "7.4.1-4"
    assert note == str(ST["reproduced_below_mie_note"])


def test_row5_transform_sensitive_when_the_count_model_disagrees_or_is_zero():
    assert comp(effect_count_model=-0.2)[:2] == ("inconclusive (transform-sensitive)", "7.4.1-5a")
    assert comp(effect_count_model=0.0)[:2] == ("inconclusive (transform-sensitive)", "7.4.1-5a")
    v, rid, note = comp(effect_count_model=-0.2, effect_weighted=-0.3)
    assert rid == "7.4.1-5a" and "count and weighted both disagree" in note


def test_row5_estimator_sensitive_when_only_the_weighted_estimate_disagrees():
    assert comp(effect_weighted=-0.1)[:2] == ("inconclusive (estimator-sensitive)", "7.4.1-5b")
    assert comp(effect_weighted=0.0)[:2] == ("inconclusive (estimator-sensitive)", "7.4.1-5b")


def test_row5_also_covers_an_opposite_direction_interval_with_a_disagreeing_sign():
    v, rid, _ = comp(hl=-0.9, ci_low=-1.6, ci_high=-0.2, q_bh=0.3, effect_count_model=0.4,
                     effect_weighted=-0.8)
    assert rid == "7.4.1-5a"


def test_row6a_not_reproduced_when_the_interval_sits_inside_the_floor():
    v, rid, note = comp(hl=0.05, ci_low=-0.3, ci_high=0.4, q_bh=0.9)
    assert v == "not reproduced" and rid == "7.4.1-6a"
    assert "entirely inside" in note


def test_row6b_not_reproduced_in_the_opposite_direction():
    v, rid, _ = comp(hl=-1.0, ci_low=-1.8, ci_high=-0.3, q_bh=0.02, effect_weighted=-0.9,
                     effect_count_model=-0.8)
    assert v == "not reproduced" and rid == "7.4.1-6b"


def test_row7_nominal_only_is_the_audits_required_case():
    """(n_used = 10, p = 0.02, q = 0.08, interval (0.1, 1.3)) -> inconclusive (nominal only)."""
    v, rid, note = comp(hl=0.7, ci_low=0.1, ci_high=1.3, q_bh=0.08)
    assert v == "inconclusive (nominal only)" and rid == "7.4.1-7"
    assert "0.08" in note


def test_row6a_precedes_row7_for_a_sub_threshold_nominal_interval():
    v, rid, _ = comp(hl=0.3, ci_low=0.1, ci_high=0.4, q_bh=0.08)
    assert rid == "7.4.1-6a"


def test_row8_catch_all():
    v, rid, _ = comp(hl=0.4, ci_low=-0.3, ci_high=1.2, q_bh=0.4)
    assert v == "inconclusive (underpowered)" and rid == "7.4.1-8"
    v, rid, _ = comp(hl=0.0, ci_low=-0.8, ci_high=0.8, q_bh=0.9)
    assert rid == "7.4.1-8"


def test_composition_grid_returns_exactly_one_verdict_everywhere():
    """Plan §11 task 8: a synthetic grid over n_used, p/q, intervals and C/W values, including C = 0, W = 0."""
    labels = set(V.VERDICT_LABELS.values())
    seen = set()
    for n_used, q, (lo, hi), w, c, c2ok in itertools.product(
            [6, 7, 8, 9, 10], [0.001, 0.02, 0.08, 0.5],
            [(0.1, 1.3), (0.1, 0.4), (-0.3, 1.2), (-1.8, -0.3), (-0.3, 0.4), (0.6, 2.0)],
            [0.8, -0.8, 0.0], [0.7, -0.7, 0.0], [True, False]):
        hl = (lo + hi) / 2
        v, rid, _ = comp(n_used=n_used, p_min_attainable=2 / 2 ** n_used, q_bh=q, ci_low=lo, ci_high=hi,
                         hl=hl, effect_weighted=w, effect_count_model=c, c2_pass=c2ok)
        assert v in labels, (v, rid)
        assert rid.startswith("7.4.1-")
        seen.add(rid)
    # every row of the list is reachable from the grid except row 1 (covered above)
    assert {"7.4.1-2", "7.4.1-3", "7.4.1-4", "7.4.1-5a", "7.4.1-5b", "7.4.1-6a", "7.4.1-6b", "7.4.1-7",
            "7.4.1-8"} <= seen


# ---------------------------------------------------------------- §7.4.2 expression

def expr(**kw):
    base = dict(population_present=True, c5_pass=True, n_complete_pairs=9,
                min_complete_pairs=int(CFG["inclusion"]["usable_pairs_expression_smc"]), c2_pass=True,
                c8_pass=True, c3_pass=True, c3_applies=False, q_bh=0.01, fdr=FDR, set_rule_met=True,
                score_hl_sign_ok=True, stress_set_rule_met=True, half_set_down=False,
                all_intervals_inside_margin=False, margin=float(CFG["de"]["not_reproduced_log2fc_margin"]))
    base.update(kw)
    return V.verdict_expression(**base)


def test_expression_rows_one_by_one():
    assert expr(population_present=False)[1] == "7.4.2-1"
    assert expr(c5_pass=False)[1] == "7.4.2-1"
    assert expr(n_complete_pairs=6)[:2] == ("inconclusive (underpowered)", "7.4.2-2")
    assert expr(c2_pass=False)[1] == "7.4.2-3"
    assert expr(c8_pass=False)[1] == "7.4.2-3"
    assert expr(c3_applies=True, c3_pass=False)[1] == "7.4.2-3"
    assert expr(c3_applies=True, c3_pass=True)[1] == "7.4.2-4"
    assert expr()[:2] == ("reproduced", "7.4.2-4")
    assert expr(stress_set_rule_met=False)[:2] == ("inconclusive (stress-sensitive)", "7.4.2-5")
    assert expr(set_rule_met=False, half_set_down=True)[:2] == ("not reproduced", "7.4.2-6")
    assert expr(set_rule_met=False, all_intervals_inside_margin=True)[1] == "7.4.2-6"
    assert expr(set_rule_met=False)[:2] == ("inconclusive (underpowered)", "7.4.2-7")
    # the two rows sharing a label are distinguished by rule id (round-3 C14)
    assert expr(n_complete_pairs=6)[1] != expr(set_rule_met=False)[1]


def test_expression_score_sign_must_be_positive_for_row4():
    assert expr(score_hl_sign_ok=False)[1] in ("7.4.2-6", "7.4.2-7")


def test_expression_grid_returns_exactly_one_verdict():
    labels = set(V.VERDICT_LABELS.values())
    for n, q, rule, stress, down, inside in itertools.product(
            [6, 7, 10], [0.001, 0.08], [True, False], [True, False], [True, False], [True, False]):
        v, rid, _ = expr(n_complete_pairs=n, q_bh=q, set_rule_met=rule, stress_set_rule_met=stress,
                         half_set_down=down, all_intervals_inside_margin=inside)
        assert v in labels and rid.startswith("7.4.2-")


# ---------------------------------------------------------------- §7.4.3 correlation

def corr(**kw):
    base = dict(gate_applies=False, gate_passed=True, n_used=22,
                min_n_used=int(ST["spearman"]["min_n_used"]), c2_pass=True, rho=0.5, p_perm=0.001,
                q_bh=0.004, fdr=FDR)
    base.update(kw)
    return V.verdict_correlation(**base)


def test_correlation_rows_one_by_one():
    assert corr(gate_applies=True, gate_passed=False)[:2] == ("not testable as a test of qi2022fap", "7.4.3-1")
    assert corr(n_used=19)[:2] == ("inconclusive (underpowered by design)", "7.4.3-2")
    assert corr(c2_pass=False)[1] == "7.4.3-3"
    assert corr()[:2] == ("reproduced", "7.4.3-4")
    assert corr(rho=-0.6, p_perm=0.01, q_bh=0.04)[:2] == ("not reproduced", "7.4.3-5")
    assert corr(rho=0.2, q_bh=0.4)[:2] == ("inconclusive (underpowered)", "7.4.3-6")
    assert corr(rho=0.0, q_bh=0.4)[1] == "7.4.3-6"
    assert corr(rho=-0.2, p_perm=0.4, q_bh=0.4)[1] == "7.4.3-6"


# ---------------------------------------------------------------- §7.4.4 annotation sanity

def sane(**kw):
    base = dict(label_present=True, comparator_present=True, c5_pass=True,
                complete_pairs_rule_applies=False, n_complete_pairs=10, min_complete_pairs=7,
                c3_applies=False, c3_pass=True, set_rule_met=True, direction_against_label=False)
    base.update(kw)
    return V.verdict_annotation_sanity(**base)


def test_annotation_sanity_rows_one_by_one():
    assert sane(label_present=False)[1] == "7.4.4-1"
    assert sane(comparator_present=False)[1] == "7.4.4-1"
    assert sane(c5_pass=False)[1] == "7.4.4-1"
    assert sane(complete_pairs_rule_applies=True, n_complete_pairs=6)[:2] == ("not testable", "7.4.4-1")
    v, rid, note = sane(c3_applies=True, c3_pass=False)
    assert (v, rid) == ("not testable", "7.4.4-1") and "C3" in note      # round-3 C11e
    assert sane()[:2] == ("label-consistent", "7.4.4-2")
    assert sane(set_rule_met=True, direction_against_label=True)[1] == "7.4.4-2"   # precedence
    assert sane(set_rule_met=False, direction_against_label=True)[:2] == ("label-inconsistent", "7.4.4-3")
    assert sane(set_rule_met=False)[:2] == ("label-unclear", "7.4.4-4")


def test_annotation_sanity_never_says_reproduced():
    for kw in [{}, {"set_rule_met": False}, {"set_rule_met": False, "direction_against_label": True},
               {"label_present": False}]:
        assert "reproduc" not in sane(**kw)[0]


# ---------------------------------------------------------------- §7.5 consistency labels

def cons(**kw):
    base = dict(label_present=True, thresholds_met=True, n_used=5,
                min_n_used_for_interval=int(CFG["inclusion"]["min_n_used_for_interval"]),
                kul_effect=0.8, kul_ci_low=0.1, kul_ci_high=1.9, smc_effect=0.9, smc_ci_low=0.2,
                smc_ci_high=1.6)
    base.update(kw)
    return V.consistency_label(**base)


def test_consistency_labels():
    assert cons()[0] == "directionally consistent"
    assert cons(label_present=False)[0] == "not testable"
    assert cons(thresholds_met=False)[0] == "not testable"
    assert cons(n_used=4)[:2] == ("not testable", "7.5-not_testable")
    assert cons(kul_effect=-0.8, kul_ci_low=-2.0, kul_ci_high=-0.4, smc_ci_low=0.2,
                smc_ci_high=1.6)[0] == "not consistent"
    assert cons(kul_effect=0.0)[0] == "inconclusive"
    assert cons(smc_effect=0.0)[0] == "inconclusive"
    # same sign but non-overlapping intervals -> inconclusive
    assert cons(kul_ci_low=2.0, kul_ci_high=3.0)[0] == "inconclusive"
    # opposite sign with overlapping intervals -> inconclusive
    assert cons(kul_effect=-0.2, kul_ci_low=-1.0, kul_ci_high=0.6)[0] == "inconclusive"


def test_consistency_never_uses_the_word_replicated():
    for lab in V.CONSISTENCY_LABELS.values():
        assert "replicat" not in lab.lower()
