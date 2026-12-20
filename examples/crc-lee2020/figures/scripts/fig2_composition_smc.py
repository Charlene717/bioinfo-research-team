#!/usr/bin/env python
"""Figure 2 - Aim 1 composition targets R1, R4, R7 in SMC (post-data deviation analysis A3).

Run from the project root:  python figures/scripts/fig2_composition_smc.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import _common as C

W, H = 180, 205

pp = C.load("aim1_composition_per_patient",
            ["cohort", "target_id", "analysis", "patient", "k_case", "k_control", "n_parent_usable_case",
             "n_parent_usable_control", "logit_case", "logit_control", "diff_logit", "included",
             "zero_in_one", "exclusion_reason"],
            numeric=["k_case", "k_control", "n_parent_usable_case", "n_parent_usable_control",
                     "logit_case", "logit_control", "diff_logit"],
            boolean=["included", "zero_in_one"])
est = C.load("aim1_composition_estimates",
             ["cohort", "target_id", "analysis", "population", "parent_compartment", "effect", "ci_low", "ci_high",
              "ci_level_exact", "n_pairs_total", "n_pairs_used", "n_concordant_pairs", "n_pairs_zero_one"],
             numeric=["effect", "ci_low", "ci_high", "ci_level_exact", "n_pairs_total", "n_pairs_used",
                      "n_concordant_pairs", "n_pairs_zero_one"])
ann = C.load("aim1_posthoc_r4_restricted",
             ["target_id", "numerator", "n_pairs_total", "n_used", "n_concordant_pairs", "effect_hl_logit", "ci_low",
              "ci_high", "ci_level_exact", "evidence_level"],
             numeric=["n_pairs_total", "n_used", "n_concordant_pairs", "effect_hl_logit", "ci_low", "ci_high",
                      "ci_level_exact"])
pos = C.load("aim1_posthoc_spp1_positive_cells",
             ["sample", "patient", "class", "n_parent_cells", "n_label_cells_with_umi"],
             numeric=["n_parent_cells", "n_label_cells_with_umi"])

TARGETS = [("R1", "Myofibroblasts", "of stromal cells"),
           ("R4", "SPP1+ myeloid cells", "of myeloid cells"),
           ("R7", "Regulatory T cells", "of T cells")]
chip = {"R1": C.POP["Myofibroblasts"], "R4": C.POP["SPP1+"], "R7": C.POP["Tregs"]}

fig = C.fig_mm(W, H)
gs = fig.add_gridspec(3, 3, left=0.085, right=0.985, top=1 - 14 / H, bottom=24 / H,
                      hspace=0.80, wspace=0.50, height_ratios=[1.0, 0.30, 0.80])


def paired(ax, d, ycol_c="logit_case", ycol_n="logit_control", alpha=1.0, k_c=None, k_n=None, ls="-"):
    for r in d.itertuples():
        yn, yt = getattr(r, ycol_n), getattr(r, ycol_c)
        ax.plot([0, 1], [yn, yt], color=C.COL["grey"], lw=0.7, alpha=0.7 * alpha, zorder=1, ls=ls)
        zero_n = (k_n(r) == 0) if k_n else False
        zero_t = (k_c(r) == 0) if k_c else False
        ax.scatter(0, yn, s=24, marker=C.MARK["normal"], zorder=3, alpha=alpha,
                   facecolor="white" if zero_n else C.COL["normal"], edgecolor=C.COL["normal"], lw=1.0)
        ax.scatter(1, yt, s=24, marker=C.MARK["tumour"], zorder=3, alpha=alpha,
                   facecolor="white" if zero_t else C.COL["tumour"], edgecolor=C.COL["tumour"], lw=1.0)
    ax.set_xlim(-0.35, 1.35)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["normal", "tumour"])
    C.logit_ticks(ax, "y")


for j, (tid, pop, par) in enumerate(TARGETS):
    ax = fig.add_subplot(gs[0, j])
    d = pp[(pp.target_id == tid) & (pp.analysis == "primary") & pp.included]
    e = est[(est.target_id == tid) & (est.analysis == "primary") & (est.cohort == "SMC")]
    if d.empty or e.empty:
        C.fail(f"no primary rows for {tid} in composition tables")
    e = e.iloc[0]
    paired(ax, d, k_c=lambda r: r.k_case, k_n=lambda r: r.k_control)
    ax.set_ylim(*{"R1": (-9.8, 3.6), "R4": (-9.8, 6.8), "R7": (-6.4, 2.8)}[tid])
    ax.set_ylabel(f"{pop}, % {par}\n(logit scale; (k + 0.5)/(N + 1))" if j == 0 else "")
    ax.set_title(f"{tid}  {pop}", loc="left", fontsize=7.5, fontweight="bold",
                 bbox=dict(fc=chip[tid], ec="none", pad=1.8))
    n_used, n_tot = int(e.n_pairs_used), int(e.n_pairs_total)
    exc = pp[(pp.target_id == tid) & (pp.analysis == "primary") & ~pp.included]
    n_decl = int(pp[(pp.target_id == tid) & (pp.analysis == "primary")].patient.nunique())
    ax.set_xlabel(C.wrap(f"{n_used} of {n_decl} declared pairs used; {int(e.n_concordant_pairs)} higher in tumour", 30),
                  fontsize=7)
    C.panel(ax, "ABC"[j], x=-0.12 if j == 0 else -0.14, y=1.10)
    # legend for hollow markers (first panel only)
    if j == 0:
        ax.scatter([], [], marker="o", facecolor="white", edgecolor=C.COL["normal"], s=24, label="zero cells in sample")
        ax.legend(frameon=False, loc="upper left", handletextpad=0.2, borderaxespad=0.1, fontsize=7)
    notes = ""
    if len(exc):
        notes = "excluded: " + "; ".join(f"{r.patient} ({r.exclusion_reason})" for r in exc.itertuples())
    ax._excl = notes

    # forest strip
    fx = fig.add_subplot(gs[1, j])
    fx.errorbar(e.effect, 0, xerr=[[e.effect - e.ci_low], [e.ci_high - e.effect]], fmt="none", ecolor="black", lw=1.2,
                capsize=2.5)
    fx.scatter(e.effect, 0, s=30, marker="D", color="black", zorder=3)
    fx.axvline(0, color="black", lw=0.6)
    fx.set_ylim(-1, 1); fx.set_yticks([])
    fx.spines["left"].set_visible(False)
    lo = min(-0.5, e.ci_low - 0.5); hi = max(0.5, e.ci_high + 0.5)
    fx.set_xlim(lo, hi)
    fx.set_xlabel("Paired difference, tumour - normal (logit)\nHL estimate, exact interval")
    fx.text(0.5, 1.02, f"HL {e.effect:+.2f} [{e.ci_low:+.2f}, {e.ci_high:+.2f}]\n{C.ci_txt(e.ci_level_exact)} exact interval, n = {n_used} pairs",
            transform=fx.transAxes, fontsize=7, ha="center", va="bottom")
    fx.set_ylim(-1, 1.6)

# ---- row 3: notes and the R4 annex
ax1 = fig.add_subplot(gs[2, 0]); ax1.axis("off")
d1 = pp[(pp.target_id == "R1") & (pp.analysis == "primary") & pp.included]
n_zero = int((d1.k_control == 0).sum())
ax1.text(0, 1.0,
         C.wrap(f"R1 numerators per arm: {int(d1.k_control.min())}-{int(d1.k_control.max())} myofibroblasts in normal, "
                f"{int(d1.k_case.min())}-{int(d1.k_case.max())} in tumour; zero in {n_zero} of {len(d1)} normal samples "
                f"(hollow circles). The label is nearly absent from normal mucosa, so the logit magnitude "
                f"depends on the +0.5 continuity correction: read the direction, not the size. "
                f"These are fractions of recovered cells, not cell numbers.", 34),
         fontsize=7, va="top", ha="left", linespacing=1.25)
ax1.text(0, 0.18, C.wrap(getattr(fig.axes[0], "_excl", ""), 34), fontsize=7, va="top", ha="left", color=C.COL["grey"])

ax3 = fig.add_subplot(gs[2, 2]); ax3.axis("off")
e7 = est[(est.target_id == "R7") & (est.analysis == "primary")].iloc[0]
ax3.text(0, 1.0,
         C.wrap(f"R4: the normal-arm SPP1+ labelled cells carry no SPP1 transcript, which pulls the paired difference towards zero; the row is uninformative, not evidence against enrichment (D re-tabulates on transcript-carrying cells, post hoc). R7: {int(e7.n_concordant_pairs)} of {int(e7.n_pairs_used)} pairs higher in tumour. "
                f"No panel carries a verdict (stopped at C6). Lines join one patient's two samples.", 34),
         fontsize=7, va="top", ha="left", linespacing=1.25)

# R4 annex, lighter and dashed frame
axa = fig.add_subplot(gs[2, 1])
e4 = pp[(pp.target_id == "R4") & (pp.analysis == "primary")]
pats = e4.patient.tolist()
rows = []
for p in pats:
    t = pos[(pos.patient == p) & (pos["class"] == "Tumor")]
    n_ = pos[(pos.patient == p) & (pos["class"] == "Normal")]
    if len(t) == 1 and len(n_) == 1 and t.n_parent_cells.iloc[0] > 0 and n_.n_parent_cells.iloc[0] > 0:
        kt, Nt = t.n_label_cells_with_umi.iloc[0], t.n_parent_cells.iloc[0]
        kn, Nn = n_.n_label_cells_with_umi.iloc[0], n_.n_parent_cells.iloc[0]
        lg = lambda k, N: np.log(((k + .5) / (N + 1)) / (1 - (k + .5) / (N + 1)))
        rows.append((p, lg(kn, Nn), lg(kt, Nt), kn, kt))
ad = pd.DataFrame(rows, columns=["patient", "logit_control", "logit_case", "kn", "kt"])
paired(axa, ad, alpha=0.5, k_c=lambda r: r.kt, k_n=lambda r: r.kn, ls="--")
axa.set_ylim(-12.5, 3.6)
axa.set_ylabel("% of myeloid cells (logit)")
for s in axa.spines.values():
    s.set_visible(True); s.set_linestyle((0, (3, 2))); s.set_color(C.COL["grey"])
a = ann[ann.numerator.str.startswith("SPP1+ cells with")].iloc[0]
axa.text(0.5, 0.97, "post hoc, nominal,\nchanges no verdict", transform=axa.transAxes, fontsize=7, fontweight="bold", ha="center", va="top")
axa.set_title("Post-hoc annex to R4:\nSPP1+ cells with >= 1 SPP1 UMI", loc="left", fontsize=7.5, color="#555555")
axa.text(0.5, 0.015, f"HL {a.effect_hl_logit:+.2f} [{a.ci_low:+.2f}, {a.ci_high:+.2f}], {C.ci_txt(a.ci_level_exact)}\nexact; {int(a.n_concordant_pairs)} of {int(a.n_used)} higher in tumour",
         transform=axa.transAxes, fontsize=7, ha="center", va="bottom", color="#333333",
         bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.85))
C.panel(axa, "D", x=-0.14, y=1.14)

# R4 headline box (uninformative, not negative) placed in the primary R4 panel
for a_ in fig.axes:
    if a_.get_title(loc="left").startswith("R4"):
        a_.text(0.5, 0.97, "uninformative, not negative", transform=a_.transAxes, fontsize=7, fontweight="bold",
                ha="center", va="top", bbox=dict(fc="white", ec="black", lw=0.6, pad=1.5))

C.footer(fig, W, H, extra="Hodges-Lehmann (HL) pseudomedian of paired logit differences with exact Walsh-average interval; "
         "points are individual patients.")

# Shows: Paired per-patient SMC fractions (normal vs tumour, logit axis labelled in percent) for R1, R4, R7 with HL estimate and exact interval below each; D post-hoc R4 annex (SPP1-transcript-carrying cells).
# Methods:
# 1. Per-patient logit fractions are read from aim1_composition_per_patient (primary rows, included pairs only).
# 2. Lines join the normal and tumour sample of one patient; hollow markers mark a zero numerator.
# 3. The strip under each panel plots effect, ci_low, ci_high and the exact level from aim1_composition_estimates.
# 4. Annex D takes SPP1-UMI-carrying cell counts per sample from aim1_posthoc_spp1_positive_cells and its HL from aim1_posthoc_r4_restricted.
# 5. Nothing is re-estimated; text numbers are read from the tables at run time.
C.save(fig, "fig2_composition_smc.png")
