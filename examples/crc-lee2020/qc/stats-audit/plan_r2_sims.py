"""Plan audit round 2 -- verification simulations on SYNTHETIC data only (no project data are read).

Run with the project's compute tool (project environment: numpy, scipy, statsmodels), e.g.
    python -I qc/stats-audit/plan_r2_sims.py > qc/stats-audit/plan_r2_sims.log
Seed 20240101.

Part A: C4 dissociation-stress control -- how often does the round-2 pass rule
        (max|exact-interval bound| < 0.25 AND max(n_pos, n_neg) <= 7 of 10) pass when there is NO
        tumour-normal stress difference, as a function of the inter-gene correlation of the stress set?
        Compared with the alternative rule proposed in plan-round-2 (|HL| < 0.5 AND sign count <= 7).
Part B: co-primary count model for an R4-like target (10 pairs, ~37 normal myeloid cells, ~300 tumour):
        convergence / separation rate of (i) binomial GLM with patient fixed effects, quasi-binomial scale;
        (ii) BinomialBayesMixedGLM (statsmodels, Laplace/MAP) on expanded Bernoulli rows;
        (iii) Mantel-Haenszel stratified OR (StratifiedTable).
"""
import warnings
import numpy as np
from itertools import combinations_with_replacement

SEED = 20240101
rng = np.random.default_rng(SEED)


def walsh_interval(d, lo_idx=9, hi_idx=47):
    """Exact Walsh-average interval; indices (1-based) 9 and 47 of the 55 Walsh averages = level 0.9512 at n = 10."""
    w = np.sort([(d[i] + d[j]) / 2 for i, j in combinations_with_replacement(range(len(d)), 2)])
    return w[lo_idx - 1], w[hi_idx - 1], np.median(w)


# ---------------------------------------------------------------- Part A
def sim_c4(rho, delta=0.0, n=10, G=23, reps=2000, patient_share=0.3):
    """Each gene's log-expression = patient effect + stress factor (shared across genes, gives inter-gene
    correlation rho at sample level) + gene noise. delta = tumour-normal shift of the stress factor in units of
    its own SD. Per-gene z-scores across the 2n samples; score = mean z; paired difference T - N."""
    res_old, res_new, widths = 0, 0, []
    for _ in range(reps):
        f = rng.normal(0, 1, (n, 2))                     # sample-level stress factor
        f[:, 1] += delta                                 # column 1 = tumour
        pat = rng.normal(0, 1, (n, 1, G))                # patient effect per gene (shared by both samples)
        eps = rng.normal(0, 1, (n, 2, G))
        # mix so that var = 1 per gene, corr between genes (same sample) ~ rho
        x = np.sqrt(rho) * f[:, :, None] + np.sqrt(patient_share * (1 - rho)) * pat \
            + np.sqrt((1 - patient_share) * (1 - rho)) * eps
        flat = x.reshape(2 * n, G)
        z = (flat - flat.mean(0)) / flat.std(0, ddof=1)
        s = z.mean(1).reshape(n, 2)
        d = s[:, 1] - s[:, 0]
        lo, hi, hl = walsh_interval(d)
        widths.append(hi - lo)
        ns = max((d > 0).sum(), (d < 0).sum())
        res_old += (max(abs(lo), abs(hi)) < 0.25) and (ns <= 7)
        res_new += (abs(hl) < 0.5) and (ns <= 7)
    return res_old / reps, res_new / reps, float(np.median(widths))


print("Part A -- C4 pass probability (n = 10 pairs, 23-gene set, 2000 reps per row)")
print("rho  delta  P(pass, round-2 rule: |CI bound|<0.25 & sign<=7)  P(pass, |HL|<0.5 & sign<=7)  median CI width (z)")
for rho in (0.05, 0.2, 0.4, 0.6):
    for delta in (0.0, 0.5, 1.0):
        a, b, w = sim_c4(rho, delta)
        print(f"{rho:4.2f} {delta:5.1f}  {a:8.3f}  {b:8.3f}  {w:6.2f}")

