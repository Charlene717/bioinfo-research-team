#!/usr/bin/env python
"""Plan amendment 2 - illustrative synthetic check of the C2 "should be absent" rank rule.

SYNTHETIC ONLY. No project expression value is read. Compartment cell numbers are the SMC / KUL3
Cell_type totals already published in docs/study-plan.md §5.1 / results/tables/c1_label_counts.tsv
(annotation counts, seen before G1). Everything else (UMI depth per compartment, marker CP10K, doublet
rate, ambient fraction) is drawn from broad, deliberately vague priors.

Model per compartment X (pooled pseudobulk, as analysis/lib/controls_bio.c2_marker_sanity computes it):
  CP10K_X(g) = (1 - a_X - d_X) * true_X(g) + a_X * soup(g) + sum_Y d_XY * mix_XY(g)
  soup(g)    = UMI-weighted mean of true_Y(g) over compartments (ambient profile)
  a_X        = a0 * (3000 / umi_X)      (low-UMI cells carry a larger ambient share)
  d_XY       = d0 * share_Y / 2          (heterotypic doublets labelled X, half of the X-Y doublets)
  mix_XY(g)  = (umi_X true_X + umi_Y true_Y) / (umi_X + umi_Y)
For each "should be absent" pair (compartment, marker) we record the compartment's rank among the six
compartments (literal rule: pass iff rank >= 3) and its fold separation from the top compartment
(proposed completion: pass iff rank >= 3 OR CP10K <= top / 10).
A deliberately MISLABELLED scenario (30 % / 15 % of the compartment's UMI really from the marker's
lineage) checks that the completed rule still fails a genuinely contaminated label.

Run: python qc/stats-audit/plan_amend2_c2_fragility.py > qc/stats-audit/plan_amend2_c2_fragility.log
"""
import numpy as np

SEED = 20240101
N_SIM = 4000
COMP = ["Epithelial cells", "Stromal cells", "Myeloids", "T cells", "B cells", "Mast cells"]
CELLS = {"SMC": [18539, 5933, 6769, 23115, 9146, 187], "KUL3": [6168, 7650, 2676, 5770, 4902, 248]}
GENES = ["EPCAM", "COL1A1", "LYZ", "CD3D", "MS4A1", "PTPRC"]
SHOULD_BE_ABSENT = {"T cells": ["LYZ", "EPCAM", "MS4A1"], "Myeloids": ["CD3D", "EPCAM", "MS4A1"],
                    "Stromal cells": ["EPCAM", "PTPRC"], "Epithelial cells": ["PTPRC", "COL1A1"]}


def draw_truth(rng):
    """true CP10K per compartment x gene (rows COMP, cols GENES); vague priors, log-uniform."""
    lu = lambda lo, hi: float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
    t = np.zeros((6, 6))
    # EPCAM, COL1A1, LYZ, CD3D, MS4A1, PTPRC
    t[0] = [lu(15, 60), lu(0.01, 0.2), lu(1, 60), 0, 0, 0]                  # epithelium (LYZ: Paneth/colonocyte)
    t[1] = [0, lu(80, 400), lu(0.01, 0.5), 0, 0, lu(0.01, 0.3)]               # stromal (fibroblast share diluted)
    t[2] = [0, lu(0.05, 1), lu(300, 1500), lu(0.05, 1), 0, lu(15, 50)]       # myeloid
    t[3] = [0, 0, lu(0.05, 1), lu(40, 150), lu(0.01, 0.2), lu(20, 60)]       # T/NK
    t[4] = [0, 0, lu(0.1, 2), lu(0.05, 0.5), lu(3, 30), lu(10, 40)]          # B + plasma (MS4A1 diluted by plasma)
    t[5] = [0, 0, lu(0.5, 10), lu(0.05, 0.5), 0, lu(10, 40)]                 # mast
    return t


