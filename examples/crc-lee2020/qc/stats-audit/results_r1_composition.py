"""Results audit round 1 -- independent recomputation of composition targets R1, R4, R7 (SMC, paired) and BH m=8.

Reads ONLY results/tables/cell_counts_by_sample.tsv, data/processed/sample_sheet.tsv, config/config.yaml and,
for the comparison, results/tables/deviation_A3_scorecard.tsv. Does not import analysis/ code.
Run:  <python> -I qc/stats-audit/results_r1_composition.py > qc/stats-audit/results_r1_composition.log
"""
import itertools
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy import stats as ss
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[2]
cfg = yaml.safe_load(open(ROOT / "config/config.yaml"))
EXCL = set(cfg["inclusion"]["excluded_subtypes_from_numerator_and_denominator"])
MINP = int(cfg["inclusion"]["min_parent_cells"])
MIN200 = int(cfg["inclusion"]["min_cells_per_sample"])

cc = pd.read_csv(ROOT / "results/tables/cell_counts_by_sample.tsv", sep="\t", keep_default_na=False,
                 na_values=["NA"], dtype={"patient": str, "sample": str})
sh = pd.read_csv(ROOT / "data/processed/sample_sheet.tsv", sep="\t", keep_default_na=False, na_values=["NA"],
                 dtype={"patient": str, "sample": str, "matched_pair_id": str})
cc = cc[cc.cohort == "SMC"]
sh = sh[sh.cohort == "SMC"]
tot_cells = cc.groupby("sample").n_cells.sum()
# cross-check total cells with the sample sheet
chk = sh.set_index("sample").n_cells.astype(int)
assert (tot_cells.reindex(chk.index).fillna(0).astype(int) == chk).all(), "cell totals differ from sample sheet"

TARGETS = {"R1": (["Myofibroblasts"], "Stromal cells"),
           "R4": (["SPP1+", "SPP1+A", "SPP1+B"], "Myeloids"),
           "R7": (["Regulatory T cells"], "T cells")}

pairs = []
for pid, g in sh[sh.matched_pair_id.notna() & (sh.matched_pair_id != "")].groupby("matched_pair_id"):
    t = g[g["class"] == "Tumor"]["sample"].tolist()
    n = g[g["class"] == "Normal"]["sample"].tolist()
    if len(t) == 1 and len(n) == 1:
        pairs.append((pid, t[0], n[0]))
print(f"SMC declared matched pairs: {len(pairs)} -> {[p[0] for p in pairs]}")


def kN(sample, num, parent):
    s = cc[(cc["sample"] == sample) & (cc.cell_type == parent)]
    N = int(s[~s.cell_subtype.isin(EXCL)].n_cells.sum())
    k = int(s[s.cell_subtype.isin(num)].n_cells.sum())
    return k, N


def logit(k, N):
    p = (k + 0.5) / (N + 1)
    return math.log(p / (1 - p))


def signed_rank_pmf(n):
    pmf = np.array([1.0])
    for r in range(1, n + 1):
        new = np.zeros(len(pmf) + r)
        new[:len(pmf)] += pmf
        new[r:] += pmf
        pmf = new
    return pmf / pmf.sum()


def walsh(d):
    return np.sort([(d[i] + d[j]) / 2 for i in range(len(d)) for j in range(i, len(d))])


