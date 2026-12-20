"""Plan amendment 1 - verification for control C8 (pair identity) and the 20-cell-minimum reading.

Reads only small tables of sex-gene counts and cell counts (no expression matrix, no other gene):
  results/tables/c8_sample_detection.tsv, results/tables/c8_pair_identity.tsv, data/processed/sample_sheet.tsv
Writes nothing except stdout (redirect to qc/stats-audit/plan_amend1_c8.log).

Run from the project root:  python -I qc/stats-audit/plan_amend1_c8.py > qc/stats-audit/plan_amend1_c8.log
"""
import itertools
import numpy as np
import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)

# Proposed rule (amendment 1)
X_MIN = 0.3      # XIST CP10K floor for a female call
Y_MIN = 0.03     # summed RPS4Y1 + DDX3Y CP10K floor for a male call
K = 10           # dominance margin (fold)


def call(x, y, x_min=X_MIN, y_min=Y_MIN, k=K):
    if x >= x_min and x >= k * y:
        return "F"
    if y >= y_min and y >= k * x:
        return "M"
    return "NC"


det = pd.read_csv("results/tables/c8_sample_detection.tsv", sep="\t")
pairs = pd.read_csv("results/tables/c8_pair_identity.tsv", sep="\t")
sheet = pd.read_csv("data/processed/sample_sheet.tsv", sep="\t", dtype={"sample": str, "patient": str})

det["Y_cp10k"] = det["RPS4Y1_cp10k"] + det["DDX3Y_cp10k"]
det["Y_umi"] = det["RPS4Y1_umi"] + det["DDX3Y_umi"]
det["ratio_X_over_Y"] = det["XIST_cp10k"] / det["Y_cp10k"].replace(0, np.nan)
det["sex_call"] = [call(x, y) for x, y in zip(det.XIST_cp10k, det.Y_cp10k)]
paired = set(pairs.sample_a) | set(pairs.sample_b)
det["in_declared_pair"] = det["sample"].isin(paired)

print("=== Per-sample values and calls (X = XIST CP10K, Y = RPS4Y1 + DDX3Y CP10K) ===")
print(det[["cohort", "sample", "total_umi", "XIST_umi", "XIST_cp10k", "Y_umi", "Y_cp10k",
           "ratio_X_over_Y", "in_declared_pair", "sex_call"]].to_string(index=False))

print("\n=== Patient consistency: one call per patient across all of its samples? ===")
det["patient"] = det["sample"].str.replace(r"-[TNB]$", "", regex=True)
pc = det.groupby("patient")["sex_call"].agg(lambda s: ",".join(sorted(set(s))))
print(pc.to_string())

print("\n=== Modes (declared-pair samples split by 1-UMI-independent dominant gene) ===")
fem = det[det.XIST_cp10k > det.Y_cp10k]
mal = det[det.Y_cp10k > det.XIST_cp10k]
fp, mp = fem[fem.in_declared_pair], mal[mal.in_declared_pair]
print(f"XIST-dominant samples: n={len(fem)} (in pairs {len(fp)}); XIST CP10K range {fem.XIST_cp10k.min():.4g}-{fem.XIST_cp10k.max():.4g}; "
      f"Y CP10K max {fem.Y_cp10k.max():.4g} (Y UMI max {fem.Y_umi.max()}); min X/Y ratio (Y>0) {fem.ratio_X_over_Y.min():.4g}")
print(f"Y-dominant samples: n={len(mal)} (in pairs {len(mp)}); Y CP10K range all {mal.Y_cp10k.min():.4g}-{mal.Y_cp10k.max():.4g}; "
      f"in pairs {mp.Y_cp10k.min():.4g}-{mp.Y_cp10k.max():.4g}; XIST CP10K max {mal.XIST_cp10k.max():.4g} (UMI max {mal.XIST_umi.max()}); "
      f"min Y/X ratio (X>0) {(mal.Y_cp10k / mal.XIST_cp10k.replace(0, np.nan)).min():.4g}")
stray = pd.concat([fem.Y_umi, mal.XIST_umi])
print(f"Stray UMI of the minority gene: {int((stray > 0).sum())} samples with >0, range {int(stray[stray > 0].min())}-{int(stray.max())}")

print("\n=== Gaps between thresholds and the modes (fold) ===")
print(f"X_MIN={X_MIN}: lowest XIST-high {fem.XIST_cp10k.min():.4g} is {fem.XIST_cp10k.min() / X_MIN:.2f}x above; "
      f"highest XIST in Y-dominant {mal.XIST_cp10k.max():.4g} is {X_MIN / mal.XIST_cp10k.max():.2f}x below")
