"""Estimators and tests for Aims 1-2, as pure functions (no I/O, no config reading).

Every function implements one named element of `docs/study-plan.md` §3, §7.2, §7.3 and is unit-tested
in `tests/test_stats.py`. Thresholds are NEVER defaulted here: the caller passes the numbers it read
from `config/config.yaml` (or `config/aim-<k>.yaml`). The only constants below are mathematical
(e.g. the 0.5 continuity correction, which is part of the plan's transform formula string).

Plan references are given per function. Patient is the unit of inference everywhere: every function
takes one value per patient (per class), never per cell.
"""
from __future__ import annotations

import math
import warnings
from dataclasses import dataclass, field
from typing import Iterable, Sequence

import numpy as np
import scipy.stats as sstats

# --------------------------------------------------------------------------------------
# 1. Within-compartment fractions and the logit transform (plan §6 "Numerator / denominator", §7.2)
# --------------------------------------------------------------------------------------

CONTINUITY = 0.5  # plan §7.2 transform: logit((k + 0.5) / (N + 1))


def logit_fraction(k, n, continuity: float = CONTINUITY) -> float:
    """logit((k + c) / (N + 1)) with c = 0.5 (plan §7.2). NaN if N is missing or negative."""
    k = float(k)
    n = float(n)
    if not np.isfinite(k) or not np.isfinite(n) or n < 0 or k < 0 or k > n:
        return float("nan")
    p = (k + continuity) / (n + 2.0 * continuity)
    return float(np.log(p / (1.0 - p)))


def logit_se(k, n, continuity: float = CONTINUITY) -> float:
    """Sampling SE of the empirical logit, 1/(k+c) + 1/(N-k+c) under the root (plan §6, §8)."""
    k = float(k)
    n = float(n)
    if not np.isfinite(k) or not np.isfinite(n) or n < 0:
        return float("nan")
    return float(math.sqrt(1.0 / (k + continuity) + 1.0 / (n - k + continuity)))


def member_variance(k, n, continuity: float = CONTINUITY) -> float:
    """v = 1/(k+0.5) + 1/(N-k+0.5), computed PER MEMBER (plan §7.2 precision weights, round-2 Minor 2)."""
    return float(logit_se(k, n, continuity) ** 2)


@dataclass
class PairedDifferences:
    """Paired within-patient logit differences, tumour minus matched normal (plan §6, §7.2)."""

    patients: list = field(default_factory=list)      # patient ids, inclusion-passing pairs only
    diff: np.ndarray = field(default_factory=lambda: np.zeros(0))   # one per patient (zeros kept)
    zero_both: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=bool))
    zero_one: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=bool))
    k_t: np.ndarray = field(default_factory=lambda: np.zeros(0))
    n_t: np.ndarray = field(default_factory=lambda: np.zeros(0))
    k_n: np.ndarray = field(default_factory=lambda: np.zeros(0))
    n_n: np.ndarray = field(default_factory=lambda: np.zeros(0))

    @property
    def n_pairs_total(self) -> int:
        return len(self.diff)

    @property
    def n_pairs_zero_both(self) -> int:
        return int(self.zero_both.sum())

    @property
    def n_pairs_zero_one(self) -> int:
        return int(self.zero_one.sum())

    @property
    def kept(self) -> np.ndarray:
        """Boolean mask of pairs entering the rank test: exact zeros dropped (`zero_method='wilcox'`)."""
        return self.diff != 0.0

    @property
    def informative(self) -> np.ndarray:
        """Pairs entering the count model and the precision-weighted estimate: every pair EXCEPT the
        zero-in-both ones (amendment 2, D17 / m-6). A pair with non-zero counts and an exactly zero
        difference is dropped by the rank test but carries information for the count model."""
        return ~self.zero_both

    @property
    def n_pairs_zero_diff_nonzero_counts(self) -> int:
        return int(np.sum((self.diff == 0.0) & ~self.zero_both))

    @property
    def d_used(self) -> np.ndarray:
        return self.diff[self.kept]

    @property
    def n_used(self) -> int:
        """Plan §6: pairs passing inclusion MINUS zero-in-both pairs (realised n of the signed-rank test)."""
        return int(self.kept.sum())


