#!/usr/bin/env python
"""Figure 5 - Aim 3, exploratory (hypothesis only), post-data deviation analysis A3.

Run from the project root:  python figures/scripts/fig5_aim3_hypotheses.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd
import _common as C

W, H = 180, 240
a3 = C.load("aim3_exploratory_3a_associations",
            ["pair", "n_used", "rho_unadjusted", "rho_ci_low", "rho_ci_high", "partial_rho_adjusted",
             "partial_ci_low", "partial_ci_high", "kul3_core_sign"],
            numeric=["n_used", "rho_unadjusted", "rho_ci_low", "rho_ci_high", "partial_rho_adjusted",
                     "partial_ci_low", "partial_ci_high", "kul3_core_sign"])
b3 = C.load("aim3_exploratory_3b_per_patient",
            ["patient", "class", "population", "k", "N", "logit_fraction", "eligible"],
            numeric=["k", "N", "logit_fraction"], boolean=["eligible"])
tr = C.load("aim3_exploratory_3b_trend", ["population", "n_triples", "n_monotone_increasing", "n_border_above_core"],
            numeric=["n_triples", "n_monotone_increasing", "n_border_above_core"])
bt = C.load("aim3_exploratory_3b_border_tumour_content",
            ["sample", "patient", "class", "frac_epithelial", "frac_cells_with_CMS_subtype", "colonocyte_terminal_score"],
            numeric=["frac_epithelial", "frac_cells_with_CMS_subtype", "colonocyte_terminal_score"])
rc = C.load("aim3_exploratory_3d_r1_recomputed",
            ["resolution", "patient", "class", "logit_fraction_rederived", "passes_min200", "N_stromal_cells"],
            numeric=["resolution", "logit_fraction_rederived", "N_stromal_cells"], boolean=["passes_min200"])
lm = C.load("aim3_exploratory_3d_label_match", ["resolution", "matched_author_label", "purity_of_match", "n_cells"],
            numeric=["resolution", "purity_of_match", "n_cells"])
pp = C.load("aim1_composition_per_patient", ["target_id", "analysis", "patient", "diff_logit", "logit_case", "logit_control", "included", "exclusion_reason"],
            numeric=["diff_logit", "logit_case", "logit_control"], boolean=["included"])
lg = C.load("aim3_exploratory_hypothesis_ledger", ["analysis", "hypothesis", "verdict", "effect_with_interval",
                                                        "criterion_and_what_was_shown"])

fig = C.fig_mm(W, H)
ax0 = fig.add_axes([0, 0, 1, 1]); ax0.set_xlim(0, W); ax0.set_ylim(H, 0); ax0.axis("off")


def axmm(x, y, w, h):
    return fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H])


def letter(x, y, s):
    ax0.text(x, y, s, fontsize=10, fontweight="bold", va="top")


NAME = {"myofibroblast_of_stromal": "myofibroblast", "spp1_of_myeloid": "SPP1+ myeloid", "treg_of_t": "Treg"}
TITLE = {"myofibroblast_of_stromal": "Myofibroblasts (of stromal)", "spp1_of_myeloid": "SPP1+ (of myeloid)",
         "treg_of_t": "Regulatory T (of T cells)"}
CHIP = {"myofibroblast_of_stromal": C.POP["Myofibroblasts"], "spp1_of_myeloid": C.POP["SPP1+"],
        "treg_of_t": C.POP["Tregs"]}

# ================================================================= A: 3a
letter(1, 1, "A")
ax0.text(7, 1.5, "3a  Do the three fractions co-vary across SMC tumours?", fontsize=7.5, fontweight="bold", va="top")
axA = axmm(40, 14, 46, 36)
rows = a3.reset_index(drop=True)
for i, r in rows.iterrows():
    y = len(rows) - 1 - i
    axA.plot([r.rho_ci_low, r.rho_ci_high], [y + .17] * 2, color="black", lw=1.0)
    axA.plot(r.rho_unadjusted, y + .17, "o", color="black", ms=4.3)
    axA.plot([r.partial_ci_low, r.partial_ci_high], [y - .17] * 2, color=C.COL["grey"], lw=1.0, ls=(0, (2, 1)))
    axA.plot(r.partial_rho_adjusted, y - .17, "D", mfc="white", mec="black", ms=4.3)
axA.axvline(0, color="black", lw=0.6)
axA.set_xlim(-1, 1); axA.set_ylim(-.6, len(rows) - .4)
axA.set_yticks(range(len(rows)))
SG = {1: "+", 0: "0", -1: "-"}
axA.set_yticklabels([" vs\n".join(NAME[v].replace("SPP1+ myeloid", "SPP1+") for v in p.split("__")) + f"\n(KUL3 sign {SG[int(sgn)]})"
                     for p, sgn in zip(rows.pair[::-1], rows.kul3_core_sign[::-1])])
axA.set_xlabel("Spearman rho across tumours")
axA.plot([], [], "o", color="black", ms=4.3, label="pairwise rho")
axA.plot([], [], "D", mfc="white", mec="black", ms=4.3, label="partial rho (adjusted)")
axA.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.28), ncol=1, fontsize=7, borderaxespad=0)
n_used = int(rows.n_used.min())
m_cov = re.search(r"(\d+-\d+ covariate columns \(\d+-\d+ residual df\))", lg[lg.analysis == "3a"].iloc[0].criterion_and_what_was_shown)
cov_txt = m_cov.group(1) if m_cov else "covariate adjustment as described in the ledger"
mt = rows[rows.pair.str.contains("treg") & rows.pair.str.startswith("myofibroblast")].iloc[0]
ax0.text(7, 60, C.wrap(f"n = {n_used} tumours (one per patient). Bars: percentile bootstrap intervals. Partial rho adjusts for "
                       f"the third fraction and further covariates ({cov_txt}). Myofibroblast vs Treg: rho {mt.rho_unadjusted:.2f} "
                       f"unadjusted, {mt.partial_rho_adjusted:.2f} partial; its interval includes 0 after adjustment - "
                       "attenuated, not vanished. The row is uninformative about the absence of an association. "
                       "KUL3 sign: descriptive (4 core samples), no interval.", 66), fontsize=7, va="top", linespacing=1.25)

# ================================================================= B: 3b trajectories
letter(92, 1, "B")
ax0.text(98, 1.5, "3b  KUL3 within-patient order: normal, border, tumour core", fontsize=7.5, fontweight="bold", va="top")
pops = ["myofibroblast_of_stromal", "spp1_of_myeloid", "treg_of_t"]
xs = {"Normal": 0, "Border": 1, "Tumor": 2}
sty = {"Normal": ("normal", "o"), "Border": ("border", "D"), "Tumor": ("tumour", "s")}
for j, pop in enumerate(pops):
    ax = axmm(103 + j * 26, 14, 21, 36)
    dd = b3[b3.population == pop]
    for pat, g in dd.groupby("patient"):
        g = g[g.eligible].copy()
        g["x"] = g["class"].map(xs)
        g = g.sort_values("x")
        ax.plot(g.x, g.logit_fraction, color=C.COL["grey"], lw=0.7, alpha=0.7, zorder=1)
        for _, rr in g.iterrows():
            cn, mk = sty[rr["class"]]
            ax.scatter(rr.x, rr.logit_fraction, s=14, marker=mk, color=C.COL[cn], zorder=3)
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["N", "B", "T"])
    ax.set_xlim(-0.4, 2.4)
    lo, hi = (-7.4, 2.6)
    ax.set_ylim(lo, hi)
    C.logit_ticks(ax, "y", pcts=(0.1, 1, 10, 50, 90))
    if j > 0:
        ax.set_yticklabels([])
    else:
        ax.set_ylabel("% of parent cells (logit)")
    t = tr[tr.population == pop].iloc[0]
    ax.set_title(NAME[pop].replace("SPP1+ myeloid", "SPP1+"), fontsize=7, fontweight="bold", pad=3,
                 bbox=dict(fc=CHIP[pop], ec="none", pad=1.2))
    ax.text(0.5, -0.24, f"{int(t.n_monotone_increasing)} of {int(t.n_triples)} monotone", transform=ax.transAxes,
            fontsize=7, ha="center", va="top")
ax0.text(98, 62, C.wrap("N normal, B border, T tumour core; one line per patient, every eligible sample drawn. "
                         "'Monotone' = patients with normal < border < core, among patients with all three eligible "
                         "samples (descriptive, no verdict).", 64), fontsize=7, va="top", linespacing=1.25)

# ================================================================= C: border tumour-content caveat
letter(1, 80, "C")
ax0.text(7, 80.5, "3b caveat  Border cannot be separated from tumour content", fontsize=7.5, fontweight="bold", va="top")
bd = bt[bt["class"] == "Border"]
n_bd = len(bd)
cms0 = bool((bd.frac_cells_with_CMS_subtype == 0).all())
n_scored = int(bd.colonocyte_terminal_score.notna().sum())
n_tl = int((bd.colonocyte_terminal_score <= -0.5).sum())
for k, (col, scale, ylab, x0c) in enumerate([("frac_epithelial", 100, "Epithelial cells, % of all cells", 15),
                                             ("colonocyte_terminal_score", 1, "Colonocyte score (z)", 54)]):
    axc = axmm(x0c, 91, 28, 26)
    for pat, g in bt.groupby("patient"):
        g = g.copy(); g["x"] = g["class"].map(xs); g = g.sort_values("x"); g = g[g[col].notna()]
        axc.plot(g.x, g[col] * scale, color=C.COL["grey"], lw=0.7, alpha=0.7)
        for _, rr in g.iterrows():
            cn, mk_ = sty[rr["class"]]
            axc.scatter(rr.x, rr[col] * scale, s=16, marker=mk_, color=C.COL[cn], zorder=3)
    axc.set_xticks([0, 1, 2]); axc.set_xticklabels(["N", "B", "T"]); axc.set_xlim(-0.4, 2.4)
    axc.set_ylabel(ylab, fontsize=7)
    if k == 1:
        axc.axhline(-0.5, color=C.COL["lightgrey"], lw=0.7, ls="--")
        axc.text(2.4, -0.5, "-0.5", fontsize=7, va="bottom", ha="right", color=C.COL["grey"])
ax0.text(7, 127, C.wrap((f"CMS share is 0 in all {n_bd} border samples by annotation construction (CMS labels exist only in tumour "
                         "samples), so it is not a malignant share; " if cms0 else "") +
                        f"epithelial share mixes normal and malignant epithelium. The colonocyte score is at or below -0.5 "
                        f"(tumour-like) in {n_tl} of {n_bd} border pieces ({n_scored} scored; dashed line), so the ordering "
                        "cannot be separated from a dose of tumour tissue.", 70), fontsize=7, va="top", linespacing=1.25)

# ================================================================= D: 3d
letter(92, 80, "D")
ax0.text(98, 80.5, "3d  Re-clustered R1 vs author-label R1 (SMC)", fontsize=7.5, fontweight="bold", va="top")
allp = pp[(pp.target_id == "R1") & (pp.analysis == "primary")].set_index("patient")
auth = allp.logit_case - allp.logit_control  # same quantity as diff_logit; also defined for the pair below the cell minimum
below = set(allp[~allp.included].index)
axD = axmm(112, 91, 40, 26)
mk = {0.4: ("o", "#4D4D4D"), 0.8: ("^", "#9A9A9A")}
n_pts = n_pos = 0
n_pair = {}
for res in sorted(rc.resolution.unique()):
    d = rc[rc.resolution == res]
    piv = d.pivot_table(index="patient", columns="class", values="logit_fraction_rederived")
    if not {"Tumor", "Normal"} <= set(piv.columns):
        C.fail("3d table lacks Tumor/Normal classes")
    diff = (piv["Tumor"] - piv["Normal"]).dropna()
    both = diff.index.intersection(auth.dropna().index)
    n_pair[res] = len(both)
    m, col = mk.get(float(res), ("o", "black"))
    n_pts += len(both); n_pos += int((diff[both] > 0).sum())
    for pt in both:
        hol = pt in below
        axD.scatter(auth[pt], diff[pt], marker=m, s=18, zorder=3, facecolor="white" if hol else col, edgecolor=col, lw=0.9)
    axD.scatter([], [], marker=m, s=18, color=col, label=f"resolution {res:g}")
lim = (0, 8)
axD.plot(lim, lim, color=C.COL["lightgrey"], lw=0.7, zorder=0)
axD.set_xlim(*lim); axD.set_ylim(*lim)
axD.set_xlabel("Author-label paired difference (logit)")
axD.set_ylabel("Re-derived paired\ndifference (logit)")
axD.legend(frameon=False, loc="upper left", fontsize=7, handletextpad=0.2)
pur = lm[lm.matched_author_label == "Myofibroblasts"].groupby("resolution").purity_of_match.apply(
    lambda v: ", ".join(f"{x:.2f}" for x in sorted(v)))
pur_txt = "; ".join(f"res {k:g}: {v}" for k, v in pur.items())
npat = int(max(n_pair.values()))
bl = ""
if below:
    pt = sorted(below)[0]
    nn = rc[(rc.patient == pt) & (rc["class"] == "Tumor")].N_stromal_cells.min()
    bl = f" Hollow: {pt} ({int(nn)} tumour stromal cells), below the 20-cell minimum; the plan's rule leaves {npat - len(below)} pairs."
ax0.text(98, 127, C.wrap(f"{npat} paired patients x 2 resolutions = {n_pts} points; {n_pos} of {n_pts} above 0.{bl} "
                         f"Match purity of the cluster(s) matched to Myofibroblasts - {pur_txt}. Re-clustering uses the same data: "
                         "a label-robustness check, not independent evidence. Inconclusive by criterion (no verdict issued).", 64),
         fontsize=7, va="top", linespacing=1.25)

# ================================================================= E: ledger
letter(1, 150, "E")
ax0.text(7, 150.5, "Hypothesis ledger (hypotheses to test, no mechanism established)", fontsize=7.5, fontweight="bold", va="top")
SHORT = {
    "3a": ("3a  Myofibroblast, SPP1+ myeloid and Treg fractions co-vary across tumours",
           "same-field scoring (spatial transcriptomics or multiplex IHC)"),
    "3b": ("3b  Fractions rise normal, border, core within a patient (KUL3)",
           "sampling with a pathologist-defined invasive front"),
    "3c": ("3c  Ligand-receptor co-occurrence is higher in tumour",
           "spatial proximity plus co-culture or blockade"),
    "3d": ("3d  R1 direction does not depend on the author label",
           "independent cohort, harmonised labels; MFAP5/FAP staining"),
    "H-1": ("H-1  Fibroblast change is state replacement, not addition",
            "within-fibroblast trajectory or spatial profiling"),
    "H-2": ("H-2  SPP1-high myeloid state is induced, on a continuum",
            "ambient-corrected re-clustering; SPP1/TREM2 in tissue"),
    "H-3": ("H-3  CD8 checkpoint rise reflects subtype shift",
            "T-cell re-clustering or protein panel (PD-1, TIM-3, CD39)"),
    "H-4": ("H-4  Author labels are condition-associated states",
            "label transfer to an independent harmonised atlas"),
    "H-5": ("H-5  Part of the contrast is tissue architecture",
            "pathologist-annotated spatial data of the invasive front"),
}
QUAL = {"3a": "leave-one-out instability; uninformative about absence",
        "3c": "not evaluable as specified",
        "3d": "by criterion (no verdict issued)"}
STATUS = {"contradict": ("contradict", "#404040", "white", "-"),
          "inconclusive": ("inconclusive", "#BDBDBD", "black", "-"),
          "not run": ("untested", "white", "black", "--"),
          "not evaluable": ("not evaluable", "#E8E8E8", "black", ":")}
y = 156
ax0.text(7, y, "Hypothesis", fontsize=7, fontweight="bold", va="center")
ax0.text(76, y, "Status", fontsize=7, fontweight="bold", va="center")
ax0.text(135, y, "What would test it", fontsize=7, fontweight="bold", va="center")
y += 3
for _, r in lg.iterrows():
    key = r.analysis
    h, t = SHORT.get(key, (f"{key}  {r.hypothesis[:70]}", "see ledger table"))
    st = STATUS.get(r.verdict.strip().lower(), (r.verdict, "white", "black", "-"))
    q = C.wrap(QUAL.get(key, ""), 29) if QUAL.get(key) else ""
    nl = max(2, q.count("\n") + 1 if q else 1)
    rh = 7.0 if nl <= 2 else 9.0
    ax0.plot([4, W - 3], [y, y], color=C.COL["lightgrey"], lw=0.5)
    yc = y + rh / 2
    ax0.text(7, yc, C.wrap(h, 52), fontsize=7, va="center", linespacing=1.0)
    ax0.add_patch(Rectangle((76, yc - 2.7), 20, 5.4, fc=st[1], ec="black", lw=0.7, ls=st[3]))
    ax0.text(86, yc, st[0], fontsize=7, color=st[2], ha="center", va="center", fontweight="bold")
    if q:
        ax0.text(98, yc, q, fontsize=7, va="center", linespacing=1.0)
    ax0.text(135, yc, C.wrap(t, 34), fontsize=7, va="center", linespacing=1.0)
    y += rh
ax0.plot([4, W - 3], [y, y], color=C.COL["lightgrey"], lw=0.5)
ax0.text(4, y + 1.5, C.wrap("Status words are the ledger's ('untested' = 'not run'); qualifiers from the Aim 3 summary. 'contradict' is the plan's "
                          "leave-one-out wording, not a statement that the hypothesis is false. No row establishes a mechanism.", 160),
         fontsize=7, va="top", linespacing=1.25)

C.footer(fig, W, H, aim3=True)

# Shows: Exploratory Aim 3 (hypothesis only): A pairwise and partial rho with bootstrap intervals, B per-patient normal-border-core trajectories, C border tumour-content caveat, D re-clustered vs author-label R1, E hypothesis ledger.
# Methods:
# 1. A plots rho and partial rho with their bootstrap bounds from aim3_exploratory_3a_associations, unchanged.
# 2. B and C draw one line per KUL3 patient from aim3_exploratory_3b_per_patient and ..._3b_border_tumour_content.
# 3. D pairs each patient's re-derived tumour-minus-normal logit (aim3_exploratory_3d_r1_recomputed) with the author-label difference from aim1_composition_per_patient.
# 4. E lists the ledger rows with status words copied from aim3_exploratory_hypothesis_ledger; short hypothesis and test wording is typed in the script.
C.save(fig, "fig5_aim3_hypotheses.png")
