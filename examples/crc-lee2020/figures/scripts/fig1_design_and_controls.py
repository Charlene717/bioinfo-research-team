#!/usr/bin/env python
"""Figure 1 - study flow and gating controls (C2, C4, C6, C7).

Run from the project root:  python figures/scripts/fig1_design_and_controls.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
import numpy as np
import _common as C

W, H = 180, 225  # mm

# ---------------------------------------------------------------- inputs (columns checked here)
sheet = C.load_sheet(["cohort", "patient", "sample", "class"])
c6 = C.load("c6_colonocyte_SMC",
            ["patient", "score_case", "score_control", "diff", "down_in_tumour", "eligible"],
            numeric=["score_case", "score_control", "diff"], boolean=["down_in_tumour", "eligible"])
c6s = C.load("c6_summary_SMC", ["n_pairs_declared", "n_used", "n_pairs_down", "rule", "c6_pass",
                                "c6_pass_amendment3"],
             numeric=["n_pairs_declared", "n_used", "n_pairs_down"], boolean=["c6_pass", "c6_pass_amendment3"])
c2m = C.load("c2_marker_sanity_SMC", ["compartment", "gene", "role", "marker_rank", "passes",
                                      "passed_by_10fold_only"],
             numeric=["marker_rank"], boolean=["passes", "passed_by_10fold_only"])
c4 = C.load("c4_summary_SMC", ["compartment", "n_used", "hl_estimate", "ci_low", "ci_high",
                               "ci_level_exact", "c4_flag"],
            numeric=["n_used", "hl_estimate", "ci_low", "ci_high", "ci_level_exact"], boolean=["c4_flag"])
c4k = C.load("c4_summary_KUL3", ["compartment", "contrast", "n_used", "hl_estimate", "ci_low", "ci_high",
                                 "ci_level_exact", "c4_flag"],
             numeric=["n_used", "hl_estimate", "ci_low", "ci_high", "ci_level_exact"], boolean=["c4_flag"])
c7s = C.load("c7_summary_SMC", ["n_evaluable_tumour_samples", "n_samples_pattern", "rule",
                                "c7_pattern_as_expected"],
             numeric=["n_evaluable_tumour_samples", "n_samples_pattern"], boolean=["c7_pattern_as_expected"])
c7p = C.load("c7_per_sample_SMC", ["sample", "evaluable", "pattern_as_expected"],
             boolean=["evaluable", "pattern_as_expected"])
c3 = C.load("c3_summary_SMC", ["population", "n_evaluable_samples", "n_failing_samples", "c3_pass"],
            numeric=["n_evaluable_samples", "n_failing_samples"], boolean=["c3_pass"])
sc = C.load("deviation_A3_scorecard", ["target_id", "cohort", "contrast", "n_pairs_used"],
            numeric=["n_pairs_used"])

# ---------------------------------------------------------------- numbers for the schematic
n_smc_pat = sheet[sheet.cohort == "SMC"].patient.nunique()
n_smc_T = ((sheet.cohort == "SMC") & (sheet["class"] == "Tumor")).sum()
n_smc_N = ((sheet.cohort == "SMC") & (sheet["class"] == "Normal")).sum()
n_kul_pat = sheet[sheet.cohort == "KUL3"].patient.nunique()
n_kul = {k: ((sheet.cohort == "KUL3") & (sheet["class"] == k)).sum() for k in ["Tumor", "Border", "Normal"]}
r = c6s.iloc[0]
n_decl, n_used, n_down = int(r.n_pairs_declared), int(r.n_used), int(r.n_pairs_down)
need = int(np.ceil(0.8 * n_used))  # only used to label the frozen "80 % of used pairs" clause
core_pairs = sc[(sc.cohort == "KUL3") & (sc.target_id == "R1") & sc.contrast.str.startswith("tumour")].n_pairs_used.iloc[0]
border_pairs = sc[(sc.cohort == "KUL3") & (sc.target_id == "R1") & sc.contrast.str.startswith("border")].n_pairs_used.iloc[0]
smc_pairs = sc[(sc.cohort == "SMC") & sc.target_id.isin(["R1", "R4", "R7"])].n_pairs_used
smc_rng = f"{int(smc_pairs.min())}-{int(smc_pairs.max())}"

fig = C.fig_mm(W, H)

# ================================================================= A: schematic (axes in mm)
axA = fig.add_axes([0, 1 - 80 / H, 1, 80 / H])
axA.set_xlim(0, W); axA.set_ylim(0, 80); axA.axis("off")


def box(x, y, w, h, title, body, ec="black", ls="-", lw=0.8, fc="white", tsize=7.5):
    axA.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.5",
                                 ec=ec, fc=fc, lw=lw, ls=ls))
    axA.text(x + 2, y + h - 2.2, title, fontsize=tsize, fontweight="bold", va="top", ha="left")
    axA.text(x + 2, y + h - 8, body, fontsize=7, va="top", ha="left", linespacing=1.25)


def arrow(x0, y0, x1, y1, ls="-", txt=None):
    axA.annotate("", xy=(x1, y1), xytext=(x0, y0),
                 arrowprops=dict(arrowstyle="-|>", lw=0.8, ls=ls, color="black", shrinkA=0, shrinkB=0))
    if txt:
        axA.text((x0 + x1) / 2, (y0 + y1) / 2 + 1.2, txt, fontsize=7, ha="center", va="bottom")


bw = 55
box(3, 44, bw, 34, "1  Data (public, author labels)",
    f"SMC, GSE132465 (discovery)\n  {n_smc_pat} patients; {n_smc_T} tumour + {n_smc_N} normal\n"
    f"  samples ({n_decl} declared tumour-normal pairs)\n"
    f"KUL3, GSE144735 (second cohort)\n  {n_kul_pat} patients; {n_kul['Tumor']} core, {n_kul['Border']} border,\n"
    f"  {n_kul['Normal']} normal samples\nUnit of replication: the patient")
box(63, 44, bw, 34, "2  Plan frozen before analysis",
    "Targets R1-R12, controls C2-C8,\nfamilies and decision rules fixed\n"
    "Amendments 1-2: control rules only,\n  made before any target outcome\nControls run first; a failed gating\n"
    "control stops the analysis")
box(122, 44, 56, 34, "3  Positive control C6",
    f"Terminal-colonocyte score must be\nlower in tumour epithelium.\n"
    f"Frozen rule: >= 9 usable pairs and\n  >= 80% of them down\n"
    f"Observed: {n_used} of {n_decl} pairs usable,\n  {n_down} of {n_used} down -> rule not met",
    ec=C.COL["tumour"], lw=1.4)
arrow(3 + bw, 61, 63, 61)
arrow(63 + bw, 61, 122, 61)

box(2, 2, 82, 32, "4  PRE-REGISTERED RESULT",
    "STOPPED at control C6.\nNO VERDICT ISSUED.\nThe usability clause failed (n used < 9);\n"
    "the direction clause was met.\nNo target receives a verdict\nunder the frozen plan.",
    ec="black", lw=2.0, fc="#F2F2F2", tsize=8)
box(92, 2, 86, 32, "5  POST-DATA DEVIATION ANALYSIS (A3)",
    f"Amendment 3 (made after C6 and partial R1\nnumerators were seen) lets the work continue.\n"
    f"Aim 1: SMC, paired, {smc_rng} pairs per target\n"
    f"Aim 2: KUL3 consistency check, {int(core_pairs)} core and\n  {int(border_pairs)} border pairs, no test, never pooled\n"
    f"Aim 3: exploratory, hypothesis only",
    ec="black", ls=(0, (4, 2)), lw=1.2)
arrow(160, 44, 160, 34.5, ls=(0, (4, 2)))
axA.text(158, 39, "amendment 3\n(post-data)", fontsize=7, va="center", ha="right")
arrow(130, 44, 60, 34.5)
axA.text(100, 41.5, "frozen rule applied: STOP", fontsize=7, va="center", ha="center", bbox=dict(fc="white", ec="none", pad=0.5))

# ================================================================= B: C6 per-pair
gs = fig.add_gridspec(2, 2, left=0.115, right=0.975, top=1 - 94 / H, bottom=33 / H,
                      hspace=0.75, wspace=0.42, width_ratios=[1, 1.08], height_ratios=[1.0, 0.93])
axB = fig.add_subplot(gs[0, 0])
d = c6[c6.eligible].sort_values("diff", ascending=False).reset_index(drop=True)
y = np.arange(len(d))[::-1]
for yi, row in zip(y, d.itertuples()):
    axB.plot([row.score_control, row.score_case], [yi, yi], color=C.COL["grey"], lw=0.8, zorder=1)
    axB.scatter(row.score_control, yi, s=22, marker=C.MARK["normal"], color=C.COL["normal"], zorder=3)
    axB.scatter(row.score_case, yi, s=22, marker=C.MARK["tumour"], color=C.COL["tumour"], zorder=3)
    axB.text(3.6, yi, f"{row.diff:+.2f}", fontsize=7, va="center", ha="right")
axB.set_yticks(y); axB.set_yticklabels(d.patient)
axB.axvline(0, color=C.COL["lightgrey"], lw=0.6, zorder=0)
axB.set_xlim(-3.0, 3.65)
axB.set_xlabel("Terminal-colonocyte score (z across the usable pairs)")
axB.set_title(f"C6: {n_down} of {n_used} pairs lower in tumour", loc="left", fontsize=7.5, pad=10)
axB.scatter([], [], marker="o", color=C.COL["normal"], s=22, label="normal")
axB.scatter([], [], marker="s", color=C.COL["tumour"], s=22, label="tumour")
axB.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, -0.02), handletextpad=0.2, borderaxespad=0.2)
axB.text(1.0, 1.0, "tumour - normal", transform=axB.transAxes, ha="right", va="bottom", fontsize=7)
axB.text(0.0, -0.30, C.wrap(f"{n_decl - n_used} of {n_decl} declared pairs were below the usability thresholds and are not scored here.", 52),
         transform=axB.transAxes, fontsize=7, ha="left", va="top")
C.panel(axB, "B", x=-0.2, y=1.12)

# ================================================================= C: C2 grid
axC = fig.add_subplot(gs[0, 1])
comps = ["T cells", "Myeloids", "Stromal cells", "Epithelial cells"]
genes = ["CD3D", "LYZ", "COL1A1", "EPCAM", "MS4A1", "PTPRC"]
axC.set_xlim(-0.5, len(genes) - 0.5); axC.set_ylim(-0.5, len(comps) - 0.5)
axC.invert_yaxis()
for i, comp in enumerate(comps):
    for j, g in enumerate(genes):
        m = c2m[(c2m.compartment == comp) & (c2m.gene == g)]
        if m.empty:
            axC.add_patch(Rectangle((j - .45, i - .45), .9, .9, fc="white", ec=C.COL["lightgrey"], lw=0.4))
            continue
        m = m.iloc[0]
        if m.role == "decisive":
            fc, tc, ec, hatch = "#4D4D4D", "white", "black", None
        elif m.passed_by_10fold_only:
            fc, tc, ec, hatch = "white", "black", C.COL["tumour"], "////"
        else:
            fc, tc, ec, hatch = "#E6E6E6", "black", "#7F7F7F", None
        axC.add_patch(Rectangle((j - .45, i - .45), .9, .9, fc=fc, ec=ec, lw=1.3 if hatch else 0.5, hatch=hatch))
        txt = f"{int(m.marker_rank)}" + ("" if m.passes else " FAIL")
        axC.text(j, i, txt, ha="center", va="center", fontsize=7, color=tc,
                 fontweight="bold" if hatch else "normal",
                 bbox=dict(fc="white", ec="none", pad=0.6) if hatch else None)
axC.set_xticks(range(len(genes))); axC.set_xticklabels(genes, rotation=0, fontsize=7)
axC.set_yticks(range(len(comps))); axC.set_yticklabels(comps)
axC.xaxis.tick_top(); axC.tick_params(length=0)
for s in axC.spines.values():
    s.set_visible(False)
n_10 = int(c2m.passed_by_10fold_only.sum())
axC.set_title("C2: marker rank among compartments", loc="left", fontsize=7.5, pad=16)
axC.text(0.0, -0.06, "Dark = expected marker (rank 1 needed).\nLight = should be absent (rank >= 3).\n"
         f"Hatched, orange edge = passed ONLY by the 10-fold\nclause ({n_10} markers). Blank = no rule.",
         transform=axC.transAxes, fontsize=7, va="top", ha="left", linespacing=1.25)
C.panel(axC, "C", x=-0.25, y=1.12)

# ================================================================= D: C4 stress direction
axD = fig.add_subplot(gs[1, 0])
order = ["Epithelial cells", "Stromal cells", "Myeloids", "T cells", "ALL"]
k = c4k[c4k.contrast == "tumour_vs_normal"].set_index("compartment")
s_ = c4.set_index("compartment")
for i, comp in enumerate(order):
    yi = len(order) - 1 - i
    rr = s_.loc[comp]
    axD.plot([rr.ci_low, rr.ci_high], [yi + .13] * 2, color=C.COL["tumour"], lw=1.2)
    axD.scatter(rr.hl_estimate, yi + .13, s=24, marker="s", color=C.COL["tumour"], zorder=3)
    if comp in k.index:
        kk = k.loc[comp]
        axD.plot([kk.ci_low, kk.ci_high], [yi - .17] * 2, color=C.COL["tumour"], lw=1.0, ls=":")
        axD.scatter(kk.hl_estimate, yi - .17, s=24, marker="s", facecolor="white",
                    edgecolor=C.COL["tumour"], lw=1.0, zorder=3)
    flag = "flag" if rr.c4_flag else "no flag"
    axD.text(1.45, yi + .13, f"SMC {flag}", fontsize=7, va="center", ha="left")
    if comp in k.index:
        axD.text(1.45, yi - .17, f"KUL3 {'flag' if k.loc[comp].c4_flag else 'no flag'}", fontsize=7,
                 va="center", ha="left", color=C.COL["grey"])
axD.axvline(0, color="black", lw=0.6)
axD.set_yticks(range(len(order))); axD.set_yticklabels(order[::-1])
axD.set_xlim(-1.6, 2.4)
axD.set_xlabel("Stress score, tumour - normal (z; HL estimate)")
axD.set_xticks([-1.5,-1,-0.5,0,0.5,1])
lv = pd_levels = sorted(set(list(c4.ci_level_exact) + list(c4k.ci_level_exact)))
axD.set_title("C4: stress score direction (non-gating flag)", loc="left", fontsize=7.5)
axD.text(-0.05, -0.33, f"Filled = SMC ({int(c4.n_used.min())}-{int(c4.n_used.max())} pairs); open, dotted = KUL3 core\n"
         f"({int(c4k.n_used.min())}-{int(c4k.n_used.max())} pairs). Exact interval, attained level\n{C.ci_txt(min(lv))}-{C.ci_txt(max(lv))}. A flag changes no result; no\nequivalence of tissue handling is claimed.",
         transform=axD.transAxes, fontsize=7, va="top", ha="left", linespacing=1.25)
C.panel(axD, "D", x=-0.28, y=1.1)

# ================================================================= E: C7 tiles + C3
axE = fig.add_subplot(gs[1, 1])
axE.set_xlim(0, 1); axE.set_ylim(0, 1); axE.axis("off")
c7 = c7s.iloc[0]
tiles = c7p.reset_index(drop=True)
n = len(tiles)
cols = 12
for i, t in tiles.iterrows():
    cx, cy = (i % cols) / cols, 0.60 - (i // cols) * 0.17
    if not t.evaluable:
        fc, ec, hatch = "white", C.COL["grey"], "xx"
    elif t.pattern_as_expected:
        fc, ec, hatch = "#4D4D4D", "black", None
    else:
        fc, ec, hatch = "white", "black", None
    axE.add_patch(Rectangle((cx + 0.006, cy), 0.07, 0.13, fc=fc, ec=ec, lw=0.7, hatch=hatch))
axE.text(0, 0.98, f"C7: pattern as expected in {int(c7.n_samples_pattern)} of "
         f"{int(c7.n_evaluable_tumour_samples)} evaluable tumours", fontsize=7.5, fontweight="bold", va="top")
axE.text(0, 0.86, "(arm-scale pseudobulk surrogate, not CNV calling; non-gating)", fontsize=7, va="top")
axE.text(0, 0.40, "One square per tumour sample: dark = as expected,\nopen = not, crossed = not evaluable.\nRule: strict majority of evaluable tumours.", fontsize=7, va="top", linespacing=1.25)
my = c3[c3.population == "Myofibroblasts"].iloc[0]
axE.text(0, 0.12, f"C3 (ambient / purity): Myofibroblasts failed in\n{int(my.n_failing_samples)} of "
         f"{int(my.n_evaluable_samples)} evaluable samples (comparator: pericytes,\na close neighbour); caveat on R1, R10, R11.", fontsize=7, va="top", linespacing=1.25)
C.panel(axE, "E", x=-0.1, y=1.05)

C.panel_fig(fig, "A", 0.5, 0.5, W, H)
C.footer(fig, W, H)

# Shows: Study flow schematic (A) plus gating-control panels: C6 per-pair colonocyte score (B), C2 marker grid (C), C4 stress effect per compartment (D), C7 tiles (E); SMC unless stated.
# Methods:
# 1. Counts in the schematic come from data/processed/sample_sheet.tsv, c6_summary_SMC and the deviation scorecard.
# 2. B draws one normal-to-tumour segment per usable pair from c6_colonocyte_SMC (rows with eligible = True).
# 3. C places each C2 rule from c2_marker_sanity_SMC in a compartment x gene grid; 10-fold-only passes are hatched.
# 4. D plots the HL estimate and exact interval of c4_summary_SMC and c4_summary_KUL3 (core), unchanged.
# 5. E draws one tile per tumour from c7_per_sample_SMC; C3 text comes from c3_summary_SMC.
C.save(fig, "fig1_design_and_controls.png")