def paired_logit_differences(pairs: Iterable[dict], continuity: float = CONTINUITY) -> PairedDifferences:
    """Build the paired differences from per-patient (k, N) counts.

    `pairs` items: {"patient", "k_t", "n_t", "k_n", "n_n"} — already filtered to inclusion-passing pairs.
    A pair with k = 0 in BOTH members contributes a difference of exactly 0 (plan §6 "Zero-count pairs"),
    whatever the two denominators are; this is what the `proportions` trap checks.
    """
    pid, d, zb, zo, kt, nt, kn, nn = [], [], [], [], [], [], [], []
    for p in pairs:
        a, b = float(p["k_t"]), float(p["k_n"])
        na, nb = float(p["n_t"]), float(p["n_n"])
        if a == 0 and b == 0:
            diff = 0.0
            zb.append(True)
            zo.append(False)
        else:
            diff = logit_fraction(a, na, continuity) - logit_fraction(b, nb, continuity)
            zb.append(False)
            zo.append(bool((a == 0) != (b == 0)))
        pid.append(p["patient"])
        d.append(diff)
        kt.append(a)
        nt.append(na)
        kn.append(b)
        nn.append(nb)
    return PairedDifferences(patients=pid, diff=np.asarray(d, float), zero_both=np.asarray(zb, bool),
                             zero_one=np.asarray(zo, bool), k_t=np.asarray(kt, float), n_t=np.asarray(nt, float),
                             k_n=np.asarray(kn, float), n_n=np.asarray(nn, float))


# --------------------------------------------------------------------------------------
# 2. Exact signed-rank test and Hodges-Lehmann / Walsh interval (plan §3, §7.2)
# --------------------------------------------------------------------------------------

def _signed_rank_pmf(n: int) -> np.ndarray:
    """Exact null pmf of W+ (sum of ranks of positive differences) for n untied pairs."""
    pmf = np.zeros(1)
    pmf[0] = 1.0
    for r in range(1, n + 1):
        new = np.zeros(len(pmf) + r)
        new[: len(pmf)] += pmf
        new[r:] += pmf
        pmf = new
    return pmf / pmf.sum()


def has_abs_ties(d: Sequence[float]) -> bool:
    """True if two retained |differences| are exactly equal (plan §7.2 tie fallback)."""
    a = np.abs(np.asarray(d, float))
    a = a[a != 0]
    return bool(len(a) != len(np.unique(a)))


def sign_flip_permutation_p(d: Sequence[float], seed: int, max_exact_n: int = 22) -> tuple[float, str]:
    """Exact two-sided sign-flip permutation p on the observed (average) ranks of |d|.

    Plan §7.2: "Ties in |Δ| (possible from discrete counts) switch the test to the exact sign-flip
    permutation p on the observed ranks." Enumerated exactly for n <= max_exact_n, otherwise a seeded
    Monte-Carlo approximation (never reached at n <= 10; kept so the function is total).
    """
    d = np.asarray(d, float)
    d = d[d != 0]
    n = len(d)
    if n == 0:
        return float("nan"), "no_nonzero_pairs"
    r = sstats.rankdata(np.abs(d))  # average ranks for ties
    total = r.sum()
    obs = float(r[d > 0].sum())
    centre = total / 2.0
    stat_obs = abs(obs - centre)
    if n <= max_exact_n:
        signs = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1).astype(float)
        wplus = signs @ r
        p = float(np.mean(np.abs(wplus - centre) >= stat_obs - 1e-12))
        return p, "sign_flip_exact"
    rng = np.random.default_rng(seed)
    b = 100000
    draws = rng.integers(0, 2, size=(b, n)).astype(float)
    wplus = draws @ r
    p = float((np.sum(np.abs(wplus - centre) >= stat_obs - 1e-12) + 1) / (b + 1))
    return p, "sign_flip_monte_carlo"


def wilcoxon_exact(d: Sequence[float], seed: int) -> dict:
    """Exact two-sided Wilcoxon signed-rank on paired differences (plan §7.2 primary test).

    Exact zeros are dropped (`zero_method="wilcox"`); the realised n is returned as `n_used` and is what
    `p_min_attainable` must be computed from. With ties in |Δ| the exact sign-flip permutation p is used.
    """
    d = np.asarray(d, float)
    used = d[d != 0]
    n_used = int(len(used))
    out = {"n_used": n_used, "p": float("nan"), "test_used": "none",
           "n_concordant_pairs_positive": int(np.sum(used > 0)),
           "n_concordant_pairs_negative": int(np.sum(used < 0)),
           "ties_in_abs_diff": has_abs_ties(used)}
    if n_used == 0:
        out["test_used"] = "not_run_all_pairs_zero"
        return out
    if out["ties_in_abs_diff"]:
        p, how = sign_flip_permutation_p(used, seed=seed)
        out["p"], out["test_used"] = p, how
        return out
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = sstats.wilcoxon(used, method="exact", zero_method="wilcox", alternative="two-sided")
    out["p"] = float(res.pvalue)
    out["statistic"] = float(res.statistic)
    out["test_used"] = "wilcoxon_exact"
    return out


