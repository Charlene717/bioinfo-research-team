#!/usr/bin/env python
"""Figure 3 - Aim 1 expression targets R3, R5b, R9 in SMC (post-data deviation analysis A3).

Run from the project root:  python figures/scripts/fig3_expression_smc.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib.pyplot as plt
import numpy as np
import _common as C

W, H = 180, 168

g = C.load("aim1_expression_per_gene",
           ["target_id", "version", "contrast", "model", "gene", "log2FC", "ci_low_log2fc", "ci_high_log2fc"],
           numeric=["log2FC", "ci_low_log2fc", "ci_high_log2fc"])
t = C.load("aim1_expression_targets",
           ["target_id", "version", "is_verdict_version", "n_complete_pairs", "score_pairs_up", "score_pairs_down",
            "n_pairs_scored", "normal_groups_scored", "normal_groups_zero_umi", "single_gene",
            "stress_adjusted_spp1_log2fc"],
           numeric=["n_complete_pairs", "score_pairs_up", "score_pairs_down", "n_pairs_scored",
                    "normal_groups_scored", "normal_groups_zero_umi", "stress_adjusted_spp1_log2fc"],
           boolean=["is_verdict_version"])

SPEC = [("R3", "all_stromal", "Stromal cells", "CAF-activation genes", 0),
        ("R5b", "all_myeloid", "Myeloid cells", "SPP1-TAM genes", 1),
        ("R9", "cd8_t_cells", "CD8+ T cells", "checkpoint genes", 2)]
X0 = [20, 80, 140]; AW = 38; ROW = 9.0; TOP = 32.0
fig = C.fig_mm(W, H)
MAIN = dict(color=C.COL["tumour"], marker="s", s=22, zorder=3)


def axmm(x, ytop, w, h):
    return fig.add_axes([x / W, 1 - (ytop + h) / H, w / W, h / H])


def forest(ax, genes, d, xlim):
    n = len(genes)
    for i, gene in enumerate(genes):
        y = n - 1 - i
        for model, off, filled in (("main", .17, True), ("stress_adjusted", -.17, False)):
            r = d[(d.model == model) & (d.gene == gene)]
            if r.empty:
                continue
            r = r.iloc[0]
            ax.plot([r.ci_low_log2fc, r.ci_high_log2fc], [y + off] * 2, color=C.COL["tumour"], lw=1.1,
                    alpha=1 if filled else 0.65, ls="-" if filled else (0, (2, 1)))
            ax.scatter(r.log2FC, y + off, s=22, marker="s" if filled else "D", zorder=3,
                       facecolor=C.COL["tumour"] if filled else "white", edgecolor=C.COL["tumour"], lw=1.0)
    ax.axvline(0, color="black", lw=0.6)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_yticks(range(n)); ax.set_yticklabels([x for x in genes][::-1], style="italic")
    ax.set_xlim(*xlim)


for tid, ver, comp, lab, j in SPEC:
    x0 = X0[j]
    d = g[(g.target_id == tid) & (g.version == ver) & g.model.isin(["main", "stress_adjusted"])]
    if d.empty:
        C.fail(f"no main/stress_adjusted rows for {tid}/{ver} in aim1_expression_per_gene")
    tr = t[(t.target_id == tid) & (t.version == ver)]
    if tr.empty:
        C.fail(f"no row for {tid}/{ver} in aim1_expression_targets")
    tr = tr.iloc[0]
    genes = list(dict.fromkeys(d[d.model == "main"].gene))
    chip = {"R3": C.POP["Myofibroblasts"], "R5b": C.POP["SPP1+"], "R9": C.POP["Tregs"]}[tid]
    if tid == "R5b":
        sp = "SPP1"
        rest = [x for x in genes if x != sp]
        axs = axmm(x0, TOP, AW, 10)
        ax = axmm(x0, TOP + 14, AW, ROW * len(rest))
        xlim = (-0.5, 4.5)
        r1 = d[(d.model == "main") & (d.gene == sp)].iloc[0]
        r2 = d[(d.model == "stress_adjusted") & (d.gene == sp)].iloc[0]
        axs.set_xlim(*xlim); axs.set_ylim(0, 1); axs.set_yticks([0.5]); axs.set_yticklabels([sp], style="italic")
        axs.axvline(0, color="black", lw=0.6)
        for yy, rr, mk in ((0.68, r1, "main"), (0.30, r2, "adj")):
            if rr.log2FC > 0:
                axs.annotate("", xy=(xlim[1] - 0.05, yy), xytext=(0.15, yy),
                             arrowprops=dict(arrowstyle="-|>", lw=1.1, color=C.COL["tumour"],
                                             ls="-" if mk == "main" else (0, (2, 1))))
        axs.text(2.0, 0.5, "", fontsize=7)
        axs.set_xticks([])
        axs.spines["bottom"].set_visible(False)
        axs.text(0.5, 1.10, f"direction only (axis capped); {int(tr.normal_groups_zero_umi)} of {int(tr.normal_groups_scored)}\nnormal pseudobulks have 0 SPP1 UMI", transform=axs.transAxes,
                 fontsize=7, ha="center", va="bottom", fontweight="bold")
        forest(ax, rest, d, xlim)
        ttl_ax = axs
        nz = f"{int(tr.normal_groups_zero_umi)} of {int(tr.normal_groups_scored)}"
        note = (f"SPP1: zero baseline, size not quoted; up in tumour in both models. "
                f"SPP1 higher in tumour in {int(tr.score_pairs_up)} of {int(tr.n_pairs_scored)} pairs.")
        note_y = TOP + 14 + 45 + 14
        kn = f"Gene-set score higher in tumour in {int(tr.score_pairs_up)} of {int(tr.n_pairs_scored)} pairs."
    else:
        ax = axmm(x0, TOP + 14, AW, ROW * len(genes))
        xlim = (-1, 10.2) if tid == "R3" else (-0.8, 4.6)
        forest(ax, genes, d, xlim)
        ttl_ax = ax
        note = ""
        note_y = TOP + 14 + 45 + 14
        kn = (f"Gene-set score higher in tumour in {int(tr.score_pairs_up)} of {int(tr.n_pairs_scored)} pairs "
              f"(patient level; set score, not per gene).")
    ax.set_xlabel("log2 fold change, tumour vs normal", fontsize=7)
    fig.text((x0 - 14) / W, 1 - 3 / H, "ABC"[j], fontsize=10, fontweight="bold", va="top")
    fig.text((x0 - 4) / W, 1 - 4 / H, f"{tid}  {comp}", fontsize=7.5, fontweight="bold", va="top",
             bbox=dict(fc=chip, ec="none", pad=1.6))
    fig.text((x0 - 4) / W, 1 - 11 / H, f"{lab}; {int(tr.n_complete_pairs)} complete pairs", fontsize=7, va="top")
    txt = (C.wrap(note, 34) + "\n\n" if note else "") + C.wrap(kn, 34)
    fig.text((x0 - 14) / W, 1 - note_y / H, txt, fontsize=7, va="top", linespacing=1.25)

# legend
lx = fig.add_axes([20 / W, 1 - 22 / H, 150 / W, 5 / H]); lx.axis("off"); lx.set_xlim(0, 150); lx.set_ylim(0, 5)
lx.scatter([2], [2.5], marker="s", s=22, color=C.COL["tumour"]); lx.text(5, 2.5, "main model (patient + class)", va="center", fontsize=7)
lx.scatter([40], [2.5], marker="D", s=22, facecolor="white", edgecolor=C.COL["tumour"], lw=1.0)
lx.text(43, 2.5, "stress-adjusted model (+ stress score)", va="center", fontsize=7)

fig.text(4 / W, 1 - 142 / H, C.wrap(
    "Points: unshrunken log2 fold change of paired pseudobulk (sum of UMI per patient x class x population), PyDESeq2 Wald; "
    "bars: 95% Wald interval, not adjusted for the several genes shown. Only the pre-specified genes of each set are drawn; "
    "annex genes are in results/tables/aim1_expression_per_gene.tsv. Fold changes here are model estimates; the "
    "patient-level counts (k of n pairs) are the distribution-free companion.", 125),
    fontsize=7, va="top", linespacing=1.25)
C.footer(fig, W, H)

# Shows: Per-gene unshrunken log2 fold change with 95% Wald interval, main vs stress-adjusted model, for R3 (stromal), R5b (myeloid; SPP1 direction only) and R9 (CD8+ T cells), SMC, with k of n pairs.
# Methods:
# 1. Per-gene log2FC and Wald bounds (main and stress_adjusted rows) are read from aim1_expression_per_gene, verdict versions only.
# 2. R5b SPP1 is drawn as an arrow (direction) on a capped axis; its size is not printed because normals have zero UMI.
# 3. Pairs up/down and the zero-UMI normal count come from aim1_expression_targets (patient-level companion columns).
# 4. No statistic is recomputed; the per-gene k of n is not in the tables, so only the gene-set score k of n is shown.
C.save(fig, "fig3_expression_smc.png")
