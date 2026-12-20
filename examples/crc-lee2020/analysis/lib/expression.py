"""Expression-target machinery for R3, R5b and R9 (plan §7.2, §7.4.2), shared by scripts 14 and 23.

Pseudobulk = sum of raw UMI over the cells of a (patient x class x population) group, as built by
analysis/04. A patient contributes only if BOTH groups of the contrast pass the 20-cell minimum (the
`~ patient + class` design is otherwise rank-deficient).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import stats as S
from .aim import (all_genes, cp10k, declared_pairs, filter_low_count, gene_filter_params,
                  load_pseudobulk_genes, resolve_gene_set, run_deseq2, score_gene_set)

CASE_CLASS = {"tumour_vs_normal": "Tumor", "border_vs_normal": "Border"}


def select_groups(groups: pd.DataFrame, level: str, population: str) -> pd.DataFrame:
    sel = groups[(groups.level == level) & (groups.population == population)]
    return sel


def complete_pairs(groups: pd.DataFrame, sheet: pd.DataFrame, cohort: str, contrast: str, level: str,
                   population: str, min_cells: int) -> tuple[list[dict], list[dict]]:
    """(complete, all) pair records with both members' group ids and cell counts."""
    sel = select_groups(groups, level, population).set_index("sample")
    out_all, out_ok = [], []
    for p in declared_pairs(sheet, cohort, contrast):
        a, b = p["sample_case"], p["sample_control"]
        rec = {"patient": p["patient"], "sample_case": a, "sample_control": b,
               "group_case": str(sel.loc[a, "group_id"]) if a in sel.index else "",
               "group_control": str(sel.loc[b, "group_id"]) if b in sel.index else "",
               "n_cells_case": int(sel.loc[a, "n_cells"]) if a in sel.index else 0,
               "n_cells_control": int(sel.loc[b, "n_cells"]) if b in sel.index else 0,
               "passes_min200_both": bool(p["passes_min200_case"] and p["passes_min200_control"])}
        rec["complete"] = bool(rec["group_case"] and rec["group_control"] and rec["passes_min200_both"]
                               and rec["n_cells_case"] >= min_cells and rec["n_cells_control"] >= min_cells)
        out_all.append(rec)
        if rec["complete"]:
            out_ok.append(rec)
    return out_ok, out_all


def class_contrast_de(cohort: str, cfg: dict, groups: pd.DataFrame, pairs: list[dict], contrast: str,
                      stress_scores: pd.Series | None = None, n_cpus: int = 1) -> dict:
    """Paired `~ patient + class` (or `~ patient + stress + class`) PyDESeq2 contrast on pseudobulks.

    Size factors and dispersions are estimated on the full filtered gene matrix given here; BH within the
    frozen gene set is applied afterwards by the caller (plan §7.2).
    """
    out = {"results": pd.DataFrame(), "na_genes": [], "design": "", "n_complete_pairs": len(pairs),
           "note": "", "n_genes_after_filter": 0, "metadata": pd.DataFrame()}
    if len(pairs) < 2:
        out["note"] = f"{len(pairs)} complete pairs; model not fitted"
        return out
    case_class = CASE_CLASS[contrast]
    cols, rows = [], []
    for p in pairs:
        for gid, cls, sample in ((p["group_case"], case_class, p["sample_case"]),
                                 (p["group_control"], "Normal", p["sample_control"])):
            cols.append(gid)
            row = {"group_id": gid, "patient": p["patient"], "sample": sample, "class": cls}
            if stress_scores is not None:
                row["stress"] = float(stress_scores.get(sample, np.nan))
            rows.append(row)
    md = pd.DataFrame(rows).set_index("group_id")
    if stress_scores is not None and md["stress"].isna().any():
        out["note"] = ("stress score missing for a contributing sample; the stress-adjusted model cannot be "
                       "fitted (plan §7.4.2 row 5 -> set rule not met)")
        return out
    counts = load_pseudobulk_genes(cohort, all_genes(cohort), group_ids=cols).fillna(0).round().astype(int)
    min_count, min_samples = gene_filter_params(cfg)
    counts = filter_low_count(counts, min_count, min_samples)
    out["n_genes_after_filter"] = int(counts.shape[0])
    if counts.empty:
        out["note"] = (f"no gene passes the frozen low-count filter ({cfg['de']['gene_filter']}) with "
                       f"{len(cols)} pseudobulk columns")
        return out
    md = md.loc[list(counts.columns)]
    md["class"] = pd.Categorical(md["class"], categories=["Normal", case_class])
    md["patient"] = md["patient"].astype(str)
    design = (str(cfg["de"]["designs"]["stress_adjusted"]) if stress_scores is not None
              else str(cfg["de"]["designs"]["paired_class"]))
    try:
        res = run_deseq2(counts, md[[c for c in ("patient", "stress", "class") if c in md.columns]],
                         design=design, contrast=["class", case_class, "Normal"], de_cfg=cfg["de"],
                         n_cpus=n_cpus)
    except Exception as exc:
        out["note"] = f"model could not be fitted: {type(exc).__name__}: {exc}"
        out["design"] = design
        return out
    out.update({"results": res["results"], "na_genes": res["na_genes"], "design": design, "metadata": md,
                "note": f"{len(pairs)} complete pairs, {counts.shape[0]} genes after the low-count filter"})
    return out


