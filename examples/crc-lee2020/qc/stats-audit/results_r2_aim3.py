"""Results audit round 2 -- independent recomputation for Aim 3 (exploratory).

(1) 3a: pairwise Spearman rho and permutation p, and the partial Spearman (rank residuals) with the
    adjustment set the code uses (third logit + log parent cells of BOTH compartments + log total cells +
    Unknown % of BOTH compartments + frac_epithelial), rebuilt from cell_counts_by_sample.tsv and the sample
    sheet - not from the 3a per-tumour table - and a leave-one-out range for one partial.
(2) 3b: Page's L and its exact one-sided null by brute-force enumeration of all (3!)^n within-patient rank
    orders, from cell counts (fractions recomputed), and the minimum attainable p.
(3) 3d: R1 recomputed from the 3d re-derived counts with the section-6 inclusion rule (>= 20 parent cells,
    both members) applied, versus the 10-pair version in the summary.
Run: <python> -I qc/stats-audit/results_r2_aim3.py > qc/stats-audit/results_r2_aim3.log
"""
import itertools
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy import stats as ss

ROOT = Path(__file__).resolve().parents[2]
cfg = yaml.safe_load(open(ROOT / "config/config.yaml"))
EXCL = set(cfg["inclusion"]["excluded_subtypes_from_numerator_and_denominator"])
cc = pd.read_csv(ROOT / "results/tables/cell_counts_by_sample.tsv", sep="\t", keep_default_na=False, na_values=["NA"])
sh = pd.read_csv(ROOT / "data/processed/sample_sheet.tsv", sep="\t", keep_default_na=False, na_values=["NA"])
POP = {"myofibroblast_of_stromal": (["Myofibroblasts"], "Stromal cells"),
       "spp1_of_myeloid": (["SPP1+", "SPP1+A", "SPP1+B"], "Myeloids"),
       "treg_of_t": (["Regulatory T cells"], "T cells")}


def kN(cohort, sample, num, parent):
    s = cc[(cc.cohort == cohort) & (cc["sample"] == sample) & (cc.cell_type == parent)]
    N = int(s[~s.cell_subtype.isin(EXCL)].n_cells.sum())
    k = int(s[s.cell_subtype.isin(num)].n_cells.sum())
    unk = 100 * s[s.cell_subtype.isin(EXCL)].n_cells.sum() / max(1, s.n_cells.sum())
    return k, N, unk


def logit(k, N):
    p = (k + 0.5) / (N + 1)
    return np.log(p / (1 - p))


# ---------------- 3a ----------------
tot = cc.groupby(["cohort", "sample"]).n_cells.sum()
smc_t = sh[(sh.cohort == "SMC") & (sh["class"] == "Tumor")].set_index("sample")
rows = []
for s in smc_t.index:
    r = {"sample": s, "log_total": np.log(tot[("SMC", s)]), "frac_epi": float(smc_t.loc[s, "frac_epithelial"])}
    ok = tot[("SMC", s)] >= 200
    for name, (num, par) in POP.items():
        k, N, u = kN("SMC", s, num, par)
        r[f"L_{name}"] = logit(k, N); r[f"logN_{name}"] = np.log(N) if N > 0 else np.nan; r[f"unk_{name}"] = u
        ok &= N >= 20
    r["ok"] = ok
    rows.append(r)
D = pd.DataFrame(rows)
D = D[D.ok].reset_index(drop=True)
print(f"3a: {len(D)} SMC tumours usable for all three fractions")


def rk(v):
    return ss.rankdata(v)


def partial(x, y, covs):
    covs = [c for c in covs if np.std(c) > 1e-10 * max(1, np.max(np.abs(c)))]
    X = np.column_stack([np.ones(len(x))] + [rk(c) for c in covs])
    ex = rk(x) - X @ np.linalg.lstsq(X, rk(x), rcond=None)[0]
    ey = rk(y) - X @ np.linalg.lstsq(X, rk(y), rcond=None)[0]
    return np.corrcoef(ex, ey)[0, 1], len(covs)


