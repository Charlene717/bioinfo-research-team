"""Regression test for the quasi-binomial scale of the co-primary count model (audit round 1, Major 2).

The first version fitted `sm.GLM(y2col, X, family=Binomial()).fit(scale="X2")` with a 2-column
(successes, failures) endog. statsmodels then returns a `scale` that is NOT Pearson X2 / df_resid: it is
smaller by a factor of about the mean binomial N (37-770 across the real composition rows), so every
`ci_low_count` / `ci_high_count` was 5-30 times too narrow and the SMC R4 interval wrongly excluded 0.

The fixtures are the real (k, N) vectors of the SMC R1, R4 and R7 primary composition rows
(`results/tables/aim1_composition_per_patient.tsv`, included primary pairs), i.e. exactly the rows the
auditor recomputed in `qc/stats-audit/results_r1_countmodel.py`. The expected numbers are not hard-coded:
the test recomputes them here from the auditor's parametrisation, independently of `lib.stats`.
"""
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from lib import stats as S  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
USABLE_IF = CFG["stats"]["count_model"]["usable_if"]

# (k_tumour, N_tumour, k_normal, N_normal) per patient
R1 = [(69, 154, 1, 440), (42, 105, 1, 265), (78, 218, 0, 25), (32, 149, 0, 439), (65, 83, 0, 87),
      (26, 209, 1, 578), (120, 158, 4, 233), (12, 45, 1, 136), (64, 158, 0, 730)]
R4 = [(64, 138, 35, 67), (293, 579, 10, 21), (345, 788, 28, 65), (122, 209, 2, 26), (140, 276, 17, 28),
      (150, 289, 8, 34), (204, 368, 19, 33), (398, 587, 30, 67)]
R7 = [(239, 1079, 20, 866), (140, 464, 13, 399), (70, 383, 6, 451), (131, 452, 6, 529), (54, 505, 9, 483),
      (439, 541, 30, 892), (264, 2159, 22, 957), (84, 803, 18, 697), (218, 1433, 16, 396), (260, 744, 14, 595)]


def _pairs(rows):
    return [{"patient": f"P{i}", "k_t": kt, "n_t": nt, "k_n": kn, "n_n": nn}
            for i, (kt, nt, kn, nn) in enumerate(rows)]


def _reference_fit(rows):
    """The auditor's recomputation: proportion endog + var_weights = N, scale = Pearson X2 / df_resid."""
    import statsmodels.api as sm
    from scipy import stats as ss

    k = np.array([r[0] for r in rows] + [r[2] for r in rows], float)
    n = np.array([r[1] for r in rows] + [r[3] for r in rows], float)
    npair = len(rows)
    pat = np.concatenate([np.arange(npair), np.arange(npair)])
    is_t = np.concatenate([np.ones(npair), np.zeros(npair)])
    dummies = np.column_stack([(pat == j).astype(float) for j in range(1, npair)])
    X = np.column_stack([np.ones(2 * npair), dummies, is_t])
    fit = sm.GLM(k / n, X, family=sm.families.Binomial(), var_weights=n).fit(scale="X2", use_t=True)
    beta = float(np.asarray(fit.params)[-1])
    se = float(np.asarray(fit.bse)[-1])
    t = float(ss.t.ppf(0.975, fit.df_resid))
    return {"scale": float(fit.scale), "x2_over_df": float(fit.pearson_chi2 / fit.df_resid),
            "beta": beta, "se": se, "lo": beta - t * se, "hi": beta + t * se}


@pytest.mark.parametrize("name,rows", [("R1", R1), ("R4", R4), ("R7", R7)])
def test_count_model_uses_the_pearson_x2_over_df_scale(name, rows):
    ref = _reference_fit(rows)
    # the parametrisation the fix uses really is quasi-binomial
    assert ref["scale"] == pytest.approx(ref["x2_over_df"], rel=1e-8)
    out = S.count_model(S.paired_logit_differences(_pairs(rows)), usable_if=USABLE_IF)
    assert out["count_model_used"] == "glm_fixed"
    assert out["effect_count_model"] == pytest.approx(ref["beta"], rel=1e-8)
    assert out["se_count_model"] == pytest.approx(ref["se"], rel=1e-8)
    assert out["ci_low_count"] == pytest.approx(ref["lo"], rel=1e-6)
    assert out["ci_high_count"] == pytest.approx(ref["hi"], rel=1e-6)


def test_the_old_two_column_endog_scale_is_the_defect_this_pins():
    """The buggy parametrisation must stay detectably different (else the test proves nothing)."""
    import statsmodels.api as sm

    npair = len(R7)
    k = np.array([r[0] for r in R7] + [r[2] for r in R7], float)
    n = np.array([r[1] for r in R7] + [r[3] for r in R7], float)
    pat = np.concatenate([np.arange(npair), np.arange(npair)])
    is_t = np.concatenate([np.ones(npair), np.zeros(npair)])
    dummies = np.column_stack([(pat == j).astype(float) for j in range(1, npair)])
    X = np.column_stack([np.ones(2 * npair), dummies, is_t])
    bad = sm.GLM(np.column_stack([k, n - k]), X, family=sm.families.Binomial()).fit(scale="X2", use_t=True)
    assert bad.scale < 0.1 * (bad.pearson_chi2 / bad.df_resid)     # the defect
    ref = _reference_fit(R7)
    assert float(np.asarray(bad.params)[-1]) == pytest.approx(ref["beta"], rel=1e-8)   # beta unaffected
    assert float(np.asarray(bad.bse)[-1]) < 0.5 * ref["se"]                            # interval too narrow


def test_the_corrected_r4_interval_includes_zero():
    """The reported consequence: SMC R4's count-model interval no longer excludes 0 (round 1, Major 2)."""
    out = S.count_model(S.paired_logit_differences(_pairs(R4)), usable_if=USABLE_IF)
    assert out["ci_low_count"] < 0.0 < out["ci_high_count"]


def test_the_usability_rule_still_holds_under_the_corrected_se():
    for rows in (R1, R4, R7):
        out = S.count_model(S.paired_logit_differences(_pairs(rows)), usable_if=USABLE_IF)
        assert abs(out["effect_count_model"]) < float(USABLE_IF["max_abs_beta"])
        assert out["se_count_model"] < float(USABLE_IF["max_se"])
        assert out["count_model_used"] == "glm_fixed"
