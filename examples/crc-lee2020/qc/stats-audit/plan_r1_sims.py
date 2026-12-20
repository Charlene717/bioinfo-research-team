"""Plan audit round 1 — verification on SYNTHETIC data only (no project data read).
Checks: (1) exact signed-rank null distribution / attainable p at n=5,6,10;
(2) power of exact two-sided signed-rank at n=10 for a 1-logit shift, with and without
binomial sampling noise from small parent compartments, at alpha=0.05 and at a
Bonferroni-worst-case 0.05/11; (3) coverage of BCa bootstrap CI for the median vs the
exact Hodges-Lehmann (Walsh-average) CI at n=10 and n=5; (4) empirical-logit zero artefact.
Run: python -I qc/stats-audit/plan_r1_sims.py   (seed 20240101)"""
import itertools, numpy as np
from scipy import stats
rng = np.random.default_rng(20240101)

def exact_dist(n):
    # distribution of W+ under H0 (all 2^n sign patterns)
    ranks = np.arange(1, n + 1)
    w = np.array([ranks[np.array(s, bool)].sum() for s in itertools.product([0, 1], repeat=n)])
    return w
def exact_p(d):
    # sign-flip exact test on ranks of |d| (zeros dropped), two-sided
    d = d[d != 0]; n = len(d)
    r = stats.rankdata(np.abs(d)); wobs = r[d > 0].sum()
    W = np.array([r[np.array(s, bool)].sum() for s in itertools.product([0, 1], repeat=n)])
    mu = r.sum() / 2
    return np.mean(np.abs(W - mu) >= abs(wobs - mu) - 1e-9)

print("== (1) attainable two-sided exact p ==")
for n in (5, 6, 10):
    W = exact_dist(n); mu = n * (n + 1) / 4
    ps = sorted(set(np.round([np.mean(np.abs(W - mu) >= abs(w - mu)) for w in range(0, int(mu) + 1)], 5)))
    print(n, "smallest p values:", ps[:6])

def walsh_ci(d, conf=0.95):
    n = len(d); wa = np.sort([(d[i] + d[j]) / 2 for i in range(n) for j in range(i, n)])
    W = exact_dist(n); M = len(wa)
    # largest k with P(W <= k-1) <= alpha/2  -> CI = [wa[k-1], wa[M-k]]
    alpha = 1 - conf; k = 0
    while np.mean(W <= k) <= alpha / 2: k += 1
    if k == 0: return wa[0], wa[-1], 1 - 2 * np.mean(W <= 0) if False else 1.0 - 2 ** (1 - n)
    cover = 1 - 2 * np.mean(W <= k - 1)
    return wa[k - 1], wa[M - k], cover

def sim_diffs(n, shift, sd_d, N=None, p0=0.05, between_sd=1.0):
    if N is None:
        return rng.normal(shift, sd_d, n)
    base = rng.normal(np.log(p0 / (1 - p0)), between_sd, n)
    dl = rng.normal(shift, sd_d, n)
    pn = 1 / (1 + np.exp(-base)); pt = 1 / (1 + np.exp(-(base + dl)))
    kn = rng.binomial(N[0], pn); kt = rng.binomial(N[1], pt)
    el = lambda k, NN: np.log((k + 0.5) / (NN - k + 0.5))
    return el(kt, N[1]) - el(kn, N[0])

print("\n== (2) power, exact two-sided signed-rank, n=10, shift=1 logit ==")
R = 4000
for label, kw in [("no sampling noise, SD_diff=1", dict(N=None)),
                  ("SD_diff=1 + binomial noise, N_normal=37, N_tumour=300, p0=0.05", dict(N=(37, 300))),
                  ("SD_diff=1 + binomial noise, N_normal=20, N_tumour=300, p0=0.05", dict(N=(20, 300)))]:
    p = np.array([exact_p(sim_diffs(10, 1.0, 1.0, **kw)) for _ in range(R)])
    print(f"{label}: power@0.05={np.mean(p < 0.05):.3f}  power@0.05/11={np.mean(p < 0.05/11):.3f}  P(p<=0.00195)={np.mean(p <= 0.00196):.3f}")
for sd in (0.5, 1.5, 2.0):
    p = np.array([exact_p(sim_diffs(10, 1.0, sd)) for _ in range(R)])
    print(f"no noise, SD_diff={sd}: power@0.05={np.mean(p < 0.05):.3f}")

print("\n== (3) CI coverage for the centre of the paired differences (true centre = 1) ==")
def bca_median(d, B=2000):
    res = stats.bootstrap((d,), np.median, method="BCa", n_resamples=B, random_state=rng)
    return res.confidence_interval.low, res.confidence_interval.high
for n in (10, 5):
    for dist in ("normal", "t3"):
        cb = ch = 0; wb = []; wh = []; nanb = 0; R3 = 400
        for _ in range(R3):
            d = 1 + (rng.normal(0, 1, n) if dist == "normal" else rng.standard_t(3, n))
            try:
                lo, hi = bca_median(d)
            except Exception:
                lo, hi = np.nan, np.nan
            if np.isnan(lo): nanb += 1
            else:
                cb += lo <= 1 <= hi; wb.append(hi - lo)
            lo2, hi2, cov = walsh_ci(d)
            ch += lo2 <= 1 <= hi2; wh.append(hi2 - lo2)
        print(f"n={n} {dist}: BCa-median coverage={cb/(R3-nanb):.3f} (nominal .95; {nanb} failed) width={np.median(wb):.2f} | "
              f"exact HL coverage={ch/R3:.3f} (guaranteed {cov:.4f}) width={np.median(wh):.2f}")
# null: how often does BCa-median CI exclude 0 at n=5 when true centre = 0?
ex = 0; R4 = 400
for _ in range(R4):
    d = rng.normal(0, 1, 5)
    try:
        lo, hi = bca_median(d); ex += (lo > 0) or (hi < 0)
    except Exception: pass
print(f"n=5, H0 true: BCa-median 95% CI excludes 0 in {ex/R4:.3f} of runs (exact test can never reject at 0.05)")

print("\n== (4) empirical-logit zero artefact ==")
el = lambda k, N: np.log((k + 0.5) / (N - k + 0.5))
for Nn, Nt in [(20, 500), (37, 500), (20, 50)]:
    print(f"k=0 in both, N_normal={Nn}, N_tumour={Nt}: delta = {el(0, Nt) - el(0, Nn):+.2f} logit (true delta unknown, both zero)")
print("SE of empirical logit at p=0.05: N=20 ->", round(float(np.sqrt(1/(1+.5)+1/(19+.5))), 2),
      "; N=37 ->", round(float(np.sqrt(1/(1.85+.5)+1/(35.15+.5))), 2), "; N=300 ->", round(float(np.sqrt(1/(15+.5)+1/(285+.5))), 2))