names = list(POP)
rng = np.random.default_rng(777)
for a, b in itertools.combinations(names, 2):
    third = [n for n in names if n not in (a, b)][0]
    x, y = D[f"L_{a}"].to_numpy(), D[f"L_{b}"].to_numpy()
    rho = ss.spearmanr(x, y).statistic
    ry = rk(y); rx = rk(x)
    perm = np.array([np.corrcoef(rx, rng.permutation(ry))[0, 1] for _ in range(100000)])
    p = (np.sum(np.abs(perm) >= abs(rho) - 1e-12) + 1) / (100000 + 1)
    covs = [D[f"L_{third}"].to_numpy(), D[f"logN_{a}"].to_numpy(), D[f"logN_{b}"].to_numpy(), D.log_total.to_numpy(),
            D[f"unk_{a}"].to_numpy(), D[f"unk_{b}"].to_numpy(), D.frac_epi.to_numpy()]
    pr, ncov = partial(x, y, covs)
    loo = [partial(np.delete(x, i), np.delete(y, i), [np.delete(c, i) for c in covs])[0] for i in range(len(x))]
    print(f"{a}__{b}: rho = {rho:.6f}, perm p (B = 1e5) = {p:.4f}; partial rho = {pr:.6f} "
          f"({ncov} informative covariate columns, residual df = {len(x) - ncov - 1}); "
          f"LOO partial range {min(loo):.4f} to {max(loo):.4f}")

# ---------------- 3b ----------------
print("\n3b: Page's L by brute-force enumeration")
k3 = sh[sh.cohort == "KUL3"]
order = ["Normal", "Border", "Tumor"]
perms = list(itertools.permutations([1, 2, 3]))
for name, (num, par) in POP.items():
    vals, used = [], []
    for pat, g in k3.groupby("patient"):
        samp = {c: g[g["class"] == c]["sample"].tolist() for c in order}
        if any(len(samp[c]) != 1 for c in order):
            continue
        rec, ok = [], True
        for c in order:
            s = samp[c][0]
            k, N, _ = kN("KUL3", s, num, par)
            ok &= (tot[("KUL3", s)] >= 200) and N >= 20
            rec.append(logit(k, N))
        if ok:
            vals.append(rec); used.append(pat)
    V = np.array(vals)
    R = np.apply_along_axis(ss.rankdata, 1, V)
    L = float(np.sum(np.arange(1, 4) * R.sum(axis=0)))
    n = len(V)
    cnt = 0; tot_orders = 0; lmax = 14 * n
    for combo in itertools.product(perms, repeat=n):
        Lp = sum(sum(j * r for j, r in zip((1, 2, 3), p_)) for p_ in combo)
        cnt += Lp >= L - 1e-9; tot_orders += 1
    mono = int(np.sum(np.all(np.diff(V, axis=1) > 0, axis=1)))
    bac = int(np.sum(V[:, 1] > V[:, 2]))
    print(f"{name}: triples {used} (n = {n}); monotone N<B<T {mono}; border > core {bac}; L = {L:.0f}; "
          f"exact one-sided p = {cnt}/{tot_orders} = {cnt / tot_orders:.6f}; p_min = 1/{tot_orders} = {1 / tot_orders:.6g}")

# ---------------- 3d ----------------
print("\n3d: R1 under the re-derived label, with and without the section-6 inclusion rule")
r3 = pd.read_csv(ROOT / "results/tables/aim3_exploratory_3d_r1_recomputed.tsv", sep="\t")
pairs = sh[(sh.cohort == "SMC") & sh.matched_pair_id.notna() & (sh.matched_pair_id.astype(str) != "")]
for res in sorted(r3.resolution.unique()):
    t = r3[r3.resolution == res].set_index("sample")
    d_all, d_inc, excl = [], [], []
    for pid, g in pairs.groupby("matched_pair_id"):
        ts = g[g["class"] == "Tumor"]["sample"].iloc[0]; ns = g[g["class"] == "Normal"]["sample"].iloc[0]
        d = logit(t.loc[ts, "k_rederived_myofibroblasts"], t.loc[ts, "N_stromal_cells"]) - \
            logit(t.loc[ns, "k_rederived_myofibroblasts"], t.loc[ns, "N_stromal_cells"])
        d_all.append(d)
        if t.loc[ts, "N_stromal_cells"] >= 20 and t.loc[ns, "N_stromal_cells"] >= 20:
            d_inc.append(d)
        else:
            excl.append(pid)
    for lab, dd in (("all 10 pairs (summary)", d_all), (f"section-6 rule (excludes {excl})", d_inc)):
        dd = np.array(dd)
        w = [(dd[i] + dd[j]) / 2 for i in range(len(dd)) for j in range(i, len(dd))]
        print(f"  res {res}: {lab}: n = {len(dd)}, positive = {(dd > 0).sum()}, HL = {np.median(w):.3f}, "
              f"exact p = {ss.wilcoxon(dd, method='exact').pvalue:.6f}")