def pooled_cp10k(rng, cells, truth, a0, d0, mislabel=None):
    umi = np.array([rng.uniform(4000, 9000), rng.uniform(3000, 7000), rng.uniform(3000, 8000),
                    rng.uniform(1500, 3500), rng.uniform(3000, 9000), rng.uniform(2000, 6000)])
    w = np.asarray(cells, float) * umi
    soup = (w[:, None] * truth).sum(0) / w.sum()
    share = np.asarray(cells, float) / np.sum(cells)
    out = np.zeros_like(truth)
    for x in range(6):
        a = min(0.5, a0 * 3000.0 / umi[x])
        d = d0 * share / 2.0
        d[x] = 0.0
        mix = (umi[x] * truth[x][None, :] + umi[:, None] * truth) / (umi[x] + umi[:, None])
        out[x] = (1 - a - d.sum()) * truth[x] + a * soup + (d[:, None] * mix).sum(0)
    if mislabel is not None:                         # (compartment x, source y, UMI fraction f)
        x, y, f = mislabel
        out[x] = (1 - f) * out[x] + f * truth[y]
    return out


def rank_of(col, x):
    """1 + number of compartments strictly higher (ties favourable) - the code's method='min'."""
    return 1 + int(np.sum(col > col[x]))


def main():
    rng = np.random.default_rng(SEED)
    print(__doc__.split("Run:")[0])
    for cohort, cells in CELLS.items():
        print(f"=== {cohort}: compartments {dict(zip(COMP, cells))}")
        res = {(c, g): {"lit": 0, "fold": [], "comp": 0} for c, gs in SHOULD_BE_ABSENT.items() for g in gs}
        any_lit_fail = {c: 0 for c in SHOULD_BE_ABSENT}
        for _ in range(N_SIM):
            truth = draw_truth(rng)
            a0 = rng.uniform(0.01, 0.10)
            d0 = rng.uniform(0.02, 0.10)
            cp = pooled_cp10k(rng, cells, truth, a0, d0)
            failed_here = set()
            for c, gs in SHOULD_BE_ABSENT.items():
                x = COMP.index(c)
                for g in gs:
                    col = cp[:, GENES.index(g)]
                    r = rank_of(col, x)
                    fold = col.max() / col[x] if col[x] > 0 else np.inf
                    lit_pass = r >= 3
                    comp_pass = lit_pass or fold >= 10
                    res[(c, g)]["lit"] += int(not lit_pass)
                    res[(c, g)]["comp"] += int(not comp_pass)
                    res[(c, g)]["fold"].append(fold)
                    if not lit_pass:
                        failed_here.add(c)
            for c in failed_here:
                any_lit_fail[c] += 1
        print(f"{'compartment':18s} {'marker':7s} {'P(literal rank rule fails)':>27s} "
              f"{'P(completed rule fails)':>24s} {'median fold vs top':>19s} {'5th pct fold':>13s}")
        for (c, g), v in res.items():
            f = np.asarray(v["fold"])
            print(f"{c:18s} {g:7s} {v['lit'] / N_SIM:27.3f} {v['comp'] / N_SIM:24.3f} "
                  f"{np.median(f):19.1f} {np.quantile(f, 0.05):13.1f}")
        print("P(compartment fails C2 on its should-be-absent markers, literal rule): "
              + ", ".join(f"{c}: {n / N_SIM:.3f}" for c, n in any_lit_fail.items()))

        # power of the completed rule against genuine mislabelling
        print("Mislabelling scenarios (completed rule must FAIL):")
        for x_name, y_name, g in (("T cells", "B cells", "MS4A1"), ("T cells", "Myeloids", "LYZ"),
                                  ("Myeloids", "T cells", "CD3D"), ("Stromal cells", "Epithelial cells", "EPCAM"),
                                  ("Epithelial cells", "Stromal cells", "COL1A1")):
            for frac in (0.15, 0.30):
                n_fail = 0
                for _ in range(1000):
                    truth = draw_truth(rng)
                    cp = pooled_cp10k(rng, cells, truth, rng.uniform(0.01, 0.10), rng.uniform(0.02, 0.10),
                                      mislabel=(COMP.index(x_name), COMP.index(y_name), frac))
                    col = cp[:, GENES.index(g)]
                    x = COMP.index(x_name)
                    r = rank_of(col, x)
                    fold = col.max() / col[x]
                    n_fail += int(not (r >= 3 or fold >= 10))
                print(f"  {x_name} with {int(frac * 100)} % of UMI from {y_name}: completed rule fails in "
                      f"{n_fail / 1000:.3f} of runs (marker {g})")
        print()


if __name__ == "__main__":
    main()
