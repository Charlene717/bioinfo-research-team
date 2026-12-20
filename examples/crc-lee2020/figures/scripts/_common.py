"""Shared helpers for the figure scripts (imported, never run directly).

Rules enforced here: matplotlib only (Agg), reads only results/tables/*.tsv and
data/processed/sample_sheet.tsv, never recomputes a statistic, one palette for every figure.
"""
import os
import sys
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "results" / "tables"
OUT = ROOT / "figures" / "output"
MM = 1 / 25.4

# ---- Okabe-Ito, one colour per condition / population in every figure -----------------------
COL = {
    "normal": "#0072B2",   # blue,       marker o
    "tumour": "#D55E00",   # vermillion, marker s   (tumour core)
    "border": "#E69F00",   # orange,     marker D
    "black": "#000000",
    "grey": "#7F7F7F",
    "lightgrey": "#D9D9D9",
    "stop": "#000000",
}
MARK = {"normal": "o", "tumour": "s", "border": "D"}
# Population chips (light fills behind a black label; never the only encoding)
POP = {"Myofibroblasts": "#66C2A5", "SPP1+": "#E3B6D3", "Tregs": "#F7F08A", "other": "#E6E6E6"}
POP_LABEL = {
    "Myofibroblasts": "Myofibroblasts (of stromal cells)",
    "SPP1+": "SPP1+ myeloid cells (of myeloid cells)",
    "Regulatory T cells": "Regulatory T cells (of T cells)",
}

FOOT_MAIN = ("Pre-registered result: stopped at control C6 (no verdict). "
             "Panels show a post-data deviation analysis (A3).")
FOOT_AIM3 = FOOT_MAIN[:-1] + "; Aim 3: exploratory, hypothesis only."


def setup_style():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
        "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "axes.spines.top": False, "axes.spines.right": False,
        "pdf.fonttype": 42, "svg.fonttype": "none",
        "savefig.dpi": 300, "figure.dpi": 100,
    })


def fail(msg):
    sys.exit(f"ERROR ({Path(sys.argv[0]).name}): {msg}")


def load(name, required=(), numeric=(), boolean=(), path=None):
    """Read a TSV as text (so 'NA' labels survive), check columns, coerce numeric / bool columns."""
    p = Path(path) if path else TABLES / f"{name}.tsv"
    if not p.exists():
        fail(f"missing table {p.relative_to(ROOT)}")
    df = pd.read_csv(p, sep="\t", dtype=str, keep_default_na=False)
    miss = [c for c in required if c not in df.columns]
    if miss:
        fail(f"table {p.relative_to(ROOT)} lacks column(s): {', '.join(miss)}")
    for c in numeric:
        if c not in df.columns:
            fail(f"table {p.relative_to(ROOT)} lacks numeric column: {c}")
        df[c] = pd.to_numeric(df[c].replace({"NA": np.nan, "": np.nan}), errors="coerce")
    for c in boolean:
        if c not in df.columns:
            fail(f"table {p.relative_to(ROOT)} lacks boolean column: {c}")
        df[c] = df[c].str.strip().str.lower().map({"true": True, "false": False})
    return df


def load_sheet(required=()):
    return load("sample_sheet", required=required, path=ROOT / "data" / "processed" / "sample_sheet.tsv")


def fig_mm(w, h):
    setup_style()
    return plt.figure(figsize=(w * MM, h * MM))


def panel(ax, letter, x=-0.02, y=1.02, fig=None):
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=10, fontweight="bold",
            va="bottom", ha="right")


def panel_fig(fig, letter, x_mm, y_mm, w, h):
    """Panel letter at absolute mm position (from top-left) of the figure."""
    fig.text(x_mm / w, 1 - y_mm / h, letter, fontsize=10, fontweight="bold", va="top", ha="left")


def footer(fig, w, h, aim3=False, extra=None):
    txt = FOOT_AIM3 if aim3 else FOOT_MAIN
    fig.text(4 / w, 3 / h, txt, fontsize=7, ha="left", va="bottom", color="black")
    if extra:
        fig.text(4 / w, 7.5 / h, extra, fontsize=7, ha="left", va="bottom", color="black")


def wrap(s, width):
    return "\n".join(textwrap.wrap(s, width))


def logit_ticks(ax, axis="y", pcts=(0.1, 1, 5, 20, 50, 80, 95, 99)):
    t = [np.log(p / 100 / (1 - p / 100)) for p in pcts]
    lab = [f"{p:g}" for p in pcts]
    if axis == "y":
        ax.set_yticks(t); ax.set_yticklabels(lab)
    else:
        ax.set_xticks(t); ax.set_xticklabels(lab)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=300)
    plt.close(fig)
    print(f"wrote figures/output/{name}")


def ci_txt(level):
    return f"{100 * float(level):.1f}%".replace(".0%", "%")
