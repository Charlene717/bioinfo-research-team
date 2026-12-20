"""Unit tests for the estimators of analysis/lib/stats.py (synthetic data only).

Every number checked here is either derived by enumeration inside the test or pinned in
config/config.yaml, so a change to either the code or the frozen config shows up as a failure.
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import scipy.stats as sstats
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from lib import stats as S  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ transform and pairing

def test_logit_transform_matches_the_plans_formula():
    k, n = 3, 20
    p = (k + 0.5) / (n + 1)
    assert S.logit_fraction(k, n) == pytest.approx(math.log(p / (1 - p)))


def test_logit_se_matches_the_power_section_values():
    # plan §8: sampling SE of the empirical logit at a true fraction of 5 % is ~0.85 at N = 20, 0.26 at 300
    assert S.logit_se(1, 20) == pytest.approx(0.85, abs=0.05)
    assert S.logit_se(15, 300) == pytest.approx(0.26, abs=0.02)


def test_zero_in_both_pair_is_exactly_zero_with_unequal_denominators():
    """Plan §6: k = 0 in both members -> difference of exactly 0, whatever the two denominators are."""
    pd_obj = S.paired_logit_differences([
        {"patient": "P1", "k_t": 0, "n_t": 300, "k_n": 0, "n_n": 21},
        {"patient": "P2", "k_t": 5, "n_t": 100, "k_n": 1, "n_n": 50},
    ])
    assert pd_obj.diff[0] == 0.0
    assert pd_obj.n_pairs_zero_both == 1
    assert pd_obj.n_used == 1          # the zero pair is dropped by zero_method="wilcox"
    assert pd_obj.n_pairs_zero_one == 0


def test_n_used_counts_after_zero_dropping():
    pairs = [{"patient": f"P{i}", "k_t": 0, "n_t": 40, "k_n": 0, "n_n": 40} for i in range(2)]
    pairs += [{"patient": f"Q{i}", "k_t": 10 + i, "n_t": 100, "k_n": 2, "n_n": 60} for i in range(8)]
    pd_obj = S.paired_logit_differences(pairs)
    assert pd_obj.n_pairs_total == 10 and pd_obj.n_pairs_zero_both == 2 and pd_obj.n_used == 8
    assert S.p_min_attainable(pd_obj.n_used) == pytest.approx(0.0078125)


# ------------------------------------------------------------------ exact test, HL, Walsh interval

def test_wilcoxon_exact_agrees_with_scipy_when_untied():
    d = np.array([0.7, 1.1, -0.3, 2.0, 0.9, 1.4, 0.5, 1.8, 2.3, 0.2])
    got = S.wilcoxon_exact(d, seed=1234)
    ref = sstats.wilcoxon(d, method="exact", zero_method="wilcox")
    assert got["p"] == pytest.approx(float(ref.pvalue))
    assert got["test_used"] == "wilcoxon_exact" and got["n_used"] == 10


def test_ties_switch_to_the_sign_flip_permutation():
    d = np.array([0.5, 0.5, -0.3, 1.0, 2.0, 0.7, 0.9, 1.1, 1.3, 1.5])
    got = S.wilcoxon_exact(d, seed=1234)
    assert got["ties_in_abs_diff"] and got["test_used"] == "sign_flip_exact"
    assert 0 < got["p"] <= 1


def test_p_min_attainable_reference_values():
    # plan §7.3 item 4
    for n, p in [(10, 0.00195), (9, 0.0039), (8, 0.0078), (7, 0.0156), (6, 0.03125), (5, 0.0625)]:
        assert S.p_min_attainable(n) == pytest.approx(p, rel=1e-2)


def test_hodges_lehmann_is_the_median_of_walsh_averages():
    d = np.array([1.0, 2.0, 4.0])
    w = [1.0, 1.5, 2.5, 2.0, 3.0, 4.0]
    assert S.hodges_lehmann(d) == pytest.approx(float(np.median(sorted(w))))


def test_attained_interval_levels_match_the_frozen_config():
    """config: stats.attained_ci_level (plan §3 / round-2 Minor 1), re-derived by enumeration."""
    want = {int(k[1:]): float(v) for k, v in CFG["stats"]["attained_ci_level"].items()}
    got = S.attainable_ci_levels(10)
    for n, level in want.items():
        assert got[n] == pytest.approx(level, abs=5e-5), f"n = {n}"


def test_walsh_interval_brackets_the_estimate_and_is_distribution_free():
    rng = np.random.default_rng(1234)
    d = rng.normal(1.0, 1.0, 10)
    ci = S.walsh_interval(d)
    hl = S.hodges_lehmann(d)
    assert ci["ci_low"] <= hl <= ci["ci_high"]
    assert ci["ci_level_exact"] == pytest.approx(0.9512, abs=5e-5)


def test_interval_and_test_agree_at_n_10(monkeypatch=None):
    """For untied data, p < 0.05 iff the exact interval excludes 0 (audit round 3 'Verified OK')."""
    rng = np.random.default_rng(7)
    for _ in range(25):
        d = rng.normal(0.6, 1.0, 10)
        p = S.wilcoxon_exact(d, seed=1234)["p"]
        ci = S.walsh_interval(d)
        excludes = (ci["ci_low"] > 0) or (ci["ci_high"] < 0)
        assert (p < 0.05) == excludes


def test_leave_one_out_range():
    d = np.array([1.0, 1.0, 1.0, 5.0])
    lo, hi = S.leave_one_out_range(d)
    assert lo < hi and lo >= 1.0


# ------------------------------------------------------------------ weighted estimate and count model

def test_precision_weighted_uses_per_member_variances():
    pd_obj = S.paired_logit_differences([
        {"patient": "P1", "k_t": 30, "n_t": 300, "k_n": 1, "n_n": 20},
        {"patient": "P2", "k_t": 20, "n_t": 200, "k_n": 2, "n_n": 40},
    ])
    out = S.precision_weighted_estimate(pd_obj)
    v = [S.member_variance(30, 300) + S.member_variance(1, 20),
         S.member_variance(20, 200) + S.member_variance(2, 40)]
    w = 1 / np.array(v)
    assert out["effect_weighted"] == pytest.approx(float(np.sum(w * pd_obj.diff) / np.sum(w)))
    assert out["n_used_weighted"] == 2


def test_count_model_glm_is_usable_and_positive_on_a_clear_effect():
    pairs = [{"patient": f"P{i}", "k_t": 30 + i, "n_t": 300, "k_n": 2, "n_n": 60} for i in range(10)]
    out = S.count_model(S.paired_logit_differences(pairs), usable_if=CFG["stats"]["count_model"]["usable_if"])
    assert out["count_model_used"] == "glm_fixed"
    assert out["effect_count_model"] > 0
    assert out["ci_low_count"] < out["effect_count_model"] < out["ci_high_count"]


def test_count_model_falls_back_to_mantel_haenszel_when_all_normals_are_zero():
    """Plan §11 task 10 trap case: k_normal = 0 in every pair -> MH fallback, positive sign, no crash."""
    pairs = [{"patient": f"P{i}", "k_t": 5 + i, "n_t": 200, "k_n": 0, "n_n": 40} for i in range(10)]
    out = S.count_model(S.paired_logit_differences(pairs), usable_if=CFG["stats"]["count_model"]["usable_if"])
    assert out["count_model_used"] == "mh_fallback"
    assert out["effect_count_model"] > 0           # +inf is allowed: only the sign is used
    assert not np.isfinite(out["ci_low_count"]) or out["ci_low_count"] < out["ci_high_count"]
    assert "Mantel-Haenszel" in out["count_model_note"]


def test_count_model_drops_zero_in_both_pairs():
    pairs = [{"patient": "Z1", "k_t": 0, "n_t": 50, "k_n": 0, "n_n": 50}]
    pairs += [{"patient": f"P{i}", "k_t": 10, "n_t": 100, "k_n": 3, "n_n": 100} for i in range(5)]
    out = S.count_model(S.paired_logit_differences(pairs), usable_if=CFG["stats"]["count_model"]["usable_if"])
    assert out["n_pairs_count_model"] == 5


# ------------------------------------------------------------------ multiplicity

def test_bh_with_fixed_m_does_not_shrink_with_fewer_tests():
    p = [0.001, 0.02, 0.2]
    q8 = S.bh_fdr(p, m_fixed=8)
    q3 = S.bh_fdr(p, m_fixed=3)
    assert np.all(q8 >= q3 - 1e-12)
    assert q8[0] == pytest.approx(min(1.0, 0.001 * 8 / 1))


def test_bh_is_monotone_and_capped_at_one():
    p = [0.5, 0.6, 0.9, 0.95]
    q = S.bh_fdr(p, m_fixed=8)
    assert np.all(q <= 1.0)
    order = np.argsort(p)
    assert np.all(np.diff(q[order]) >= -1e-12)


def test_simes_equals_the_minimum_within_set_bh_q():
    """Audit answer (b): Simes p == min_i k*p_(i)/i == the smallest BH-adjusted q."""
    rng = np.random.default_rng(1234)
    for k in (3, 5):
        for _ in range(200):
            p = rng.random(k)
            assert S.simes_p(p, k=k) == pytest.approx(float(np.min(S.bh_fdr(p, m_fixed=k))))


def test_bh_threshold_rank1():
    assert S.bh_threshold_rank1(0.05, 8) == pytest.approx(0.00625)


# ------------------------------------------------------------------ correlation, bootstrap, CLR

def test_permutation_spearman_is_deterministic_and_two_sided():
    x = np.arange(20, dtype=float)
    y = x + np.sin(x)
    a = S.permutation_spearman(x, y, n_permutations=2000, seed=20240101)
    b = S.permutation_spearman(x, y, n_permutations=2000, seed=20240101)
    assert a["p_perm"] == b["p_perm"] and a["rho"] == pytest.approx(b["rho"])
    assert a["p_perm"] == pytest.approx(1 / 2001, abs=1e-9)
    assert 0.0 <= a["mc_ci_low"] <= a["mc_ci_high"] <= 1.0


def test_permutation_p_floor_is_below_the_rank1_threshold():
    # audit answer (c): 1/(B+1) = 9.999e-5 is 62.5x below 0.05/8
    assert 1 / (int(CFG["stats"]["spearman"]["n_permutations"]) + 1) < S.bh_threshold_rank1(0.05, 8)


def test_clopper_pearson_edges():
    lo, hi = S.clopper_pearson(0, 100)
    assert lo == 0.0 and hi > 0
    lo, hi = S.clopper_pearson(100, 100)
    assert hi == 1.0 and lo < 1.0


def test_bca_bootstrap_is_seeded_and_brackets_the_median():
    d = np.array([0.2, 0.9, 1.1, 1.4, 0.4, 1.9, 0.7, 1.2, 0.1, 1.6])
    a = S.bca_bootstrap_median(d, n_resamples=2000, seed=20240101)
    b = S.bca_bootstrap_median(d, n_resamples=2000, seed=20240101)
    assert a == b
    assert a["ci_low_bca"] <= a["effect_bca_median"] <= a["ci_high_bca"]


def test_clr_component_uses_all_subtypes_of_the_compartment():
    counts = {"A": 10, "B": 20, "C": 70}
    got = S.clr_component(counts, ["A"])
    vals = np.log(np.array([10.5, 20.5, 70.5]))
    assert got == pytest.approx(float(np.log(10.5) - vals.mean()))


def test_unpaired_shift_exact_interval_and_p():
    x = np.array([2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0])
    y = np.array([0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8])
    out = S.unpaired_shift(x, y)
    assert out["n_x"] == 13 and out["n_y"] == 10
    assert out["effect"] > 0 and out["ci_low"] > 0
    assert out["ci_level_exact"] >= 0.95
    assert out["p"] < 0.05


# ------------------------------------------------------------------ gene-set score and decomposition

def test_gene_set_score_is_the_mean_of_per_gene_z_scores():
    expr = np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]])      # samples x genes
    got = S.gene_set_score(expr)
    z = (expr - expr.mean(axis=0)) / expr.std(axis=0, ddof=1)
    assert np.allclose(got, z.mean(axis=1))


def test_decomposition_is_exact_and_splits_the_two_sources():
    p_t = np.array([0.5, 0.5])
    p_n = np.array([0.2, 0.8])
    e_t = np.array([10.0, 1.0])
    e_n = np.array([10.0, 1.0])
    out = S.decompose_aggregate_change(p_t, e_t, p_n, e_n)
    total = float(np.sum(p_t * e_t) - np.sum(p_n * e_n))
    assert out["delta_total"] == pytest.approx(total)
    assert out["delta_within"] == pytest.approx(0.0)           # expression unchanged: pure composition shift
    assert out["share_composition"] == pytest.approx(1.0)
