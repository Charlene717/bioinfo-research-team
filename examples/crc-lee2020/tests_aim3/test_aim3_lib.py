"""Unit tests for the Aim-3 helpers (synthetic data only).

Aim 3 is exploratory: these tests pin the estimators, the plan's support criteria, the "no verdict
vocabulary" guard and the labelling of every output table.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from lib_aim3 import assoc, lr, trend  # noqa: E402
from lib_aim3 import common3  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
AIM3 = yaml.safe_load((ROOT / "config" / "aim-3.yaml").read_text(encoding="utf-8"))
CFG3 = {**CFG, "aim": AIM3}


# ================================================================ config contract

def test_aim3_config_adds_no_rule_keys():
    """config/aim-3.yaml holds switches and paths only: every Aim-3 RULE lives in the frozen config."""
    flat = yaml.safe_dump(AIM3)
    for forbidden in ("aim3a_covariates", "support_min_monotone", "smc_min_pairs_up", "n_permutations",
                      "LR_FROZEN", "pairs:", "page_L", "min_parent_cells", "fdr"):
        assert forbidden not in flat, f"aim-3.yaml must not define {forbidden}"
    # the rules it relies on are all present in the frozen config
    assert CFG["aim3"]["trend_test"]["method"] == "page_L"
    assert len(CFG["ligand_receptor"]["pairs"]) == 8
    assert CFG["aim3"]["aim3c_support_rule"] == {"smc_min_pairs_up": 8, "kul3_core_min_pairs_up": 4}
    assert CFG["aim3"]["reclustering"]["resolutions"] == [0.4, 0.8]


def test_eight_frozen_lr_pairs_and_the_removed_dc_route():
    pairs = {(p["ligand"], "+".join(p["receptor"])) for p in CFG["ligand_receptor"]["pairs"]}
    assert ("SPP1", "CD44") in pairs and ("TGFB1", "TGFBR1+TGFBR2") in pairs
    assert ("IL1B", "IL1R1") in pairs and ("RARRES2", "CMKLR1") in pairs
    removed = {r["pair"] for r in CFG["ligand_receptor"]["removed"]}
    assert removed == {"CCL17-CCR4", "CCL22-CCR4"}


# ================================================================ vocabulary guard

def test_forbidden_vocabulary_is_detected_with_word_boundaries():
    words = common3.forbidden_words(CFG3)
    assert common3.find_forbidden("the score is up in 8 of 10 pairs", words) == []
    assert common3.find_forbidden("this is a reproduced result", words) == ["reproduced"]
    assert common3.find_forbidden("nominally SIGNIFICANT", words) == ["significant"]
    assert common3.find_forbidden("insignificant wording", words) == []      # substring must not match


def test_check_vocabulary_rejects_a_table_and_a_column_name():
    with pytest.raises(SystemExit):
        common3.check_vocabulary(pd.DataFrame({"x": ["reproduced"]}), CFG3, "t")
    with pytest.raises(SystemExit):
        common3.check_vocabulary(pd.DataFrame({"significant": [1]}), CFG3, "t")
    common3.check_vocabulary(pd.DataFrame({"verdict_free": ["support", "inconclusive"]}), CFG3, "t")


def test_ledger_row_requires_an_exploratory_outcome():
    row = common3.ledger_row(analysis="3a", hypothesis="h", verdict="inconclusive")
    assert row["mechanism_established"] == "NO"
    assert set(common3.LEDGER_COLUMNS) <= set(row)
    with pytest.raises(SystemExit):
        common3.ledger_row(analysis="3a", verdict="reproduced")


# ================================================================ 3a

def test_partial_spearman_removes_a_shared_driver():
    rng = np.random.default_rng(1234)
    z = rng.normal(size=40)
    x = z + 0.2 * rng.normal(size=40)
    y = z + 0.2 * rng.normal(size=40)
    assert assoc.partial_spearman(x, y, []) > 0.8                  # strongly correlated through z
    assert abs(assoc.partial_spearman(x, y, [z])) < 0.4            # association largely vanishes


def test_partial_spearman_is_nan_when_the_adjustment_is_too_large():
    x = np.arange(6.0)
    covs = [np.arange(6.0) + i for i in range(5)]
    assert np.isnan(assoc.partial_spearman(x, x[::-1], covs))


def test_bootstrap_ci_and_leave_one_out_are_seeded_and_bracket_the_statistic():
    rng = np.random.default_rng(7)
    x = rng.normal(size=23)
    y = x + rng.normal(size=23) * 0.5

    def stat(idx):
        return assoc.partial_spearman(x[idx], y[idx], [])

    a = assoc.bootstrap_ci(stat, 23, 500, seed=20240101)
    b = assoc.bootstrap_ci(stat, 23, 500, seed=20240101)
    assert a == b and a["ci_low"] < a["ci_high"]
    loo = assoc.leave_one_out_range(stat, 23)
    assert loo["n_refits"] == 23 and loo["loo_min"] <= loo["loo_max"] and loo["loo_sign_stable"]


def test_support_3a_needs_all_three_pairs_ci_loo_and_kul3_sign():
    good = [{"pair": f"p{i}", "partial_rho_adjusted": 0.6, "partial_ci_low": 0.2, "partial_ci_high": 0.8,
             "partial_loo_sign_stable": True, "rho_unadjusted": 0.6, "rho_ci_low": 0.2} for i in range(3)]
    signs = {f"p{i}": 1 for i in range(3)}
    assert assoc.support_3a(good, signs)[0] == "support"
    assert assoc.support_3a(good, {**signs, "p1": -1})[0] == "inconclusive"      # KUL3 sign differs
    ci0 = [dict(r) for r in good]
    ci0[0].update(partial_ci_low=-0.1)
    assert assoc.support_3a(ci0, signs)[0] in ("inconclusive", "contradict")
    vanish = [dict(r) for r in good]
    vanish[0].update(partial_rho_adjusted=0.02, partial_ci_low=-0.3, partial_ci_high=0.4)
    assert assoc.support_3a(vanish, signs)[0] == "contradict"
    flip = [dict(r) for r in good]
    flip[0].update(partial_loo_sign_stable=False)
    assert assoc.support_3a(flip, signs)[0] == "contradict"
    assert assoc.support_3a([], signs)[0] == "inconclusive"


# ================================================================ 3b

def test_page_l_exact_on_a_perfectly_ordered_set():
    values = np.tile(np.array([1.0, 2.0, 3.0]), (5, 1))
    res = trend.page_l_exact(values)
    assert res["n_triples"] == 5 and res["n_orders"] == 6 ** 5
    assert res["page_L"] == pytest.approx(5 * (1 * 1 + 2 * 2 + 3 * 3))
    assert res["p_one_sided_exact"] == pytest.approx((1 / 6) ** 5, rel=1e-6)
    assert res["p_min_attainable"] == pytest.approx((1 / 6) ** 5, rel=1e-6)


def test_page_l_minimum_attainable_p_is_the_floor():
    rng = np.random.default_rng(3)
    values = rng.normal(size=(5, 3))
    res = trend.page_l_exact(values)
    assert res["p_one_sided_exact"] >= res["p_min_attainable"] - 1e-12
    assert "minimum attainable" in trend.min_attainable_note(res)


def test_monotone_counts_and_support_3b():
    inc = np.array([[1.0, 2, 3], [1, 2, 3], [1, 2, 3], [1, 2, 3], [3, 2, 1]])
    c = trend.monotone_counts(inc)
    assert c == {"n_patients": 5, "n_monotone_increasing": 4, "n_monotone_decreasing": 1, "n_other": 0}
    assert trend.support_3b(c, 4, 0)[0] == "support"
    assert trend.support_3b(c, 5, 0)[0] == "inconclusive"
    flat = {"n_patients": 5, "n_monotone_increasing": 0, "n_monotone_decreasing": 0, "n_other": 5}
    assert trend.support_3b(flat, 4, 0)[0] == "contradict"
    assert trend.support_3b(flat, 4, 4)[0] == "contradict"          # border above core in most patients
    assert trend.support_3b({"n_patients": 0}, 4, 0)[0] == "not run"


# ================================================================ 3c

def test_zscore_rows_and_min_of_chains():
    expr = pd.DataFrame({"s1": [1.0, 5.0], "s2": [3.0, 5.0], "s3": [5.0, 5.0]}, index=["A", "B"])
    z = lr.zscore_rows(expr)
    assert z.loc["A", "s2"] == pytest.approx(0.0) and z.loc["B"].abs().sum() == 0.0   # no variance -> 0
    detected = {("A", "s1"): True, ("B", "s1"): True}
    assert lr.chain_score(z, "s1", ["A", "B"], detected) == pytest.approx(min(z.loc["A", "s1"], 0.0))
    assert np.isnan(lr.chain_score(z, "s1", ["A", "C"], detected))                     # chain absent
    assert np.isnan(lr.chain_score(z, "s1", ["A"], {("A", "s1"): False}))              # not detected


def test_pair_score_is_the_minimum_and_propagates_missing():
    assert lr.pair_score(1.5, -0.2) == pytest.approx(-0.2)
    assert np.isnan(lr.pair_score(np.nan, 1.0))


def test_regress_out_depth_removes_a_depth_driven_score():
    rng = np.random.default_rng(11)
    a = rng.normal(size=12)
    b = rng.normal(size=12)
    y = 2 * a + 3 * b
    resid = lr.regress_out_depth(y, a, b)
    assert np.nanmax(np.abs(resid)) < 1e-8
    assert np.isnan(lr.regress_out_depth(y[:3], a[:3], b[:3])).all()


def test_permutation_null_is_seeded_and_bounded():
    per_sample = {f"s{i}": [0.1, 0.2, 0.9] for i in range(6)}
    a = lr.permutation_null_within_sample(0.9, per_sample, 500, 20240101)
    b = lr.permutation_null_within_sample(0.9, per_sample, 500, 20240101)
    assert a == b and 0 < a["p_permutation"] <= 1 and a["B"] == 500
    assert np.isnan(lr.permutation_null_within_sample(np.nan, per_sample, 100, 1)["p_permutation"])


def test_support_3c_follows_the_frozen_rule():
    rule = CFG["aim3"]["aim3c_support_rule"]
    v, _ = lr.support_3c(8, 10, 4, 5, True, 0.001, rule)
    assert v == "support"
    assert lr.support_3c(7, 10, 4, 5, True, 0.001, rule)[0] == "inconclusive"      # SMC bar not met
    assert lr.support_3c(8, 10, 3, 5, True, 0.001, rule)[0] == "inconclusive"      # KUL3 bar not met
    assert lr.support_3c(8, 10, 4, 5, True, 0.4, rule)[0] == "inconclusive"        # permutation null
    assert lr.support_3c(8, 10, 4, 5, False, 0.001, rule)[0] == "contradict"       # depth adjustment


# ================================================================ output stamping

def test_write_aim3_table_stamps_the_evidence_level(tmp_path, monkeypatch):
    monkeypatch.setattr(common3, "TABLES", tmp_path)
    path = common3.write_aim3_table(pd.DataFrame({"x": [1, 2]}), "unit_test", CFG3)
    assert path.name == f"{AIM3['reporting']['table_prefix']}unit_test.tsv"
    from lib.tableio import read_table

    got = read_table(path, dtype=str)
    assert set(got["evidence_level"]) == {"exploratory (hypothesis only)"}


def test_append_ledger_replaces_only_its_own_analysis(tmp_path, monkeypatch):
    monkeypatch.setattr(common3, "TABLES", tmp_path)
    base = dict(hypothesis="h", prior_art_bib_key="k", effect_with_interval="e", n_patients="5",
                consistency_in_kul3="c", what_would_falsify_it="f", main_alternative_explanations="a",
                required_validation_experiment="x", control_caveats="cc", source_tables="t")
    common3.append_ledger([{**base, "analysis": "3a", "verdict": "inconclusive"}], CFG3)
    common3.append_ledger([{**base, "analysis": "3b", "verdict": "support"}], CFG3)
    common3.append_ledger([{**base, "analysis": "3a", "verdict": "contradict"}], CFG3)
    from lib.tableio import read_table

    df = read_table(tmp_path / f"{AIM3['reporting']['table_prefix']}hypothesis_ledger.tsv", dtype=str)
    assert len(df) == 2
    assert dict(zip(df.analysis, df.verdict)) == {"3a": "contradict", "3b": "support"}
    assert set(df.mechanism_established) == {"NO"}


def test_boxed_statement_mentions_the_exploratory_status_in_both_modes():
    pre = common3.boxed_statement(CFG3, {"deviation": False})
    dev = common3.boxed_statement(CFG3, {"deviation": True, "verdict_preregistered": "not issued (C6 STOP)",
                                         "deviation_label": "label", "suffix": "-A3"})
    assert any("EXPLORATORY" in x for x in pre)
    assert any("PRE-REGISTERED RESULT" in x for x in dev)
    assert any("mechanism established: NO" in x for x in dev)
    assert common3.find_forbidden("\n".join(dev), common3.forbidden_words(CFG3)) == []