def walsh_averages(d: Sequence[float]) -> np.ndarray:
    d = np.asarray(d, float)
    d = d[d != 0]
    i, j = np.triu_indices(len(d), k=0)
    return np.sort((d[i] + d[j]) / 2.0)


def hodges_lehmann(d: Sequence[float]) -> float:
    """Pseudomedian = median of the Walsh averages of the retained differences (plan §3)."""
    w = walsh_averages(d)
    return float(np.median(w)) if len(w) else float("nan")


def walsh_interval(d: Sequence[float], target_level: float = 0.95) -> dict:
    """Exact distribution-free Walsh-average interval (plan §3, round-2 Minor 1).

    Level rule: the SMALLEST attainable level >= `target_level`; where no attainable level reaches it
    (n = 5), the MAXIMUM attainable level. Returns lo, hi, the attained level and the order statistic k.
    """
    d = np.asarray(d, float)
    used = d[d != 0]
    n = len(used)
    out = {"ci_low": float("nan"), "ci_high": float("nan"), "ci_level_exact": float("nan"), "k_order": None,
           "n_used": int(n), "ties_in_abs_diff": has_abs_ties(used),
           "ci_level_note": ("level is nominal: ties in |difference| (the exact level assumes untied data; "
                             "amendment 2 m-10)") if has_abs_ties(used) else ""}
    if n < 2:
        return out
    w = walsh_averages(used)
    m = len(w)
    pmf = _signed_rank_pmf(n)
    cdf = np.cumsum(pmf)                      # cdf[t] = P(W+ <= t)
    best_k, best_level = 1, 1.0 - 2.0 * cdf[0]
    for k in range(1, m // 2 + 1):
        level = 1.0 - 2.0 * cdf[k - 1]
        if level >= target_level:
            best_k, best_level = k, level     # larger k = narrower interval = smaller attainable level
        else:
            break
    out.update({"ci_low": float(w[best_k - 1]), "ci_high": float(w[m - best_k]),
                "ci_level_exact": float(best_level), "k_order": int(best_k)})
    return out


def attainable_ci_levels(n_max: int = 12) -> dict:
    """{n: attained level} by enumeration — used to check `config: stats.attained_ci_level`."""
    out = {}
    for n in range(5, n_max + 1):
        d = np.arange(1.0, n + 1.0)           # any untied sample gives the same level
        out[n] = walsh_interval(d)["ci_level_exact"]
    return out


def p_min_attainable(n_used: int) -> float:
    """2 / 2**n_used (plan §7.3 item 4), computed from the realised n after zero-dropping."""
    if n_used is None or n_used <= 0:
        return float("nan")
    return float(2.0 / (2.0 ** n_used))


def leave_one_out_range(d: Sequence[float]) -> tuple[float, float]:
    """Range of the HL estimate over the n refits that each drop one patient (plan §7.2)."""
    d = np.asarray(d, float)
    if len(d) < 3:
        return float("nan"), float("nan")
    vals = [hodges_lehmann(np.delete(d, i)) for i in range(len(d))]
    vals = [v for v in vals if np.isfinite(v)]
    if not vals:
        return float("nan"), float("nan")
    return float(min(vals)), float(max(vals))


# --------------------------------------------------------------------------------------
# 3. Precision-weighted estimate (plan §7.2)
# --------------------------------------------------------------------------------------

def precision_weighted_estimate(pd_obj: PairedDifferences, continuity: float = CONTINUITY) -> dict:
    """Inverse-variance weighted mean paired difference, w = 1/(v_T + v_N) (plan §7.2).

    Zero-in-both pairs ONLY are excluded (amendment 2, D17): a pair with non-zero counts and an exactly
    zero difference stays in, because it is informative for a weighted mean.
    """
    mask = pd_obj.informative
    if not mask.any():
        return {"effect_weighted": float("nan"), "se_weighted": float("nan"), "n_used_weighted": 0}
    v = np.array([member_variance(kt, nt, continuity) + member_variance(kn, nn, continuity)
                  for kt, nt, kn, nn in zip(pd_obj.k_t[mask], pd_obj.n_t[mask], pd_obj.k_n[mask], pd_obj.n_n[mask])])
    w = 1.0 / v
    d = pd_obj.diff[mask]
    est = float(np.sum(w * d) / np.sum(w))
    se = float(math.sqrt(1.0 / np.sum(w)))
    return {"effect_weighted": est, "se_weighted": se, "n_used_weighted": int(mask.sum())}


# --------------------------------------------------------------------------------------
# 4. Co-primary count model: binomial GLM with patient fixed effect + MH fallback (plan §7.2)
# --------------------------------------------------------------------------------------

def count_model(pd_obj: PairedDifferences, usable_if: dict, scale: str = "X2",
                drop_zero_both: bool = True) -> dict:
    """Binomial GLM on (k, N-k) with patient as a fixed effect and `class` as the effect of interest.

    Quasi-binomial dispersion (`fit(scale="X2")`), t(df_resid) Wald interval on the class log odds ratio.
    Usable iff converged, |beta| < max_abs_beta and SE finite and < max_se (`config: stats.count_model`).
    Otherwise the Mantel-Haenszel stratified odds ratio over the informative pairs is used; if the MH
    ratio is infinite, only its sign is used and the interval is "not estimable" (plan §7.2, §9 risk 4).
    """
    import statsmodels.api as sm
    from statsmodels.stats.contingency_tables import StratifiedTable

    mask = pd_obj.informative if drop_zero_both else np.ones(pd_obj.n_pairs_total, bool)
    out = {"effect_count_model": float("nan"), "se_count_model": float("nan"), "ci_low_count": float("nan"),
           "ci_high_count": float("nan"), "p_count_model": float("nan"), "count_model_used": "none",
           "count_model_converged": False, "count_model_note": "", "n_pairs_count_model": int(mask.sum())}
    if mask.sum() < 2:
        out["count_model_note"] = "fewer than 2 informative pairs"
        return out

    kt, nt = pd_obj.k_t[mask], pd_obj.n_t[mask]
    kn, nn = pd_obj.k_n[mask], pd_obj.n_n[mask]
    npair = int(mask.sum())
    # rows: tumour then normal for each pair; design = intercept + patient dummies + class indicator
    k = np.concatenate([kt, kn])
    n = np.concatenate([nt, nn])
    pat = np.concatenate([np.arange(npair), np.arange(npair)])
    is_t = np.concatenate([np.ones(npair), np.zeros(npair)])
    dummies = np.column_stack([(pat == j).astype(float) for j in range(1, npair)]) if npair > 1 else np.zeros((2 * npair, 0))
    X = np.column_stack([np.ones(2 * npair), dummies, is_t])
    beta = se = float("nan")
    converged = False
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # Quasi-binomial fit in the proportion + var_weights = N parametrisation (audit round 1, Major 2).
            # A 2-column (successes, failures) endog with fit(scale="X2") returns a `scale` that is NOT
            # Pearson X2 / df_resid (it is smaller by a factor of about mean N), so the t intervals were
            # 5-30 times too narrow. beta is identical under both parametrisations; only scale, SE, the
            # interval and the Wald p change.
            fit = sm.GLM(np.asarray(k, float) / np.asarray(n, float), X, family=sm.families.Binomial(),
                         var_weights=np.asarray(n, float)).fit(scale=scale, use_t=True)
        beta = float(np.asarray(fit.params)[-1])
        se = float(np.asarray(fit.bse)[-1])
        converged = bool(getattr(fit, "converged", True))
        ci = np.asarray(fit.conf_int())[-1]
        p_glm = float(np.asarray(fit.pvalues)[-1])
    except Exception as exc:  # pragma: no cover - defensive
        out["count_model_note"] = f"GLM failed: {type(exc).__name__}: {exc}"
        ci = (float("nan"), float("nan"))
        p_glm = float("nan")
    usable = (converged and np.isfinite(beta) and abs(beta) < float(usable_if["max_abs_beta"])
              and np.isfinite(se) and se < float(usable_if["max_se"]))
    if bool(usable_if.get("converged", True)) is True and not converged:
        usable = False
    if usable:
        out.update({"effect_count_model": beta, "se_count_model": se, "ci_low_count": float(ci[0]),
                    "ci_high_count": float(ci[1]), "p_count_model": p_glm, "count_model_used": "glm_fixed",
                    "count_model_converged": True})
        return out

    # ---- Mantel-Haenszel fallback over the informative pairs
    out["count_model_note"] = (f"GLM not usable (converged={converged}, beta={beta:.4g}, se={se:.4g}); "
                              "Mantel-Haenszel fallback")
    tables = []
    for a, na_, b, nb in zip(kt, nt, kn, nn):
        if (a == 0 and b == 0) or (a == na_ and b == nb):
            continue                                  # non-informative stratum
        tables.append(np.array([[a, na_ - a], [b, nb - b]], dtype=float))
    if not tables:
        out["count_model_used"] = "mh_fallback"
        out["count_model_note"] += "; no informative stratum"
        return out
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with np.errstate(divide="ignore", invalid="ignore"):
            st = StratifiedTable(tables)
            lor = float(st.logodds_pooled)
            try:
                lo, hi = st.logodds_pooled_confint()
            except Exception:
                lo, hi = float("nan"), float("nan")
            try:
                p_mh = float(st.test_null_odds().pvalue)
            except Exception:
                p_mh = float("nan")
    out.update({"effect_count_model": lor, "ci_low_count": float(lo), "ci_high_count": float(hi),
                "p_count_model": p_mh, "count_model_used": "mh_fallback"})
    if not np.isfinite(lor):
        # every informative pair has k = 0 in the same member: take the sign of that direction
        num = float(sum(t[0, 0] for t in tables))
        den = float(sum(t[1, 0] for t in tables))
        sign = 1.0 if num > den else (-1.0 if num < den else 0.0)
        out["effect_count_model"] = float("inf") * sign if sign != 0 else 0.0
        out["ci_low_count"] = float("nan")
        out["ci_high_count"] = float("nan")
        out["count_model_note"] += "; MH ratio infinite, interval not estimable, sign only"
    return out


# --------------------------------------------------------------------------------------
# 5. Secondary unpaired contrast (plan §7.2: 13 tumour-only patients vs 10 normals)
# --------------------------------------------------------------------------------------

def _mannwhitney_null_cdf(n1: int, n2: int) -> np.ndarray:
    """Exact null cdf of the Mann-Whitney U statistic (no ties).

    Counts of arrangements by the standard recursion c(m, n, u) = c(m-1, n, u-n) + c(m, n-1, u),
    normalised to probabilities. Returns cdf[u] = P(U <= u) for u = 0 .. n1*n2.
    """
    n1, n2 = int(n1), int(n2)
    # dp[m][n] as a dict of 1-D count arrays, filled bottom-up
    prev_row = [np.array([1.0])]                      # m = 0: only u = 0 is possible, for every n
    for n in range(1, n2 + 1):
        prev_row.append(np.array([1.0]))
    for m in range(1, n1 + 1):
        row = [np.array([1.0])]                       # n = 0
        for n in range(1, n2 + 1):
            size = m * n + 1
            cur = np.zeros(size)
            left = row[n - 1]                         # c(m, n-1, u)
            cur[: len(left)] += left
            up = prev_row[n]                          # c(m-1, n, u-n)
            cur[n : n + len(up)] += up
            row.append(cur)
        prev_row = row
    counts = prev_row[n2]
    counts = counts / counts.sum()
    return np.cumsum(counts)


def unpaired_shift(x_tumour: Sequence[float], y_normal: Sequence[float], target_level: float = 0.95) -> dict:
    """Mann-Whitney exact test with Hodges-Lehmann shift and exact distribution-free interval.

    Plan §7.2 "Secondary (independent-sample)": 13 tumour-only patients vs the 10 normals, descriptive
    support only, never a verdict. The interval is the exact Moses interval at the smallest attainable
    level >= `target_level` (maximum attainable if none reaches it).
    """
    x = np.asarray([v for v in x_tumour if np.isfinite(v)], float)
    y = np.asarray([v for v in y_normal if np.isfinite(v)], float)
    out = {"effect": float("nan"), "ci_low": float("nan"), "ci_high": float("nan"),
           "ci_level_exact": float("nan"), "p": float("nan"), "n_x": int(len(x)), "n_y": int(len(y)),
           "test_used": "none"}
    if len(x) < 2 or len(y) < 2:
        return out
    diffs = np.sort((x[:, None] - y[None, :]).ravel())
    out["effect"] = float(np.median(diffs))
    ties = len(np.unique(np.concatenate([x, y]))) < len(x) + len(y)
    method = "asymptotic" if ties else "exact"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = sstats.mannwhitneyu(x, y, alternative="two-sided", method=method)
    out["p"] = float(res.pvalue)
    out["test_used"] = f"mannwhitneyu_{method}"
    n1, n2 = len(x), len(y)
    try:
        cdf = _mannwhitney_null_cdf(n1, n2)
        best_k, best_level = 1, 1.0 - 2.0 * cdf[0]
        for k in range(1, len(diffs) // 2 + 1):
            level = 1.0 - 2.0 * cdf[k - 1]
            if level >= target_level:
                best_k, best_level = k, level
            else:
                break
        out["ci_low"] = float(diffs[best_k - 1])
        out["ci_high"] = float(diffs[len(diffs) - best_k])
        out["ci_level_exact"] = float(best_level)
    except Exception as exc:  # pragma: no cover - defensive
        out["notes"] = f"exact interval unavailable: {type(exc).__name__}"
    return out


# --------------------------------------------------------------------------------------
# 6. GEE sensitivity (plan §7.2 Sensitivity 5) and BCa bootstrap (Sensitivity 2)
# --------------------------------------------------------------------------------------

def gee_sensitivity(pd_obj: PairedDifferences, cov_type: str = "bias_reduced",
                    cov_struct: str = "exchangeable", max_rows: int = 2_000_000) -> dict:
    """Binomial GEE, logit link, groups = patient, exchangeable correlation, bias-reduced covariance.

    statsmodels GEE reports z statistics, so the t(n_clusters - p) reference is applied here, in the
    script, not read from the summary table (plan §7.2 Sensitivity 5, round-2 Minor 8). The binomial
    denominators are represented by expanding each (k, N) to Bernoulli rows inside the patient cluster.
    """
    import statsmodels.api as sm
    from statsmodels.genmod.generalized_estimating_equations import GEE

    out = {"effect_gee": float("nan"), "se_gee": float("nan"), "ci_low_gee": float("nan"),
           "ci_high_gee": float("nan"), "p_gee": float("nan"), "n_clusters": 0,
           "scale_gee": float("nan"), "gee_note": ""}
    mask = pd_obj.kept
    if mask.sum() < 3:
        out["gee_note"] = "fewer than 3 informative pairs"
        return out
    rows_needed = float(np.sum(pd_obj.n_t[mask]) + np.sum(pd_obj.n_n[mask]))
    if rows_needed > max_rows:
        out["gee_note"] = f"expansion would need {rows_needed:.0f} rows > max_rows"
        return out
    endog, groups, is_t = [], [], []
    for i, pid in enumerate(np.asarray(pd_obj.patients, dtype=object)[mask]):
        for k, n, t in ((pd_obj.k_t[mask][i], pd_obj.n_t[mask][i], 1.0),
                        (pd_obj.k_n[mask][i], pd_obj.n_n[mask][i], 0.0)):
            k, n = int(k), int(n)
            endog.extend([1.0] * k + [0.0] * (n - k))
            groups.extend([pid] * n)
            is_t.extend([t] * n)
    endog = np.asarray(endog, float)
    is_t = np.asarray(is_t, float)
    X = np.column_stack([np.ones(len(endog)), is_t])
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model = GEE(endog, X, groups=np.asarray(groups, dtype=object), family=sm.families.Binomial(),
                        cov_struct=sm.cov_struct.Exchangeable() if cov_struct == "exchangeable"
                        else sm.cov_struct.Independence())
            fit = model.fit(cov_type=cov_type)
        beta = float(np.asarray(fit.params)[-1])
        se = float(np.asarray(fit.bse)[-1])
        n_clusters = int(len(set(groups)))
        dof = max(n_clusters - X.shape[1], 1)
        tcrit = float(sstats.t.ppf(0.975, dof))
        out.update({"effect_gee": beta, "se_gee": se, "ci_low_gee": beta - tcrit * se,
                    "ci_high_gee": beta + tcrit * se,
                    "p_gee": float(2 * sstats.t.sf(abs(beta / se), dof)) if se > 0 else float("nan"),
                    "n_clusters": n_clusters, "scale_gee": float(getattr(fit, "scale", float("nan"))),
                    "gee_note": f"t({dof}) reference applied in the script"})
    except Exception as exc:
        out["gee_note"] = f"GEE failed: {type(exc).__name__}: {exc}"
    return out


def bca_bootstrap_median(d: Sequence[float], n_resamples: int, seed: int, alpha: float = 0.05) -> dict:
    """BCa bootstrap median and CI of the paired differences (plan §7.2 Sensitivity 2).

    Reported only; never a decision statistic (plan §3: BCa under-covers at n = 10).
    """
    d = np.asarray([v for v in d if np.isfinite(v)], float)
    out = {"effect_bca_median": float("nan"), "ci_low_bca": float("nan"), "ci_high_bca": float("nan"),
           "n_resamples": int(n_resamples), "bca_note": ""}
    if len(d) < 3:
        out["bca_note"] = "fewer than 3 values"
        return out
    rng = np.random.default_rng(seed)
    obs = float(np.median(d))
    idx = rng.integers(0, len(d), size=(int(n_resamples), len(d)))
    boot = np.median(d[idx], axis=1)
    prop = float(np.mean(boot < obs))
    if prop <= 0 or prop >= 1:
        out.update({"effect_bca_median": obs, "ci_low_bca": float(np.quantile(boot, alpha / 2)),
                    "ci_high_bca": float(np.quantile(boot, 1 - alpha / 2)),
                    "bca_note": "z0 not estimable; percentile interval reported"})
        return out
    z0 = float(sstats.norm.ppf(prop))
    jack = np.array([np.median(np.delete(d, i)) for i in range(len(d))])
    jbar = jack.mean()
    denom = 6.0 * (np.sum((jbar - jack) ** 2) ** 1.5)
    a = float(np.sum((jbar - jack) ** 3) / denom) if denom != 0 else 0.0
    zl, zu = sstats.norm.ppf(alpha / 2), sstats.norm.ppf(1 - alpha / 2)

    def adj(z):
        v = z0 + (z0 + z) / (1 - a * (z0 + z))
        return float(np.clip(sstats.norm.cdf(v), 0.0, 1.0))

    out.update({"effect_bca_median": obs, "ci_low_bca": float(np.quantile(boot, adj(zl))),
                "ci_high_bca": float(np.quantile(boot, adj(zu))), "bca_note": f"z0={z0:.4g}, a={a:.4g}"})
    return out


# --------------------------------------------------------------------------------------
# 7. Multiplicity (plan §7.3)
# --------------------------------------------------------------------------------------

def bh_fdr(pvals: Sequence[float], m_fixed: int | None = None) -> np.ndarray:
    """Benjamini-Hochberg q-values with m FIXED (plan §7.3: m = 8; untested targets enter with p = 1)."""
    p = np.asarray(pvals, float)
    n = len(p)
    m = int(m_fixed) if m_fixed else n
    q = np.full(n, np.nan)
    finite = np.isfinite(p)
    if not finite.any():
        return q
    order = np.argsort(np.where(finite, p, np.inf))
    ranked = p[order]
    adj = np.full(n, np.nan)
    prev = 1.0
    for i in range(n - 1, -1, -1):
        if not np.isfinite(ranked[i]):
            continue
        val = min(prev, ranked[i] * m / (i + 1))
        adj[i] = val
        prev = val
    q[order] = np.minimum(adj, 1.0)
    return q


def bh_threshold_rank1(alpha: float, m: int) -> float:
    return float(alpha) / float(m)


def simes_p(pvals: Sequence[float], k: int | None = None) -> float:
    """Simes combination min_i k*p_(i)/i (plan §7.3; equals the minimum within-set BH q)."""
    p = np.asarray([v for v in pvals if v is not None], float)
    if len(p) == 0:
        return float("nan")
    p = np.where(np.isfinite(p), p, 1.0)
    kk = int(k) if k else len(p)
    s = np.sort(p)
    return float(min(1.0, np.min(kk * s / np.arange(1, len(s) + 1))))


# --------------------------------------------------------------------------------------
# 8. Correlation targets (plan §7.2, §7.4.3)
# --------------------------------------------------------------------------------------

def clopper_pearson(b: int, n: int, level: float = 0.95) -> tuple[float, float]:
    a = 1.0 - level
    lo = 0.0 if b == 0 else float(sstats.beta.ppf(a / 2, b, n - b + 1))
    hi = 1.0 if b == n else float(sstats.beta.ppf(1 - a / 2, b + 1, n - b))
    return lo, hi


def permutation_spearman(x: Sequence[float], y: Sequence[float], n_permutations: int, seed: int,
                         bootstrap_resamples: int = 0) -> dict:
    """Two-sided Monte-Carlo permutation test of Spearman rho (plan §7.2, round-3 C7).

    b = #{permutations with |rho*| >= |rho_obs|}; p = (b + 1)/(B + 1); the labels of ONE variable are
    permuted; average ranks for ties. A bootstrap CI for rho is reported but never decides a verdict.
    """
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    out = {"rho": float("nan"), "p_perm": float("nan"), "b": None, "B": int(n_permutations),
           "n_used": int(len(x)), "mc_ci_low": float("nan"), "mc_ci_high": float("nan"),
           "boot_ci_low": float("nan"), "boot_ci_high": float("nan")}
    if len(x) < 4:
        return out
    rho = float(sstats.spearmanr(x, y).statistic)
    out["rho"] = rho
    rng = np.random.default_rng(seed)
    rx = sstats.rankdata(x)
    ry = sstats.rankdata(y)
    b = 0
    for _ in range(int(n_permutations)):
        perm = rng.permutation(ry)
        r = float(np.corrcoef(rx, perm)[0, 1])
        if abs(r) >= abs(rho) - 1e-12:
            b += 1
    out["b"] = int(b)
    out["p_perm"] = float((b + 1) / (int(n_permutations) + 1))
    lo, hi = clopper_pearson(b, int(n_permutations))
    out["mc_ci_low"], out["mc_ci_high"] = lo, hi
    if bootstrap_resamples:
        idx = rng.integers(0, len(x), size=(int(bootstrap_resamples), len(x)))
        vals = []
        for row in idx:
            xa, ya = x[row], y[row]
            if len(np.unique(xa)) < 3 or len(np.unique(ya)) < 3:
                continue
            vals.append(sstats.spearmanr(xa, ya).statistic)
        if vals:
            out["boot_ci_low"] = float(np.nanquantile(vals, 0.025))
            out["boot_ci_high"] = float(np.nanquantile(vals, 0.975))
    return out


# --------------------------------------------------------------------------------------
# 9. Compositional sensitivity: centred log-ratio (plan §7.2 Sensitivity 1)
# --------------------------------------------------------------------------------------

def clr_component(counts_by_subtype: dict, target_labels: Sequence[str], continuity: float = CONTINUITY) -> float:
    """CLR coordinate of the target subtype among ALL subtypes of the parent compartment.

    log(x_target) - mean(log(x_all)), x = count + 0.5 (the plan's continuity correction).
    """
    labels = list(counts_by_subtype)
    if not labels:
        return float("nan")
    vals = np.array([float(counts_by_subtype[k]) + continuity for k in labels])
    tgt = sum(float(counts_by_subtype[k]) for k in labels if k in set(target_labels)) + continuity
    return float(np.log(tgt) - np.mean(np.log(vals)))


# --------------------------------------------------------------------------------------
# 10. Gene-set scores and the proportion / within-population decomposition
# --------------------------------------------------------------------------------------

def log1p_cp10k(counts: np.ndarray, totals: np.ndarray) -> np.ndarray:
    """log1p(count / total * 1e4) (config: scoring.normalisation)."""
    counts = np.asarray(counts, float)
    totals = np.asarray(totals, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        cp = np.where(totals > 0, counts / totals * 1e4, np.nan)
    return np.log1p(cp)


def gene_set_score(expr: np.ndarray) -> np.ndarray:
    """Mean of per-gene z-scores across the samples being compared (config: scoring.gene_set_score).

    `expr`: samples x genes, log1p-CP10K. A gene with zero variance across the samples contributes 0.
    """
    e = np.asarray(expr, float)
    if e.ndim != 2 or e.size == 0:
        return np.full(e.shape[0] if e.ndim == 2 else 0, np.nan)
    mu = np.nanmean(e, axis=0)
    sd = np.nanstd(e, axis=0, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.where(sd > 0, (e - mu) / sd, 0.0)
    return np.nanmean(z, axis=1)


def decompose_aggregate_change(p_t: np.ndarray, e_t: np.ndarray, p_n: np.ndarray, e_n: np.ndarray) -> dict:
    """Split an aggregate (compartment-level) change into composition shift vs within-population change.

    With compartment expression E = sum_s p_s * e_s (p_s = the subtype's share of compartment UMI,
    e_s = its CP10K for the gene), the exact two-term split is
        E_T - E_N = sum_s (p_T - p_N) * mean(e) + sum_s mean(p) * (e_T - e_N)
    (`docs/analysis-conventions.md`: "more cells, or more per cell?"). Returns both terms, their sum and
    each term's share of the absolute total.
    """
    p_t, e_t, p_n, e_n = (np.asarray(a, float) for a in (p_t, e_t, p_n, e_n))
    comp = float(np.nansum((p_t - p_n) * (e_t + e_n) / 2.0))
    within = float(np.nansum((p_t + p_n) / 2.0 * (e_t - e_n)))
    total = comp + within
    denom = abs(comp) + abs(within)
    return {"delta_total": total, "delta_composition": comp, "delta_within": within,
            "share_composition": float(abs(comp) / denom) if denom > 0 else float("nan"),
            "share_within": float(abs(within) / denom) if denom > 0 else float("nan")}