# ---------------------------------------------------------------- Part B
import statsmodels.api as sm
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
from statsmodels.stats.contingency_tables import StratifiedTable
from scipy.special import expit, logit


def r4_pairs(p_normal, p_tumour, sd=1.0, n=10, mean_nn=37, mean_nt=300):
    nn = np.maximum(rng.poisson(mean_nn, n), 20)
    nt = rng.poisson(mean_nt, n)
    u = rng.normal(0, sd, n)
    kn = rng.binomial(nn, expit(logit(p_normal) + u))
    kt = rng.binomial(nt, expit(logit(p_tumour) + u))
    return kn, nn, kt, nt


def fit_fixed(kn, nn, kt, nt):
    keep = (kn + kt) > 0                                  # zero-both pairs are uninformative in a stratified model
    m = keep.sum()
    k = np.r_[kn[keep], kt[keep]]
    N = np.r_[nn[keep], nt[keep]]
    pat = np.r_[np.arange(m), np.arange(m)]
    X = np.zeros((2 * m, m + 1))
    X[np.arange(2 * m), pat] = 1
    X[m:, m] = 1                                          # class = tumour
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            r = sm.GLM(np.c_[k, N - k], X, family=sm.families.Binomial()).fit(scale="X2")
            b, se = r.params[-1], r.bse[-1]
            ok = r.converged and np.isfinite(se) and abs(b) < 10 and se < 5
        except Exception:
            return False, np.nan
    return bool(ok), b


def fit_bayes(kn, nn, kt, nt):
    rows = []
    for i in range(len(kn)):
        for cls, k, N in ((0, kn[i], nn[i]), (1, kt[i], nt[i])):
            rows += [(1, cls, i)] * k + [(0, cls, i)] * (N - k)
    a = np.array(rows)
    y, cls, pat = a[:, 0], a[:, 1], a[:, 2]
    exog = np.c_[np.ones_like(cls), cls].astype(float)
    exog_vc = np.eye(len(kn))[pat]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            r = BinomialBayesMixedGLM(y, exog, exog_vc, ident=np.zeros(len(kn), int), vcp_p=0.5).fit_map()
            return bool(np.all(np.isfinite(r.fe_sd))), r.fe_mean[1]
        except Exception:
            return False, np.nan


def fit_mh(kn, nn, kt, nt):
    tabs = [np.array([[kt[i], nt[i] - kt[i]], [kn[i], nn[i] - kn[i]]]) for i in range(len(kn))
            if (kn[i] + kt[i]) > 0]
    st = StratifiedTable(tabs)
    num = sum(t[0, 0] * t[1, 1] / t.sum() for t in tabs)
    den = sum(t[0, 1] * t[1, 0] / t.sum() for t in tabs)
    return (num > 0 and den > 0), np.sign(num - den), st.test_null_odds().pvalue


print("\nPart B -- count-model behaviour, R4-like data (10 pairs, N_normal ~ max(Pois(37),20), N_tumour ~ Pois(300))")
for label, pn, pt in (("literature effect 0.68% -> 11.6%", 0.0068, 0.116),
                      ("1-logit shift from 5%", 0.05, expit(logit(0.05) + 1)),
                      ("null, 5% both", 0.05, 0.05)):
    reps = 200
    fx = by = mh_fin = 0
    n_all_normal_zero = 0
    signs_fixed = []
    for _ in range(reps):
        kn, nn, kt, nt = r4_pairs(pn, pt)
        n_all_normal_zero += (kn.sum() == 0)
        ok, b = fit_fixed(kn, nn, kt, nt); fx += ok; signs_fixed.append(np.sign(b) if np.isfinite(b) else 0)
        ok2, _ = fit_bayes(kn, nn, kt, nt); by += ok2
        ok3, _, _ = fit_mh(kn, nn, kt, nt); mh_fin += ok3
    print(f"{label:36s} fixed-effects quasi-binomial usable: {fx/reps:.3f} | Bayes GLMM finite: {by/reps:.3f} | "
          f"MH OR finite: {mh_fin/reps:.3f} | all normals k=0: {n_all_normal_zero/reps:.3f}")