print(f"Y_MIN={Y_MIN}: lowest Y-high in pairs {mp.Y_cp10k.min():.4g} is {mp.Y_cp10k.min() / Y_MIN:.1f}x above; "
      f"lowest Y-high overall {mal.Y_cp10k.min():.4g} is {mal.Y_cp10k.min() / Y_MIN:.2f}x above; "
      f"highest Y in XIST-dominant {fem.Y_cp10k.max():.4g} is {Y_MIN / fem.Y_cp10k.max():.1f}x below")
fr = fem.ratio_X_over_Y.min()
mr = (mal.Y_cp10k / mal.XIST_cp10k.replace(0, np.nan)).min()
print(f"K={K}: min female X/Y {fr:.4g} ({fr / K:.1f}x above K); min male Y/X {mr:.4g} ({mr / K:.2f}x above K)")

print("\n=== Pair table under the proposed rule ===")
c = det.set_index("sample")["sex_call"]
pairs["call_a"] = pairs.sample_a.map(c)
pairs["call_b"] = pairs.sample_b.map(c)
pairs["discordant_new"] = ((pairs.call_a == "F") & (pairs.call_b == "M")) | ((pairs.call_a == "M") & (pairs.call_b == "F"))
pairs["unverifiable_new"] = (pairs.call_a == "NC") | (pairs.call_b == "NC")
print(pairs[["pair_id", "pair_type", "sample_a", "sample_b", "discordant", "call_a", "call_b",
             "discordant_new", "unverifiable_new"]].rename(columns={"discordant": "discordant_1umi"}).to_string(index=False))
print(f"n_pairs={len(pairs)}  discordant_1umi={int(pairs.discordant.sum())}  "
      f"discordant_new={int(pairs.discordant_new.sum())}  unverifiable_new={int(pairs.unverifiable_new.sum())}")

print("\n=== Sensitivity of the pair result to every parameter (grid) ===")
grid_x = [0.11, 0.2, 0.3, 0.5, 0.6]
grid_y = [0.0013, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 2.4]
grid_k = [1, 2, 5, 10, 20, 39]
res = []
for xm, ym, k in itertools.product(grid_x, grid_y, grid_k):
    cc = {s: call(x, y, xm, ym, k) for s, x, y in zip(det["sample"], det.XIST_cp10k, det.Y_cp10k)}
    a, b = pairs.sample_a.map(cc), pairs.sample_b.map(cc)
    disc = int((((a == "F") & (b == "M")) | ((a == "M") & (b == "F"))).sum())
    unv = int(((a == "NC") | (b == "NC")).sum())
    res.append((xm, ym, k, disc, unv))
r = pd.DataFrame(res, columns=["x_min", "y_min", "k", "n_discordant", "n_unverifiable"])
print(f"{len(r)} parameter combinations; n_discordant max = {r.n_discordant.max()}; "
      f"combinations with any unverifiable pair = {(r.n_unverifiable > 0).sum()}")
print(r[r.n_unverifiable > 0].to_string(index=False) if (r.n_unverifiable > 0).any() else "(none)")
# what k would be needed for a cross-sex miscall
print(f"A female paired sample would be called M only if k <= {(fem.Y_cp10k / fem.XIST_cp10k).max():.2g}; "
      f"a male paired sample would be called F only if k <= {(mp.XIST_cp10k / mp.Y_cp10k).max():.2g}")

print("\n=== Power of C8 to detect a mis-pairing (cross-patient swaps within cohort and pair type) ===")
for (coh, pt), g in pairs.groupby([pairs.sample_a.str[:3], "pair_type"]):
    A, B = list(g.sample_a), list(g.sample_b)
    tot = det_ = 0
    for i, j in itertools.product(range(len(A)), range(len(B))):
        if i == j:
            continue
        tot += 1
        ca, cb = c[A[i]], c[B[j]]
        det_ += int({ca, cb} == {"F", "M"})
    print(f"{coh} {pt}: {det_}/{tot} wrong pairings ({det_ / tot:.0%}) would be flagged discordant")

print("\n=== Tumour-only samples (in no pair) ===")
print(det.loc[~det.in_declared_pair, ["sample", "XIST_cp10k", "Y_cp10k", "sex_call"]].to_string(index=False))

print("\n=== 20-cell minimum: usable parent cells vs all compartment cells ===")
for comp in ["Stromal_cells", "Myeloids", "T_cells", "Epithelial_cells"]:
    for thr in (20, 50):
        all_ok = sheet[f"n_ct_{comp}"] >= thr
        use_ok = sheet[f"n_parent_usable_{comp}"] >= thr
        diff = sheet.loc[all_ok != use_ok, ["sample", f"n_ct_{comp}", f"n_parent_usable_{comp}"]]
        print(f"{comp} >= {thr}: samples whose status differs = {len(diff)}"
              + ("" if diff.empty else "\n" + diff.to_string(index=False)))
