"""Results audit round 1 -- independent end-to-end recomputation of expression targets R5b and R3 (SMC).

Pipeline re-implemented here (no analysis/ import): pseudobulk columns selected from
results/objects/pseudobulk_counts_SMC.tsv.gz by POSITION following results/tables/pseudobulk_groups_SMC.tsv
(group ids are not unique) -> complete pairs (both groups >= 20 cells, both samples >= 200 cells) -> low-count
filter (>= 10 counts in >= 5 columns) -> PyDESeq2 ~ patient + class, refit_cooks=False, cooks_filter=False,
independent_filter=False, unshrunken LFC -> set rule / Simes -> stress-adjusted ~ patient + stress + class.
Plus SPP1 plausibility checks: per-pair counts, zeros in normals, leave-one-pair-out, SPP1+-excluded myeloids.
Run: <python> -I qc/stats-audit/results_r1_expression.py > qc/stats-audit/results_r1_expression.log
"""
import gzip
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy import stats as ss

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
cfg = yaml.safe_load(open(ROOT / "config/config.yaml"))
G = pd.read_csv(ROOT / "results/tables/pseudobulk_groups_SMC.tsv", sep="\t", keep_default_na=False, na_values=["NA"])
sh = pd.read_csv(ROOT / "data/processed/sample_sheet.tsv", sep="\t", keep_default_na=False, na_values=["NA"],
                 dtype={"matched_pair_id": str})
sh = sh[sh.cohort == "SMC"]

# ---- read the matrix once; columns by position ----
with gzip.open(ROOT / "results/objects/pseudobulk_counts_SMC.tsv.gz", "rt") as fh:
    header = fh.readline().rstrip("\n").split("\t")
assert header[0] == "gene" and len(header) - 1 == len(G), (len(header), len(G))
raw_ids = [h for h in header[1:]]
assert all(a.split(".")[0] == b.split(".")[0] or a == b for a, b in zip(raw_ids, G.group_id)), "order mismatch"
n_dup = int(G.group_id.duplicated().sum())
print(f"groups: {len(G)}; duplicated group_id strings: {n_dup} (columns addressed by position)")
M = pd.read_csv(ROOT / "results/objects/pseudobulk_counts_SMC.tsv.gz", sep="\t", header=None, skiprows=1,
                index_col=0, dtype={0: str}, engine="c").astype(np.int64)
M.columns = range(len(G))
print(f"matrix: {M.shape[0]} genes x {M.shape[1]} columns")
genes = M.index.astype(str)
# column sum check against total_umi
csum = M.sum(axis=0).to_numpy()
print("column sums == pseudobulk_groups.total_umi for all columns:", bool((csum == G.total_umi.to_numpy()).all()))

pairs = []
for pid, g in sh[sh.matched_pair_id.notna() & (sh.matched_pair_id != "")].groupby("matched_pair_id"):
    pairs.append((pid, g[g["class"] == "Tumor"]["sample"].iloc[0], g[g["class"] == "Normal"]["sample"].iloc[0]))
p200 = sh.set_index("sample").passes_min200.astype(str).eq("True")


def pos(sample, level, pop):
    idx = np.where((G["sample"] == sample) & (G.level == level) & (G.population == pop))[0]
    assert len(idx) <= 1, (sample, level, pop, idx)
    return int(idx[0]) if len(idx) else None


def complete(level, pop):
    out = []
    for pid, t, n in pairs:
        it, inn = pos(t, level, pop), pos(n, level, pop)
        ok = (it is not None and inn is not None and p200[t] and p200[n]
              and G.n_cells[it] >= 20 and G.n_cells[inn] >= 20)
        out.append(dict(pair=pid, t=t, n=n, it=it, inn=inn, ct=G.n_cells[it] if it is not None else 0,
                        cn=G.n_cells[inn] if inn is not None else 0, complete=ok))
    return pd.DataFrame(out)


def deseq(cols, md, design):
    from pydeseq2.dds import DeseqDataSet
    from pydeseq2.ds import DeseqStats
    C = M.iloc[:, cols].copy()
    C.columns = md.index
    keep = (C >= 10).sum(axis=1) >= 5
    C = C.loc[keep]
    dds = DeseqDataSet(counts=C.T, metadata=md, design=design, refit_cooks=False, n_cpus=2, quiet=True)
    dds.deseq2()
    ds = DeseqStats(dds, contrast=["class", "Tumor", "Normal"], cooks_filter=False, independent_filter=False,
                    quiet=True, n_cpus=2)
    ds.summary()
    r = ds.results_df
    r["lo"] = r.log2FoldChange - 1.959963985 * r.lfcSE
    r["hi"] = r.log2FoldChange + 1.959963985 * r.lfcSE
    return r, int(keep.sum())


