"""Aim 3b: the normal -> border -> core ordered trend in KUL3 (plan §7.6 3b).

Page's L is the ONE named test (config: aim3.trend_test.method = page_L); it is treated as a summary
statistic, not as evidence, and is reported with its minimum attainable p at the realised number of triples.
Pure functions only.
"""
from __future__ import annotations

import itertools
import math

import numpy as np
import pandas as pd
import scipy.stats as sstats


def within_patient_ranks(values: np.ndarray) -> np.ndarray:
    """Ranks 1..k within each patient (rows = patients, columns = the k ordered classes)."""
    v = np.asarray(values, float)
    return np.apply_along_axis(sstats.rankdata, 1, v)


def page_l_statistic(values: np.ndarray) -> float:
    """L = sum_j j * R_j with the classes in the PREDICTED order (columns given in that order)."""
    r = within_patient_ranks(values)
    j = np.arange(1, r.shape[1] + 1, dtype=float)
    return float(np.sum(j * r.sum(axis=0)))


def page_l_exact(values: np.ndarray, max_enumerate_cells: int = 2_000_000) -> dict:
    """Exact one-sided p of Page's L by enumerating all (k!)^n within-patient rank orders.

    n = 5 triples gives 6**5 = 7776 orders, so the exact null is cheap. Returns the statistic, the p, the
    minimum attainable p at this n and k, and the number of enumerated orders. With more orders than
    `max_enumerate_cells` the p is returned as NaN rather than approximated (the plan names no fallback).
    """
    v = np.asarray(values, float)
    n, k = v.shape
    out = {"page_L": page_l_statistic(v), "n_triples": int(n), "k_classes": int(k),
           "p_one_sided_exact": float("nan"), "p_min_attainable": float("nan"), "n_orders": 0,
           "method": "page_L exact enumeration"}
    if n == 0:
        return out
    perms = list(itertools.permutations(range(1, k + 1)))
    total = len(perms) ** n
    out["n_orders"] = int(total)
    if total > max_enumerate_cells:
        out["method"] = "page_L (null not enumerated: too many orders)"
        return out
    j = np.arange(1, k + 1, dtype=float)
    per_patient = np.array([float(np.sum(j * np.array(p, float))) for p in perms])
    dist = np.zeros(1)
    for _ in range(n):                                   # exact convolution of the per-patient L values
        dist = np.add.outer(dist, per_patient).ravel()
    l_max = float(per_patient.max() * n)
    out["p_one_sided_exact"] = float(np.mean(dist >= out["page_L"] - 1e-9))
    out["p_min_attainable"] = float(np.mean(dist >= l_max - 1e-9))
    out["page_L_max"] = l_max
    return out


def monotone_counts(values: np.ndarray) -> dict:
    """Patients whose three values are strictly monotone in the predicted order, and the reverse count."""
    v = np.asarray(values, float)
    if v.size == 0:
        return {"n_patients": 0, "n_monotone_increasing": 0, "n_monotone_decreasing": 0, "n_other": 0}
    inc = int(np.sum(np.all(np.diff(v, axis=1) > 0, axis=1)))
    dec = int(np.sum(np.all(np.diff(v, axis=1) < 0, axis=1)))
    return {"n_patients": int(v.shape[0]), "n_monotone_increasing": inc, "n_monotone_decreasing": dec,
            "n_other": int(v.shape[0] - inc - dec)}


def support_3b(counts: dict, min_monotone: int, border_above_core: int) -> tuple[str, str]:
    """Plan §7.6 3b: support iff a monotone normal < border < core ordering in >= `min_monotone` of the
    patients; contradict if there is no consistent ordering or border > core; otherwise inconclusive."""
    n_inc = int(counts.get("n_monotone_increasing", 0))
    n = int(counts.get("n_patients", 0))
    if n == 0:
        return "not run", "no complete triple"
    if n_inc >= int(min_monotone):
        return "support", f"{n_inc} of {n} patients show a monotone normal < border < core ordering"
    if int(border_above_core) > n / 2:
        return "contradict", f"border exceeds core in {border_above_core} of {n} patients"
    if n_inc == 0 and counts.get("n_monotone_decreasing", 0) == 0:
        return "contradict", "no patient shows a consistent ordering in either direction"
    return "inconclusive", (f"{n_inc} of {n} patients monotone, below the pre-specified "
                            f"{min_monotone} of {n}")


def min_attainable_note(res: dict) -> str:
    p_min = res.get("p_min_attainable", float("nan"))
    if not np.isfinite(p_min):
        return "minimum attainable p not computable"
    return (f"minimum attainable one-sided p at n = {res.get('n_triples')} triples and "
            f"k = {res.get('k_classes')} classes is {p_min:.5g} "
            f"(= (1/{math.factorial(int(res.get('k_classes', 3)))})^{res.get('n_triples')})")


def border_content_note(content: pd.DataFrame) -> str:
    """What the 3b tumour-content table can and cannot show (stats-audit round 2, A2). Pure.

    `frac_cells_with_CMS_subtype` is 0 in every border sample by annotation construction (CMS labels exist
    only in Tumor samples), so it is not a malignant share; `frac_epithelial` mixes normal and malignant
    epithelium. The colonocyte score is the only usable proxy. Descriptive reading (no threshold of the plan):
    a border piece is "tumour-like" when its score is below 0 and nearer the same patient's tumour score than
    its normal score, otherwise "intermediate".
    """
    if content is None or content.empty:
        return ""
    df = content.copy()
    if "patient" not in df.columns:
        df["patient"] = df["sample"].astype(str).str.rsplit("-", n=1).str[0]
    score = "colonocyte_terminal_score"
    border = df[df["class"].astype(str) == "Border"]
    cms_zero = ("frac_cells_with_CMS_subtype" in border.columns
                and bool((pd.to_numeric(border["frac_cells_with_CMS_subtype"], errors="coerce").fillna(0) == 0).all()))
    tumour_like, intermediate, missing = [], [], []
    for _, b in border.iterrows():
        v = pd.to_numeric(pd.Series([b.get(score)]), errors="coerce").iloc[0]
        same = df[df.patient == b.patient]
        t = pd.to_numeric(same.loc[same["class"] == "Tumor", score], errors="coerce")
        n = pd.to_numeric(same.loc[same["class"] == "Normal", score], errors="coerce")
        if not np.isfinite(v):
            missing.append(str(b["sample"]))
            continue
        tv = float(t.iloc[0]) if len(t) and np.isfinite(t.iloc[0]) else np.nan
        nv = float(n.iloc[0]) if len(n) and np.isfinite(n.iloc[0]) else np.nan
        near_t = (np.isfinite(tv) and np.isfinite(nv) and abs(v - tv) < abs(v - nv))
        (tumour_like if (v < 0 and near_t) else intermediate).append(f"{b['sample']} ({v:.2f})")
    parts = []
    parts.append("CMS share is 0 in every border sample by annotation construction (CMS labels exist only in "
                 "tumour samples) and is not a malignant share" if cms_zero else
                 "CMS share is not a malignant share outside tumour samples")
    parts.append("frac_epithelial mixes normal and malignant epithelium")
    txt = "; ".join(parts) + ". "
    txt += (f"The colonocyte score is tumour-like in {', '.join(tumour_like) or 'no border piece'}"
            f" and intermediate in {', '.join(intermediate) or 'none'}"
            + (f"; it is NA in {', '.join(missing)}" if missing else "")
            + " (descriptive reading: below 0 and nearer the same patient's tumour value than its normal "
              "value). The myofibroblast ordering therefore cannot be distinguished from a dose of tumour "
              "tissue in the border piece.")
    return txt
