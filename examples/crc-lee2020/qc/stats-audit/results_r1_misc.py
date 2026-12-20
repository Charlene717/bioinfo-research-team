"""Results audit round 1 -- misc. independent checks.

(a) R10 / R11 Spearman rho and a two-sided permutation p (own RNG stream, B = 200,000) from
    cell_counts_by_sample.tsv (usable parent cells = compartment minus excluded labels; >= 20 in both
    compartments; sample >= 200 cells).
(b) R9 plausibility: CTLA4 vs FOXP3 / IL2RA (Treg genes) in the CD8+ T-cell pseudobulks of the complete pairs
    (is the CTLA4 gain in "CD8" pseudobulks accompanied by Treg-transcript carry-over?).
Run: <python> -I qc/stats-audit/results_r1_misc.py > qc/stats-audit/results_r1_misc.log
"""
import gzip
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
cc = cc[cc.cohort == "SMC"]
tum = sh[(sh.cohort == "SMC") & (sh["class"] == "Tumor")]["sample"].tolist()
tot = cc.groupby("sample").n_cells.sum()


def frac(sample, num, parent):
    s = cc[(cc["sample"] == sample) & (cc.cell_type == parent)]
    N = s[~s.cell_subtype.isin(EXCL)].n_cells.sum()
    k = s[s.cell_subtype.isin(num)].n_cells.sum()
    return k, N


rng = np.random.default_rng(12345)
for tid, (a, b) in {"R10": ((["Myofibroblasts"], "Stromal cells"), (["Regulatory T cells"], "T cells")),
                    "R11": ((["SPP1+", "SPP1+A", "SPP1+B"], "Myeloids"), (["Myofibroblasts"], "Stromal cells"))}.items():
    xs, ys, used, dropped = [], [], [], []
    for s in tum:
        ka, Na = frac(s, *a); kb, Nb = frac(s, *b)
        if tot[s] >= 200 and Na >= 20 and Nb >= 20:
            xs.append(ka / Na); ys.append(kb / Nb); used.append(s)
        else:
            dropped.append(f"{s}(N_a={Na},N_b={Nb},tot={tot[s]})")
    x, y = np.array(xs), np.array(ys)
    rho = ss.spearmanr(x, y).statistic
    B = 200000
    rx, ry = ss.rankdata(x), ss.rankdata(y)
    perm = np.array([np.corrcoef(rx, rng.permutation(ry))[0, 1] for _ in range(B)])
    b_ = int((np.abs(perm) >= abs(rho) - 1e-12).sum())
    print(f"{tid}: n_used = {len(used)} of {len(tum)}; dropped {dropped}")
    print(f"     rho = {rho:.6f}; permutation p (B = {B}) = {(b_ + 1) / (B + 1):.5f}; "
          f"|rho| needed for two-sided p < 0.05 at n = {len(used)} ~ {np.quantile(np.abs(perm), 0.95):.3f}")

# ---- (b) CTLA4 / FOXP3 in CD8+ T-cell pseudobulks ----
G = pd.read_csv(ROOT / "results/tables/pseudobulk_groups_SMC.tsv", sep="\t", keep_default_na=False, na_values=["NA"])
want = {"CTLA4", "FOXP3", "IL2RA", "IKZF2", "CD8A", "PDCD1", "TIGIT"}
rows = {}
with gzip.open(ROOT / "results/objects/pseudobulk_counts_SMC.tsv.gz", "rt") as fh:
    fh.readline()
    for line in fh:
        g, rest = line.split("\t", 1)
        if g in want:
            rows[g] = np.array(rest.rstrip("\n").split("\t"), dtype=float)
        if len(rows) == len(want):
            break
pairs = sh[(sh.cohort == "SMC") & sh.matched_pair_id.notna() & (sh.matched_pair_id.astype(str) != "")]
out = []
for pid, g in pairs.groupby("matched_pair_id"):
    t = g[g["class"] == "Tumor"]["sample"].iloc[0]; n = g[g["class"] == "Normal"]["sample"].iloc[0]
    for samp, role in ((t, "T"), (n, "N")):
        i = np.where((G["sample"] == samp) & (G.level == "Cell_subtype") & (G.population == "CD8+ T cells"))[0]
        j = np.where((G["sample"] == samp) & (G.level == "Cell_subtype") & (G.population == "Regulatory T cells"))[0]
        if len(i) == 0:
            continue
        i = int(i[0]); T = G.total_umi[i]
        rec = {"pair": pid, "role": role, "cd8_cells": int(G.n_cells[i])}
        for gg in sorted(want):
            rec[f"{gg}_cp10k"] = rows[gg][i] / T * 1e4
        if len(j):
            j = int(j[0]); rec["treg_CTLA4_cp10k"] = rows["CTLA4"][j] / G.total_umi[j] * 1e4
            rec["treg_FOXP3_cp10k"] = rows["FOXP3"][j] / G.total_umi[j] * 1e4
        out.append(rec)
D = pd.DataFrame(out)
pd.set_option("display.width", 250)
print("\nCD8+ T-cell pseudobulks (CP10K) with the same sample's Treg pseudobulk CTLA4/FOXP3 for scale:")
print(D.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
w = D.pivot(index="pair", columns="role", values=["CTLA4_cp10k", "FOXP3_cp10k"])
print("\nmedian tumour/normal CD8 CP10K: CTLA4 T {:.3f} N {:.3f}; FOXP3 T {:.3f} N {:.3f}".format(
    w["CTLA4_cp10k"]["T"].median(), w["CTLA4_cp10k"]["N"].median(), w["FOXP3_cp10k"]["T"].median(), w["FOXP3_cp10k"]["N"].median()))
r = D[D.role == "T"]
print("tumour CD8: ratio FOXP3/CTLA4 in CD8 vs in Treg of the same sample (carry-over would give similar ratios):")
print((r["FOXP3_cp10k"] / r["CTLA4_cp10k"]).round(3).tolist(), "vs", (r["treg_FOXP3_cp10k"] / r["treg_CTLA4_cp10k"]).round(3).tolist())