def logcp(cols, gl):
    tot = G.total_umi.to_numpy()[cols].astype(float)
    X = M.reindex(gl).iloc[:, cols].to_numpy(float)
    return np.log1p(X / tot * 1e4)


def score(cols, gl):
    E = logcp(cols, gl)
    mu = E.mean(axis=1, keepdims=True)
    sd = E.std(axis=1, ddof=1, keepdims=True)
    Z = np.where(sd > 0, (E - mu) / np.where(sd > 0, sd, 1), 0.0)
    return Z.mean(axis=0)


def hl_exact(d):
    d = d[np.abs(d) > 1e-8]
    n = len(d)
    w = np.sort([(d[i] + d[j]) / 2 for i in range(n) for j in range(i, n)])
    pmf = np.array([1.0])
    for r in range(1, n + 1):
        new = np.zeros(len(pmf) + r); new[:len(pmf)] += pmf; new[r:] += pmf; pmf = new
    cdf = np.cumsum(pmf / pmf.sum())
    k, lev = 1, 1 - 2 * cdf[0]
    for kk in range(1, len(w) // 2 + 1):
        l = 1 - 2 * cdf[kk - 1]
        if l >= 0.95:
            k, lev = kk, l
        else:
            break
    p = ss.wilcoxon(d, method="exact").pvalue
    return float(np.median(w)), w[k - 1], w[len(w) - k], lev, float(p)


def bh(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p)
    q = p[o] * m / np.arange(1, m + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(m); out[o] = np.minimum(q, 1); return out


def simes(p):
    p = np.sort(np.asarray(p, float)); k = len(p)
    return float(np.min(k * p / np.arange(1, k + 1)))


def run_target(tid, level, pop, gset, n_up_req=None, comp_for_stress=None):
    cp = complete(level, pop)
    print(f"\n==================== {tid}: {level} = {pop}")
    print(cp[["pair", "t", "n", "ct", "cn", "complete"]].to_string(index=False))
    ok = cp[cp.complete]
    cols = list(ok.it) + list(ok.inn)
    md = pd.DataFrame({"patient": list(ok.pair) * 2, "class": ["Tumor"] * len(ok) + ["Normal"] * len(ok)},
                      index=[f"c{i}" for i in range(len(cols))])
    md["class"] = pd.Categorical(md["class"], categories=["Normal", "Tumor"])
    r, ng = deseq(cols, md, "~ patient + class")
    print(f"complete pairs = {len(ok)}; genes after low-count filter = {ng}")
    sub = r.reindex(gset)
    sub["p_use"] = sub.pvalue.fillna(1.0)
    sub["q_set"] = bh(sub.p_use)
    print(sub[["baseMean", "log2FoldChange", "lfcSE", "pvalue", "lo", "hi", "q_set"]].to_string(float_format=lambda v: f"{v:.4g}"))
    # stress model
    stress_cols = [pos(s, "Cell_type", comp_for_stress) for s in list(ok.t) + list(ok.n)]
    st = score(stress_cols, list(cfg["gene_sets"]["DISSOC_STRESS"]))
    md2 = md.copy(); md2["stress"] = st - st.mean()
    r2, ng2 = deseq(cols, md2, "~ patient + stress + class")
    sub2 = r2.reindex(gset)
    sub2["p_use"] = sub2.pvalue.fillna(1.0); sub2["q_set"] = bh(sub2.p_use)
    print(f"stress-adjusted (~ patient + stress + class), genes = {ng2}:")
    print(sub2[["log2FoldChange", "lfcSE", "pvalue", "q_set"]].to_string(float_format=lambda v: f"{v:.4g}"))
    return dict(cp=cp, ok=ok, cols=cols, md=md, res=r, sub=sub, sub2=sub2, stress=st)


# ---------------- R5b ----------------
R5 = run_target("R5b", "Cell_type", "Myeloids", ["SPP1"], comp_for_stress="Myeloids")
s = R5["sub"].loc["SPP1"]; s2 = R5["sub2"].loc["SPP1"]
print(f"\nR5b family p (SPP1 Wald p) = {s.pvalue:.6g}; log2FC = {s.log2FoldChange:.6f} [{s.lo:.4f}, {s.hi:.4f}]; "
      f"stress-adjusted log2FC = {s2.log2FoldChange:.6f} (p {s2.pvalue:.3g})")

# SPP1 plausibility
ok = R5["ok"]
spp = M.loc["SPP1"].to_numpy()
tot = G.total_umi.to_numpy()
print("\n--- SPP1 per pair in all-myeloid pseudobulks (raw UMI, CP10K)")
rows = []
for _, r in ok.iterrows():
    rows.append(dict(pair=r.pair, cells_T=r.ct, cells_N=r.cn, SPP1_T=spp[r.it], SPP1_N=spp[r.inn],
                     cp10k_T=spp[r.it] / tot[r.it] * 1e4, cp10k_N=spp[r.inn] / tot[r.inn] * 1e4,
                     log2_ratio_cp10k_ps=np.log2((spp[r.it] / tot[r.it] * 1e4 + 0.1) / (spp[r.inn] / tot[r.inn] * 1e4 + 0.1))))
SP = pd.DataFrame(rows)
print(SP.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
print(f"normals with SPP1 = 0 UMI: {(SP.SPP1_N == 0).sum()} of {len(SP)}; normals with <= 5 UMI: {(SP.SPP1_N <= 5).sum()}")
print(f"pairs with tumour CP10K > normal CP10K: {(SP.cp10k_T > SP.cp10k_N).sum()} of {len(SP)}; "
      f"exact sign-test p two-sided = {ss.binomtest(int((SP.cp10k_T > SP.cp10k_N).sum()), len(SP)).pvalue:.4g}")
print(f"median per-pair log2 CP10K ratio (pseudocount 0.1 CP10K) = {SP.log2_ratio_cp10k_ps.median():.3f}")

print("\n--- leave-one-pair-out SPP1 log2FC (main model)")
lo_rows = []
for drop in ok.pair:
    keep = ok[ok.pair != drop]
    cols = list(keep.it) + list(keep.inn)
    md = pd.DataFrame({"patient": list(keep.pair) * 2, "class": ["Tumor"] * len(keep) + ["Normal"] * len(keep)},
                      index=[f"c{i}" for i in range(len(cols))])
    md["class"] = pd.Categorical(md["class"], categories=["Normal", "Tumor"])
    r, _ = deseq(cols, md, "~ patient + class")
    lo_rows.append(dict(dropped=drop, log2FC=r.loc["SPP1", "log2FoldChange"], lfcSE=r.loc["SPP1", "lfcSE"], p=r.loc["SPP1", "pvalue"]))
print(pd.DataFrame(lo_rows).to_string(index=False, float_format=lambda v: f"{v:.4g}"))

print("\n--- SPP1+-excluded myeloid pseudobulk (Cell_type Myeloids minus the Cell_subtype SPP1+ column of the same sample)")
cols_x, cells_x = [], []
# block order: all tumour members first, then all normal members (same order as `ok`)
for samp, ic in [(r.t, r.it) for _, r in ok.iterrows()] + [(r.n, r.inn) for _, r in ok.iterrows()]:
    if True:
        sel = np.where((G["sample"] == samp) & (G.level == "Cell_subtype") & (G.parent_cell_type == "Myeloids")
                       & (G.population == "SPP1+"))[0]
        cols_x.append((ic, int(sel[0]) if len(sel) else None))
        cells_x.append(G.n_cells[ic] - (G.n_cells[sel[0]] if len(sel) else 0))
Cx = np.column_stack([M.iloc[:, a].to_numpy() - (M.iloc[:, b].to_numpy() if b is not None else 0) for a, b in cols_x])
assert (Cx >= 0).all()
n = len(ok)
print("cells after removing SPP1+ (T then N):", cells_x)
ok_x = [i for i in range(n) if cells_x[i] >= 20 and cells_x[i + n] >= 20]
print(f"pairs with >= 20 non-SPP1+ myeloid cells in both members: {len(ok_x)} of {n}")
from pydeseq2.dds import DeseqDataSet
from pydeseq2.ds import DeseqStats
idx = ok_x + [i + n for i in ok_x]
C = pd.DataFrame(Cx[:, idx], index=genes, columns=[f"x{i}" for i in range(len(idx))])
C = C.loc[(C >= 10).sum(axis=1) >= 5]
md = pd.DataFrame({"patient": [ok.pair.iloc[i] for i in ok_x] * 2,
                   "class": ["Tumor"] * len(ok_x) + ["Normal"] * len(ok_x)}, index=C.columns)
md["class"] = pd.Categorical(md["class"], categories=["Normal", "Tumor"])
dds = DeseqDataSet(counts=C.T, metadata=md, design="~ patient + class", refit_cooks=False, n_cpus=2, quiet=True)
dds.deseq2()
ds = DeseqStats(dds, contrast=["class", "Tumor", "Normal"], cooks_filter=False, independent_filter=False, quiet=True, n_cpus=2)
ds.summary()
rx = ds.results_df.loc["SPP1"]
print(f"SPP1+-excluded: SPP1 log2FC = {rx.log2FoldChange:.4f} (SE {rx.lfcSE:.4f}, p {rx.pvalue:.3g}); "
      f"SPP1 UMI T: {list(Cx[genes.get_loc('SPP1'), ok_x])}, N: {list(Cx[genes.get_loc('SPP1'), [i + n for i in ok_x]])}")

# ---------------- R3 ----------------
CAF = list(cfg["gene_sets"]["CAF_ACTIVATION"])
R3 = run_target("R3", "Cell_type", "Stromal cells", CAF, comp_for_stress="Stromal cells")
sub = R3["sub"]
n_up = int(((sub.q_set < 0.05) & (sub.log2FoldChange > 0)).sum())
n_dn = int(((sub.q_set < 0.05) & (sub.log2FoldChange < 0)).sum())
print(f"\nR3 set rule: {n_up} of 5 up at within-set q < 0.05, {n_dn} down -> met = {n_up >= 3 and n_dn == 0}")
print(f"R3 family p (Simes over k = 5 within-set Wald p) = {simes(sub.p_use):.6g}")
s2 = R3["sub2"]
n_up2 = int(((s2.q_set < 0.05) & (s2.log2FoldChange > 0)).sum()); n_dn2 = int(((s2.q_set < 0.05) & (s2.log2FoldChange < 0)).sum())
print(f"R3 stress-adjusted: {n_up2} up, {n_dn2} down; mean adjusted log2FC = {s2.log2FoldChange.mean():.4f} -> "
      f"stress rule met = {n_up2 >= 3 and n_dn2 == 0 and s2.log2FoldChange.mean() > 0}")
ok3 = R3["ok"]
sc = score(R3["cols"], CAF)
d = sc[:len(ok3)] - sc[len(ok3):]
hl, lo, hi, lev, p = hl_exact(d)
print(f"R3 CAF score paired HL = {hl:.6f} [{lo:.6f}, {hi:.6f}] level {lev:.6f}; exact signed-rank p = {p:.6g}; "
      f"pairs positive = {(d > 0).sum()} of {len(d)}")

# ---------------- comparison ----------------
T = pd.read_csv(ROOT / "results/tables/aim1_expression_per_gene.tsv", sep="\t")
X = pd.read_csv(ROOT / "results/tables/aim1_expression_targets.tsv", sep="\t")
print("\n=== comparison with aim1_expression_per_gene.tsv / aim1_expression_targets.tsv")
bad = 0
for tid, ver, R in (("R5b", "all_myeloid", R5), ("R3", "all_stromal", R3)):
    for model, sub in (("main", R["sub"]), ("stress_adjusted", R["sub2"])):
        t = T[(T.target_id == tid) & (T.version == ver) & (T.model == model)].set_index("gene")
        for g in sub.index:
            for a, b in (("log2FoldChange", "log2FC"), ("pvalue", "pvalue"), ("lfcSE", "lfcSE")):
                x, y = float(sub.loc[g, a]), float(t.loc[g, b])
                ok_ = abs(x - y) <= 1e-4 * max(abs(y), 1e-300) or abs(x - y) < 1e-8
                bad += (not ok_)
                print(f"{tid} {model:15s} {g:7s} {b:7s} mine={x:.6g} table={y:.6g} {'OK' if ok_ else 'DIFF'}")
xr = X[(X.target_id == "R3") & (X.version == "all_stromal")].iloc[0]
print(f"R3 HL table {xr.effect:.6f} [{xr.ci_low:.6f}, {xr.ci_high:.6f}] p_family {xr.p_family:.6g}; mine {hl:.6f} [{lo:.6f}, {hi:.6f}] "
      f"simes {simes(R3['sub'].p_use):.6g}")
print(f"DIFFS: {bad}")
