#!/usr/bin/env python
"""C6 STOP assessment - descriptive scoring of the two sub-20-cell epithelial pairs (SMC05, SMC08).

CONTROL QUANTITY ONLY. Reads, from the SMC pseudobulk objects, exactly: the `Cell_type` = `Epithelial cells`
groups of the 20 matched SMC samples and the 7 COLONOCYTE_TERMINAL genes. Nothing else is printed or used
(the group table is filtered in memory before anything is shown). Never a gate input; nothing here changes C6.

Outputs:
  A. per-gene log1p-CP10K, per sample (20 matched samples)
  B. frozen-scale score: z mu/sd from the 8 ELIGIBLE pairs (as analysis/lib/controls_bio.c6_colonocyte);
     SMC05/SMC08 projected onto that scale -> their tumour-minus-normal difference
  C. alternative scale: z over all 10 pairs (descriptive)
  D. exact sign test / signed-rank p for 8/8 and for the descriptive 10-pair set; sign test for the per-gene
     direction (how many of 7 genes lower in tumour, per pair)
Run: python qc/stats-audit/c6_stop_descriptive.py > qc/stats-audit/c6_stop_descriptive.log
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as ss

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))
from lib.aim import cp10k, load_cfg, load_groups, load_pseudobulk_genes, resolve_gene_set  # noqa: E402

cfg = load_cfg(1)
genes = resolve_gene_set(cfg, "COLONOCYTE_TERMINAL")
groups = load_groups("SMC")
epi = groups[(groups.level == "Cell_type") & (groups.parent_cell_type == "Epithelial cells")].copy()
pairs = [(f"SMC{i:02d}-T", f"SMC{i:02d}-N") for i in range(1, 11)]
samples = [s for p in pairs for s in p]
epi = epi[epi["sample"].isin(samples)].set_index("sample")
missing = [s for s in samples if s not in epi.index]
print("Epithelial pseudobulks found for", len(samples) - len(missing), "of 20 matched samples; missing:", missing)
ids = [str(epi.loc[s, "group_id"]) for s in samples if s in epi.index]
raw = load_pseudobulk_genes("SMC", genes, group_ids=ids)
expr = cp10k(raw, groups, log1p=True)
expr.columns = [s for s in samples if s in epi.index]

print("\nA. log1p-CP10K of COLONOCYTE_TERMINAL genes (rows) per sample; n_cells and total UMI below")
pd.set_option("display.width", 250)
print(expr.round(2).to_string())
print(pd.DataFrame({"n_cells": epi.loc[expr.columns, "n_cells"].astype(int),
                    "total_umi": epi.loc[expr.columns, "total_umi"].astype(int)}).T.to_string())

elig = [p for p in pairs if p[0] not in ("SMC05-T",) and p[1] not in ("SMC08-N",)]
excl = [p for p in pairs if p not in elig]


def scores(scope_pairs):
    cols = [s for p in scope_pairs for s in p]
    e = expr[cols]
    mu = e.mean(axis=1)
    sd = e.std(axis=1, ddof=1)
    z = expr.sub(mu, axis=0).div(sd.where(sd > 0), axis=0).fillna(0.0)
    return z.mean(axis=0)


for label, scope in (("B. frozen scale (z over the 8 eligible pairs, as the C6 code)", elig),
                     ("C. descriptive scale (z over all 10 pairs)", pairs)):
    sc = scores(scope)
    print(f"\n{label}")
    d = {}
    for t, n in pairs:
        d[t[:5]] = sc[t] - sc[n]
        flag = "" if (t, n) in elig else "  <- sub-20-cell member, NOT eligible (descriptive only)"
        print(f"  {t[:5]}: tumour {sc[t]:+.3f}  normal {sc[n]:+.3f}  diff {d[t[:5]]:+.3f}{flag}")
    if label.startswith("B"):
        d8 = np.array([d[p[0][:5]] for p in elig])
        print(f"  check vs results/tables/c6_colonocyte_SMC.tsv: min {d8.min():+.3f}, max {d8.max():+.3f}")
    allneg = sum(v < 0 for v in d.values())
    print(f"  pairs with tumour < normal: {allneg} of 10")

print("\nD. exact tests")
for k, n in ((8, 8), (10, 10), (9, 10)):
    print(f"  sign test {k}/{n} down: two-sided p = {ss.binomtest(k, n, 0.5).pvalue:.5f}; "
          f"one-sided p = {ss.binomtest(k, n, 0.5, alternative='greater').pvalue:.5f}")
print("  per pair, number of the 7 genes lower in tumour (log1p-CP10K):")
for t, n in pairs:
    lower = int((expr[t] < expr[n]).sum())
    print(f"    {t[:5]}: {lower} of 7{'' if (t, n) in elig else '  (sub-20-cell member)'}")