def paired_set_score(cohort: str, cfg: dict, groups: pd.DataFrame, pairs: list[dict], set_name: str,
                     genes: list[str] | None = None) -> dict:
    """Paired HL estimate and exact interval of a gene-set score (descriptive effect for R3 / R9).

    `genes` overrides the configured set, which is how R5b gets a patient-level, distribution-free
    companion to its model-based SPP1 log2FC (audit round 1, Major 3): the same score machinery on the
    single gene. `score_pairs_up` / `score_pairs_down` are the k of n pairs in each direction; they are
    descriptive and are inputs to no verdict rule.
    """
    ids = [p["group_case"] for p in pairs] + [p["group_control"] for p in pairs]
    gene_list = list(genes) if genes is not None else resolve_gene_set(cfg, set_name)
    sc = score_gene_set(cohort, ids, gene_list, groups, set_name=set_name)
    d = np.array([float(sc["score"].get(p["group_case"], np.nan)) - float(sc["score"].get(p["group_control"], np.nan))
                  for p in pairs], float)
    d = d[np.isfinite(d)]
    ci = S.walsh_interval(d) if len(d) else {"ci_low": np.nan, "ci_high": np.nan, "ci_level_exact": np.nan}
    test = S.wilcoxon_exact(d, seed=int(cfg["seed"])) if len(d) else {"p": np.nan, "test_used": "none"}
    return {"score_hl": S.hodges_lehmann(d) if len(d) else np.nan, "score_ci_low": ci["ci_low"],
            "score_ci_high": ci["ci_high"], "score_ci_level": ci["ci_level_exact"],
            "score_p_exact": test["p"], "n_pairs_scored": int(len(d)),
            "score_pairs_up": int(np.sum(d > 0)), "score_pairs_down": int(np.sum(d < 0)),
            "genes_missing": ",".join(sc["genes_missing"]), "per_group_scores": sc["score"]}


def subtype_decomposition(cohort: str, cfg: dict, groups: pd.DataFrame, pairs: list[dict], parent: str,
                          genes: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split each gene's compartment-level change into composition shift vs within-population change.

    Weights p_s are the subtype's share of the compartment's UMI; e_s is the gene's CP10K in that
    subtype's pseudobulk, so E = sum_s p_s e_s holds exactly for the compartment pseudobulk
    (`docs/analysis-conventions.md`; plan §7.2 R9).
    Returns (per-gene decomposition, per-sample subtype composition of the compartment pseudobulk).
    """
    sub = groups[(groups.level == "Cell_subtype") & (groups.parent_cell_type == parent)]
    if sub.empty:
        return pd.DataFrame(), pd.DataFrame()
    ids = list(sub.group_id)
    raw = load_pseudobulk_genes(cohort, genes, group_ids=ids)
    expr = cp10k(raw, groups, log1p=False)                       # CP10K, additive in UMI share
    meta = sub.set_index("group_id")
    totals = meta["total_umi"].astype(float)
    comp_rows, dec_rows = [], []
    for p in pairs:
        for role, sample in (("case", p["sample_case"]), ("control", p["sample_control"])):
            gid = [g for g in ids if meta.loc[g, "sample"] == sample]
            tot = float(totals[gid].sum())
            for g in gid:
                comp_rows.append({"cohort": cohort, "patient": p["patient"], "role": role, "sample": sample,
                                  "parent_cell_type": parent, "subtype": str(meta.loc[g, "population"]),
                                  "n_cells": int(meta.loc[g, "n_cells"]),
                                  "umi_share_of_compartment": float(totals[g]) / tot if tot > 0 else np.nan})
        gid_t = [g for g in ids if meta.loc[g, "sample"] == p["sample_case"]]
        gid_n = [g for g in ids if meta.loc[g, "sample"] == p["sample_control"]]
        labels = sorted({str(meta.loc[g, "population"]) for g in gid_t + gid_n})
        tot_t = float(totals[gid_t].sum())
        tot_n = float(totals[gid_n].sum())
        if tot_t <= 0 or tot_n <= 0:
            continue
        idx_t = {str(meta.loc[g, "population"]): g for g in gid_t}
        idx_n = {str(meta.loc[g, "population"]): g for g in gid_n}
        p_t = np.array([float(totals[idx_t[l]]) / tot_t if l in idx_t else 0.0 for l in labels])
        p_n = np.array([float(totals[idx_n[l]]) / tot_n if l in idx_n else 0.0 for l in labels])
        for gene in genes:
            if gene not in expr.index:
                continue
            e_t = np.array([float(expr.loc[gene, idx_t[l]]) if l in idx_t else 0.0 for l in labels])
            e_n = np.array([float(expr.loc[gene, idx_n[l]]) if l in idx_n else 0.0 for l in labels])
            dec = S.decompose_aggregate_change(p_t, e_t, p_n, e_n)
            dec_rows.append({"cohort": cohort, "patient": p["patient"], "parent_cell_type": parent,
                             "gene": gene, **dec,
                             "formula": "E = sum_s p_s e_s; dE = sum_s (dp_s) mean(e_s) + sum_s mean(p_s) (de_s)"})
    return pd.DataFrame(dec_rows), pd.DataFrame(comp_rows)
