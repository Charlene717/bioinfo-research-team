#!/usr/bin/env python
"""Figure 4 - deviation scorecard (SMC) beside the KUL3 consistency check (never pooled).

Run from the project root:  python figures/scripts/fig4_scorecard_and_validation.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import _common as C

W, H = 180, 242

d = C.load("deviation_A3_scorecard",
           ["target_id", "cohort", "contrast", "population", "n_pairs_used", "n_complete_pairs", "effect",
            "ci_low", "ci_high", "ci_level_exact", "family", "verdict_deviation_A3",
            "consistency_label_deviation_A3", "consistency_notes", "verdict_preregistered", "verdict_status"],
           numeric=["n_pairs_used", "n_complete_pairs", "effect", "ci_low", "ci_high", "ci_level_exact"])

fig = C.fig_mm(W, H)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
T = lambda x, y, s, **k: ax.text(x, y, s, **{"fontsize": 7, "va": "center", "ha": "left", **k})

# ---- header band
pre = d.verdict_preregistered.iloc[0]
ax.add_patch(Rectangle((0, 0), W, 13, fc="black", ec="none"))
T(3, 4.0, f"PRE-REGISTERED VERDICT: {pre.upper()}  (stopped at positive control C6)", color="white", fontsize=8.5, fontweight="bold")
T(3, 9.3, "Every row below is a post-data deviation analysis (A3). Under the frozen plan no row is a verdict, and the rows are not tallied.",
  color="white")

XL, XT, XF0, XF1, XE, XN, XV = 3, 43, 62, 99, 102, 129, 136
LAB = {"R1": "R1 Myofibroblasts / stromal", "R4": "R4 SPP1+ / myeloid", "R7": "R7 Regulatory T / T cells",
       "R3": "R3 CAF genes, stromal", "R5b": "R5b SPP1, myeloid", "R9": "R9 checkpoint, CD8+ T",
       "R10": "R10 myofib. vs Treg fraction", "R11": "R11 SPP1+ vs myofib. fraction",
       "R2": "R2 Myofibroblasts", "R5a": "R5a SPP1+", "R8": "R8 Regulatory T cells"}
y = 15.0
RH = 5.0
for x, s in ((XL, "Target (population)"), (XT, "Cohort"), (XF0, "Effect and interval"),
             (XE, "Estimate [interval]"), (XN, "n"), (XV, "Deviation verdict (SMC, A3) /\nconsistency label (KUL3)")):
    T(x, y + 2, s, fontweight="bold")
y += 8


def tag_rows(tid):
    out = []
    s = d[(d.target_id == tid) & (d.cohort == "SMC")]
    k = d[(d.target_id == tid) & (d.cohort == "KUL3")]
    if len(s):
        out.append(("SMC", "square", s.iloc[0]))
    for r in k.itertuples():
        pass
    kc = k[k.contrast.str.startswith(("tumour", "across"))]
    kb = k[k.contrast.str.startswith("border")]
    if len(kc):
        out.append(("KUL3 core", "square", kc.iloc[0]))
    if len(kb):
        out.append(("KUL3 border", "diamond", kb.iloc[0]))
    return out


reasons = set()


def block(title, tids, xlim, ticks, xlabel, y):
    T(XL, y + 1.5, title, fontweight="bold", fontsize=7.5)
    y += 5
    top = y
    f = lambda v: XF0 + (np.clip(v, *xlim) - xlim[0]) / (xlim[1] - xlim[0]) * (XF1 - XF0)
    for tid in tids:
        rows = tag_rows(tid)
        y0 = y
        for i, (tag, shp, r) in enumerate(rows):
            if i == 0:
                T(XL, y + RH / 2, LAB[tid], fontweight="bold")
            T(XT, y + RH / 2, tag)
            kul = r.cohort == "KUL3"
            lab = (r.consistency_label_deviation_A3 if r.consistency_label_deviation_A3 not in ("", "NA") else r.verdict_deviation_A3) if kul else r.verdict_deviation_A3 + " (A3)"
            if kul and lab.startswith("no consistency label"):
                lab = "no label (descriptive)"
            nt = kul and lab == "not testable"
            if nt:
                lab = "not testable*"
                if r.consistency_notes not in ("", "NA"):
                    reasons.add(r.consistency_notes)
            colr = C.COL["grey"] if nt else C.COL["tumour"] if shp == "square" else C.COL["border"]
            mk = "s" if shp == "square" else "D"
            yc = y + RH / 2
            if tid == "R5b":
                if r.effect > 0:
                    ax.annotate("", xy=(XF1, yc), xytext=(f(0.2), yc),
                                arrowprops=dict(arrowstyle="-|>", lw=1.1, color=colr, shrinkA=0, shrinkB=0))
                est = "up (size not quoted)"
            elif np.isnan(r.effect):
                est = "no estimate"
            else:
                ax.plot([f(r.ci_low), f(r.ci_high)], [yc, yc], color=colr, lw=1.1, solid_capstyle="butt")
                ax.plot(f(r.effect), yc, marker=mk, ms=4.3, color=colr, mec=colr)
                est = f"{r.effect:+.2f} [{r.ci_low:+.2f}, {r.ci_high:+.2f}]"
            T(XE, yc, est, color=C.COL["grey"] if nt else "black")
            n = r.n_pairs_used if not np.isnan(r.n_pairs_used) else r.n_complete_pairs
            T(XN, yc, "" if np.isnan(n) else f"{int(n)}", color=C.COL["grey"] if nt else "black")
            T(XV, yc, C.wrap(lab, 32), color=C.COL["grey"] if nt else "black", linespacing=0.95)
            y += RH
        ax.plot([XL, W - 3], [y + 0.4, y + 0.4], color=C.COL["lightgrey"], lw=0.5)
        y += 0.8
    ax.plot([f(0)] * 2, [top, y], color="black", lw=0.5)
    ax.plot([XF0, XF1], [y, y], color="black", lw=0.6)
    for tk in ticks:
        ax.plot([f(tk)] * 2, [y, y + 1.2], color="black", lw=0.6)
        T(f(tk), y + 3.0, f"{tk:g}", ha="center")
    T((XF0 + XF1) / 2, y + 6.0, xlabel, ha="center")
    return y + 7.8


y = block("Composition (confirmatory family in SMC): fraction of recovered cells", ["R1", "R4", "R7"], (-1, 7.5),
          [0, 2, 4, 6], "HL of paired logit differences, tumour (or border) - normal", y)
y = block("Expression (confirmatory family in SMC): R3, R9 gene-set score; R5b direction only", ["R3", "R5b", "R9"],
          (-1, 3.2), [0, 1, 2, 3], "gene-set score HL (z units, within-cohort); R5b: arrow = direction only", y)
y = block("Correlation across tumours (confirmatory in SMC; descriptive in KUL3, core only)", ["R10", "R11"],
          (-1, 1), [-1, -0.5, 0, 0.5, 1], "Spearman rho across tumours", y)

# annotation-sanity block (own family, text only)
T(XL, y + 1.5, "Annotation sanity (own family; label checks, not evidence about the paper)", fontweight="bold", fontsize=7.5)
y += 5
for tid in ["R2", "R5a", "R8"]:
    s = d[(d.target_id == tid) & (d.cohort == "SMC")].iloc[0]
    k = d[(d.target_id == tid) & (d.cohort == "KUL3")].iloc[0]
    T(XL, y + RH / 2, LAB[tid], fontweight="bold")
    T(XT, y + RH / 2, f"SMC: {s.verdict_deviation_A3} (A3)")
    T(XF0 + 22, y + RH / 2, f"KUL3 core: {k.verdict_deviation_A3}")
    y += RH
ax.plot([XL, W - 3], [y + 0.4, y + 0.4], color=C.COL["lightgrey"], lw=0.5)
y += 2

# legend and notes
ax.plot(XL + 2, y + 2, marker="s", ms=4.3, color=C.COL["tumour"]); T(XL + 6, y + 2, "tumour vs normal (SMC; KUL3 core)")
ax.plot(XL + 62, y + 2, marker="D", ms=4.3, color=C.COL["border"]); T(XL + 66, y + 2, "KUL3 border vs normal")
ax.plot(XL + 106, y + 2, marker="s", ms=4.3, color=C.COL["grey"]); T(XL + 110, y + 2, "grey: not testable, shown for reference")
y += 5
n_not = int((d.consistency_label_deviation_A3 == "not testable").sum())
n_cons = int((d.consistency_label_deviation_A3 == "directionally consistent").sum())
rs = "; ".join(sorted(reasons)) or "see table"
notes = [
    f"* not testable = an inclusion outcome ({rs}), not a null; estimate and interval are greyed, for reference only.",
    "KUL3 is a consistency check, not a test: no threshold, no q; core and border are never pooled, SMC and KUL3 never combined "
    "(country, centre, handling and batch differ together).",
    f"Labels are A3 deviation labels beside the pre-registered result, not a tally (KUL3: {n_cons} directionally consistent, {n_not} not testable, core and border counted separately).",
    "Intervals: exact at each row's attained level (HL); Wald 95% (log2FC); bootstrap (rho). Fractions are of recovered cells; R1/R4 sizes depend on "
    "labels nearly absent from normal mucosa, so read direction, not size.",
    "z units are standardised within each cohort, so overlap between cohorts is a heuristic.",
]
for s in notes:
    w = C.wrap(s, 138)
    T(XL, y + 1, w, va="top", linespacing=1.25)
    y += 2.9 * (w.count("\n") + 1) + 1.0
C.footer(fig, W, H)

# Shows: Deviation scorecard (post-data, A3) as a table-forest: SMC rows (effect, interval, deviation verdict) with KUL3 core and border rows (effect, interval, consistency label) beneath each target; never pooled.
# Methods:
# 1. All rows are read from deviation_A3_scorecard.tsv; effect, ci_low and ci_high are drawn unchanged.
# 2. Targets are grouped by effect measure (composition, expression, correlation); annotation-sanity rows are text only.
# 3. KUL3 'not testable' rows keep their estimate in grey and carry the reason text read from consistency_notes.
# 4. R5b (SPP1) is drawn as a direction arrow only because normals have a zero baseline.
# 5. The header band prints verdict_preregistered from the table.
C.save(fig, "fig4_scorecard_and_validation.png")