def exact_walsh_ci(d, target=0.95):
    n = len(d)
    w = walsh(d)
    M = len(w)
    cdf = np.cumsum(signed_rank_pmf(n))
    best = (1, 1 - 2 * cdf[0])
    for k in range(1, M // 2 + 1):
        lev = 1 - 2 * cdf[k - 1]
        if lev >= target:
            best = (k, lev)
        else:
            break
    k, lev = best
    return w[k - 1], w[M - k], lev


def signflip_p(d):
    r = ss.rankdata(np.abs(d))
    c = r.sum() / 2
    obs = abs(r[d > 0].sum() - c)
    cnt = 0
    for s in itertools.product([0, 1], repeat=len(d)):
        cnt += abs(np.dot(s, r) - c) >= obs - 1e-12
    return cnt / 2 ** len(d)


res = {}
for tid, (num, parent) in TARGETS.items():
    rows = []
    for pid, t, n in pairs:
        kt, Nt = kN(t, num, parent)
        kn, Nn = kN(n, num, parent)
        inc = tot_cells.get(t, 0) >= MIN200 and tot_cells.get(n, 0) >= MIN200 and Nt >= MINP and Nn >= MINP
        rows.append(dict(pair=pid, kt=kt, Nt=Nt, kn=kn, Nn=Nn, total_t=int(tot_cells.get(t, 0)),
                         total_n=int(tot_cells.get(n, 0)), included=inc,
                         d=logit(kt, Nt) - logit(kn, Nn), zero_both=(kt == 0 and kn == 0)))
    df = pd.DataFrame(rows)
    print(f"\n=== {tid}: {num} / {parent} (usable parent = compartment minus {sorted(EXCL)})")
    print(df.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    inc = df[df.included & ~df.zero_both]
    d = inc.d.to_numpy()
    d = d[np.abs(d) > 1e-8]
    n_used = len(d)
    ties = len(np.unique(np.abs(d))) < n_used
    if ties:
        p = signflip_p(d); how = "sign-flip exact (ties)"
    else:
        p = float(ss.wilcoxon(d, method="exact", zero_method="wilcox", alternative="two-sided").pvalue); how = "scipy exact"
    hl = float(np.median(walsh(d)))
    lo, hi, lev = exact_walsh_ci(d)
    # precision-weighted (drop zero-both only)
    keep = df[df.included & ~df.zero_both]
    vt = 1 / (keep.kt + .5) + 1 / (keep.Nt - keep.kt + .5)
    vn = 1 / (keep.kn + .5) + 1 / (keep.Nn - keep.kn + .5)
    w = 1 / (vt + vn)
    pw = float((w * keep.d).sum() / w.sum())
    # count model: binomial GLM with patient fixed effects, quasi-binomial scale X2
    long = []
    for _, r in keep.iterrows():
        long.append(dict(pair=r.pair, cls=1, k=r.kt, N=r.Nt))
        long.append(dict(pair=r.pair, cls=0, k=r.kn, N=r.Nn))
    L = pd.DataFrame(long)
    X = pd.get_dummies(L.pair, drop_first=True, dtype=float)
    X.insert(0, "const", 1.0)
    X["cls"] = L.cls.astype(float)
    y = np.column_stack([L.k, L.N - L.k]).astype(float)
    fit = sm.GLM(y, X, family=sm.families.Binomial()).fit(scale="X2")
    beta = float(fit.params["cls"]); se = float(fit.bse["cls"])
    tq = ss.t.ppf(0.975, fit.df_resid)
    res[tid] = dict(n_pairs_total=int(df.included.sum()), n_used=n_used, n_zero_both=int((df.included & df.zero_both).sum()),
                    n_zero_one=int((df.included & ((df.kt == 0) ^ (df.kn == 0))).sum()), n_pos=int((d > 0).sum()),
                    p=p, test=how, hl=hl, lo=lo, hi=hi, level=lev, pw=pw, beta=beta, blo=beta - tq * se, bhi=beta + tq * se,
                    p_min=2 / 2 ** n_used, excluded=df[~df.included].pair.tolist())
    print(f"n_pairs_included={res[tid]['n_pairs_total']} excluded={res[tid]['excluded']} n_used={n_used} "
          f"zero_both={res[tid]['n_zero_both']} zero_one={res[tid]['n_zero_one']} positive={res[tid]['n_pos']} ties={ties}")
    print(f"p ({how}) = {p:.6g}; p_min_attainable = {2 / 2 ** n_used:.6g}")
    print(f"HL = {hl:.6f}; exact Walsh CI [{lo:.6f}, {hi:.6f}] level {lev:.6f}")
    print(f"precision-weighted = {pw:.6f}; GLM(FE, X2) beta = {beta:.6f} [{beta - tq * se:.6f}, {beta + tq * se:.6f}] "
          f"converged={fit.converged}")

# ---- BH m = 8 with the family p of each target (composition from here; others from scorecard) ----
sc = pd.read_csv(ROOT / "results/tables/deviation_A3_scorecard.tsv", sep="\t")
smc = sc[sc.cohort == "SMC"].set_index("target_id")
fam = {}
for t in ["R1", "R4", "R7"]:
    r = res[t]
    fam[t] = r["p"] if r["n_used"] >= int(cfg["inclusion"]["usable_pairs_reported_min_smc"]) else 1.0
for t in ["R3", "R5b", "R9", "R10", "R11"]:
    fam[t] = float(smc.loc[t, "p_family"])
fam_s = pd.Series(fam)
m = 8
order = fam_s.sort_values()
q = order * m / np.arange(1, m + 1)
q = q[::-1].cummin()[::-1].clip(upper=1)
print("\n=== BH over m = 8 (composition p recomputed; expression/correlation p from the scorecard)")
cmp = pd.DataFrame({"p_family": fam_s, "q_recomputed": q.reindex(fam_s.index), "q_scorecard": smc.loc[fam_s.index, "q_BH"]})
print(cmp.to_string(float_format=lambda v: f"{v:.6g}"))

print("\n=== comparison with deviation_A3_scorecard.tsv (SMC)")
cols = {"n_pairs_total": "n_pairs_total", "n_used": "n_pairs_used", "n_pos": "n_concordant_pairs", "p": "p_exact",
        "hl": "effect", "lo": "ci_low", "hi": "ci_high", "level": "ci_level_exact", "pw": "effect_weighted",
        "beta": "effect_count_model", "blo": "ci_low_count", "bhi": "ci_high_count", "p_min": "p_min_attainable"}
bad = 0
for t in ["R1", "R4", "R7"]:
    for mine, theirs in cols.items():
        a = float(res[t][mine]); b = float(smc.loc[t, theirs])
        ok = abs(a - b) <= 1e-6 * max(1, abs(b))
        bad += (not ok)
        print(f"{t:4s} {theirs:20s} mine={a:.8g} scorecard={b:.8g} {'OK' if ok else 'MISMATCH'}")
print(f"\nMISMATCHES: {bad}")
sys.exit(0)
