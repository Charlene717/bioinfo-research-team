"""Helpers for the aim summaries (`results/summary/aim-1.md`, `aim-2.md`).

Rule for both summaries: **every number is injected from a results table**; nothing is typed. Sentences
that need human judgement are emitted as clearly marked templates filled from the verdict / consistency
label, never as free interpretation (the analyst's instruction and `docs/analysis-conventions.md`).
"""
from __future__ import annotations

import pandas as pd

from .common import md_table as _md_table


def md_table(df: pd.DataFrame, floatfmt: str = "{:.4g}") -> str:
    """`common.md_table` with cell contents escaped so that a `|` inside a cell cannot split a column."""
    if df is None or len(df) == 0:
        return "_no rows_"
    safe = df.copy()
    for c in safe.columns:
        if safe[c].dtype == object or str(safe[c].dtype).startswith("str"):
            safe[c] = safe[c].astype(str).str.replace("|", r"\|", regex=False)
    return _md_table(safe, floatfmt=floatfmt)

TEMPLATE_MARK = "**[TEMPLATE - filled from the verdict label; a human must confirm the wording]**"

LEDGER_BY_VERDICT = {
    "reproduced": ("supports", "the paper's direction is reproduced at the patient level in this cohort"),
    "not reproduced": ("contradicts", "the data do not show the reported direction at the patient level"),
    # round 2, R2: R10/R11 are across TUMOURS, not pairs; the bar is the usable-tumour minimum
    "inconclusive (underpowered by design)": ("inconclusive",
                                              "fewer usable samples than the pre-specified minimum (for "
                                              "R10/R11: fewer than 20 usable tumours, 19 of 23)"),
    "inconclusive (underpowered)": ("inconclusive", "the interval is compatible with both directions"),
    "inconclusive (nominal only)": ("inconclusive", "nominal result that does not survive the family's BH"),
    "inconclusive (transform-sensitive)": ("inconclusive", "the co-primary count model disagrees in sign"),
    "inconclusive (estimator-sensitive)": ("inconclusive", "the precision-weighted estimate disagrees in sign"),
    "inconclusive (stress-sensitive)": ("inconclusive", "the stress-adjusted model does not meet the set rule"),
    "inconclusive (control failed)": ("inconclusive", "a gating control failed for this compartment"),
    "not testable": ("inconclusive", "the label or variable does not exist in this cohort"),
    "not testable as a test of qi2022fap": ("inconclusive", "the FAP gate failed; descriptive correlation only"),
}

ALTERNATIVES_BY_TARGET = {
    "R1": "label definition (Qi 2022's MFAP5+ myofibroblasts are higher in adjacent normal); pericyte / "
          "smooth-muscle contamination of the Myofibroblasts label; dissociation yield of stromal cells",
    "R3": "fibroblast mass rather than activation state; ambient collagen; dissociation stress",
    "R4": "power (the SMC normal myeloid compartment holds ~37 cells per sample); ambient SPP1 from "
          "malignant epithelium; annotation failure (Unknown share)",
    "R5b": "ambient SPP1 from tumour epithelium (control C3); myeloid composition shift rather than "
           "per-cell expression",
    "R7": "FOXP3 detection sparsity and activated conventional CD4 T cells inside the Treg label; "
          "T-cell recovery differences between tumour and normal",
    "R9": "the Treg fraction shift itself (hence the CD8-restricted version); exhaustion markers induced "
          "by dissociation; CD8 recovery differences",
    "R10": "shared sample-level yield, annotation-failure and doublet rate moving both fractions together; "
           "tumour purity",
    "R11": "as R10, plus the FAP+ fibroblast / Myofibroblasts label correspondence",
    "R6": "the label exists only in KUL3, so an absence in SMC is annotation, not biology",
    "R2": "pericyte / smooth-muscle contamination of the Myofibroblasts label",
    "R5a": "ambient SPP1; APOE is shared with normal fibroblasts and resident macrophages",
    "R8": "FOXP3 sparsity in 3' data; activation-inducible genes shared with conventional CD4 T cells",
}

DISCRIMINATING_BY_TARGET = {
    "R1": "an independent cohort with harmonised fibroblast annotation; spatial transcriptomics or "
          "multiplex IHC quantifying myofibroblasts per unit area",
    "R3": "laser-capture or spatial profiling of tumour vs normal stroma; protein-level FAP staining",
    "R4": "a cohort with deeper myeloid recovery (sorted myeloid scRNA-seq); ambient correction on the raw "
          "matrices (CellBender) before counting",
    "R5b": "SPP1 protein / RNAscope in macrophages; ambient-corrected counts",
    "R7": "FOXP3 protein staining or a Treg-sorted assay; TCR or methylation-based Treg quantification",
    "R9": "CD8 exhaustion protein panel (PD-1, TIM-3) or functional assay; spatial co-localisation",
    "R10": "spatial transcriptomics or multiplex IHC scoring triads per field; an independent cohort with "
           "harmonised annotation",
    "R11": "the same, plus FAP protein staining to anchor the fibroblast label",
    "R6": "a cohort whose annotation separates the myeloid states, or re-annotation of SMC (excluded here)",
    "R2": "co-staining of ACTA2 with RGS5 / DES to separate myofibroblasts from pericytes and smooth muscle",
    "R5a": "TREM2 / APOC1 protein co-staining with SPP1",
    "R8": "FOXP3 protein staining; demethylation of the TSDR region",
}


def qualify_verdict(verdict: str, deviation: bool) -> str:
    """Print a verdict with its amendment-3 qualifier (round 1, Major 1(c)).

    In deviation mode no label may appear unqualified: "reproduced" becomes
    "reproduced (deviation analysis A3)", a KUL3 "directionally consistent" becomes
    "directionally consistent (A3)". In pre-registered mode the label is returned unchanged.
    """
    v = str(verdict).strip()
    if not deviation or not v:
        return v
    if v.endswith(")") and "A3" in v:
        return v
    return f"{v} (deviation analysis A3)" if v == "reproduced" else f"{v} (A3)"


def ledger_row(target_id: str, verdict: str, deviation: bool = False) -> dict:
    key = str(verdict).strip()
    bucket, reason = LEDGER_BY_VERDICT.get(key, ("inconclusive", "verdict label not recognised"))
    if deviation:
        # round 1, Major 1(c): no unqualified "yes" / "reproduced" anywhere in the ledger
        mark = "yes (deviation analysis A3)"
        if bucket == "supports":
            reason = ("the paper's direction is seen in the post-data deviation analysis (A3); not a "
                      "pre-registered reproduction")
        else:
            reason = f"{reason} (post-data deviation analysis A3; the pre-registered result is no verdict)"
    else:
        mark = "yes"
    return {"supports": mark if bucket == "supports" else "",
            "contradicts": mark if bucket == "contradicts" else "",
            "inconclusive": mark if bucket == "inconclusive" else "",
            "most_likely_reason": reason,
            "alternative_explanations": ALTERNATIVES_BY_TARGET.get(target_id, ""),
            "discriminating_next_step": DISCRIMINATING_BY_TARGET.get(target_id, "")}


def select(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    return df[[c for c in columns if c in df.columns]].copy()
