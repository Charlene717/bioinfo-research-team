"""Plan audit round 3 -- small verification checks on SYNTHETIC numbers only (no project data are read).

Run:  python3 -I qc/stats-audit/plan_r3_checks.py > qc/stats-audit/plan_r3_checks.log
Seed 20240101. Needs numpy + scipy only.

1. Exact signed-rank attained interval levels for n = 5..10 (plan §3, config stats.attained_ci_level).
2. Simes p versus the minimum within-set BH-adjusted q (designer question b): identity check on random p-vectors.
3. Monte-Carlo permutation p floor and threshold crossing at B = 10,000 (designer question c).
4. R11 gate: config min_fraction_of_tumours = 0.6667 versus the plan's ">= 2/3" at n divisible by 3.
5. C4 majority-sign flag: null firing probability of max(#pos, #neg) >= ceil(0.8 n) for n = 5, 6, 9, 10.
"""
import math
from itertools import combinations
import numpy as np
from scipy.stats import binom

SEED = 20240101
rng = np.random.default_rng(SEED)

# ---------------------------------------------------------------- 1
print("1. Exact Walsh-interval levels (smallest attainable >= 0.95; max if none)")
for n in range(5, 11):
    # null distribution of the signed-rank statistic T+ by enumeration of subsets
    counts = np.zeros(n * (n + 1) // 2 + 1, dtype=int)
    for r in range(n + 1):
        for c in combinations(range(1, n + 1), r):
            counts[sum(c)] += 1
    cdf = np.cumsum(counts) / 2 ** n
    levels = [(T, 1 - 2 * cdf[T]) for T in range(len(cdf)) if 1 - 2 * cdf[T] > 0]
    ok = [lv for lv in levels if lv[1] >= 0.95]
    T, lv = (max(ok, key=lambda x: x[0]) if ok else (0, 1 - 2 * cdf[0]))
    print(f"   n = {n:2d}: T <= {T}  level = {lv:.4f}   p_min_attainable = {2 / 2 ** n:.5f}"
          f"   below 0.05/8? {2 / 2 ** n < 0.05 / 8}")

# ---------------------------------------------------------------- 2
def bh_adjust(p):
    p = np.asarray(p, float); k = len(p); o = np.argsort(p)
    q = np.empty(k); prev = 1.0
    for rank in range(k, 0, -1):
        i = o[rank - 1]; prev = min(prev, p[i] * k / rank); q[i] = prev
    return np.minimum(q, 1.0)

def simes(p):
    p = np.sort(np.asarray(p, float)); k = len(p)
    return min(1.0, float(np.min(p * k / np.arange(1, k + 1))))

maxdiff = 0.0
for k in (3, 5):
    for _ in range(100000):
        p = rng.uniform(0, 1, k) ** rng.uniform(0.2, 3)
        maxdiff = max(maxdiff, abs(simes(p) - bh_adjust(p).min()))
print(f"\n2. Simes p vs min BH-adjusted q, k in (3, 5), 200,000 random vectors: max |difference| = {maxdiff:.2e}")
# effect of an NA gene entering with p = 1 (k = full set size) vs being dropped (k = number tested)
p4 = np.array([0.001, 0.004, 0.03, 0.2])
print(f"   NA handling example, 4 tested genes of a 5-gene set: Simes(k = 4) = {simes(p4):.4f}; "
      f"Simes(k = 5, NA -> p = 1) = {simes(np.r_[p4, 1.0]):.4f}")

# ---------------------------------------------------------------- 3
B = 10000
floor = 1 / (B + 1)
thr = 0.05 / 8
bmax = math.floor(thr * (B + 1) - 1)
print(f"\n3. Monte-Carlo permutation p, B = {B}: floor = {floor:.3e}; rank-1 BH threshold = {thr:.5f}; "
      f"ratio = {thr / floor:.1f}")
print(f"   p <= 0.00625 iff b <= {bmax}")
for ptrue in (0.002, 0.004, 0.005, 0.00625, 0.008):
    prob = binom.cdf(bmax, B, ptrue)
    se = math.sqrt(ptrue * (1 - ptrue) / B)
    print(f"   true p = {ptrue:.5f}: MC SE = {se:.5f}; P(estimated p <= 0.00625) = {prob:.3f}")

# ---------------------------------------------------------------- 4
print("\n4. R11 gate boundary: plan '>= 2/3' vs config 'fraction >= 0.6667'")
for n in range(18, 24):
    need = math.ceil(2 * n / 3)
    plan_pass = 3 * need >= 2 * n
    cfg_pass = need / n >= 0.6667
    flag = "  <-- DISAGREE" if plan_pass != cfg_pass else ""
    print(f"   n = {n}: {need}/{n} = {need / n:.5f}  plan passes: {plan_pass}  config passes: {cfg_pass}{flag}")

# ---------------------------------------------------------------- 5
print("\n5. C4 majority-sign flag, null firing probability (sign rule only; |HL| >= 0.5 adds to this)")
for n in (5, 6, 9, 10):
    m = math.ceil(0.8 * n)
    pr = sum(math.comb(n, j) for j in range(n + 1) if max(j, n - j) >= m) / 2 ** n
    print(f"   n = {n:2d}: flag iff majority >= {m}:  P = {pr:.3f}")
