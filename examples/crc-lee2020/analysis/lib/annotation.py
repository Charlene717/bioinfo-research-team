"""Annotation-sanity machinery for R2, R5a and R8 (plan §7.2, §7.4.4), shared by scripts 13 and 22.

These targets use a separate vocabulary (label-consistent / label-inconsistent / label-unclear), never
the word "reproduced", and never enter a confirmatory count (plan §7.3 item 2).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .aim import (all_genes, cp10k, declared_pairs, filter_low_count, gene_filter_params,
                  load_pseudobulk_genes, resolve_gene_set, run_deseq2, score_gene_set)


def _groups_for(groups: pd.DataFrame, population: str) -> pd.DataFrame:
    """All pseudobulk groups carrying this population label (pooled level wins where it exists)."""
    pooled = groups[(groups.level == "pooled") & (groups.population == population)]
    if not pooled.empty:
        return pooled
    return groups[(groups.level == "Cell_subtype") & (groups.population == population)]


def matched_samples(sheet: pd.DataFrame, cohort: str, contrast: str) -> list[dict]:
    """The matched patients' samples (both members), which R2 / R5a / R8 are computed on (§7.4.4 C11)."""
    out = []
    for p in declared_pairs(sheet, cohort, contrast):
        if not (p["passes_min200_case"] and p["passes_min200_control"]):
            continue
        out.append({"patient": p["patient"], "role": "case", "sample": p["sample_case"]})
        out.append({"patient": p["patient"], "role": "control", "sample": p["sample_control"]})
    return out


def score_scope_ids(pop_g: pd.DataFrame, cmp_g: pd.DataFrame, samples: list[str], min_cells: int) -> list[str]:
    """Group ids entering a within-sample comparison's z-scores: population and comparator pseudobulks
    with >= min_cells cells in the evaluated samples only (pure; both frames indexed by sample)."""
    ids = []
    for frame in (pop_g, cmp_g):
        for sample in samples:
            if sample in frame.index and int(frame.loc[sample, "n_cells"]) >= min_cells:
                ids.append(str(frame.loc[sample, "group_id"]))
    return ids


def within_sample_score_support(cohort: str, cfg: dict, groups: pd.DataFrame, samples: list[dict],
                                population: str, comparator: str, set_names: list[str],
                                min_cells: int) -> pd.DataFrame:
    """Per-sample comparison of gene-set scores between a population and its comparator (R2).

    A sample "supports" iff EVERY named set scores higher in `population` than in `comparator` and both
    pseudobulks have >= `min_cells` cells; a sample that is unevaluable counts as NOT supporting
    (round-3 C11a).
    """
    pop_g = _groups_for(groups, population).set_index("sample")
    cmp_g = _groups_for(groups, comparator).set_index("sample")
    # z-scope (plan §7.1, amendment 2 / M-5): the ELIGIBLE (>= min_cells) population and comparator
    # pseudobulks of exactly the samples in which the rule is evaluated
    ids = score_scope_ids(pop_g, cmp_g, [s["sample"] for s in samples], min_cells)
    scores = {}
    for sname in set_names:
        if ids:
            sc = score_gene_set(cohort, ids, resolve_gene_set(cfg, sname), groups, set_name=sname)
            scores[sname] = sc["score"]
        else:
            scores[sname] = pd.Series(dtype=float)
    rows = []
    for s in samples:
        sample = s["sample"]
        ok = sample in pop_g.index and sample in cmp_g.index
        n_pop = int(pop_g.loc[sample, "n_cells"]) if sample in pop_g.index else 0
        n_cmp = int(cmp_g.loc[sample, "n_cells"]) if sample in cmp_g.index else 0
        evaluable = bool(ok and n_pop >= min_cells and n_cmp >= min_cells)
        row = {"cohort": cohort, "sample": sample, "patient": s["patient"], "role": s["role"],
               "population": population, "comparator": comparator, "n_cells_population": n_pop,
               "n_cells_comparator": n_cmp, "evaluable": evaluable}
        higher = []
        for sname in set_names:
            a = float(scores[sname].get(pop_g.loc[sample, "group_id"], np.nan)) if sample in pop_g.index else np.nan
            b = float(scores[sname].get(cmp_g.loc[sample, "group_id"], np.nan)) if sample in cmp_g.index else np.nan
            row[f"score_{sname}_population"] = a
            row[f"score_{sname}_comparator"] = b
            row[f"higher_{sname}"] = bool(np.isfinite(a) and np.isfinite(b) and a > b)
            higher.append(row[f"higher_{sname}"])
        row["supports"] = bool(evaluable and all(higher))
        rows.append(row)
    return pd.DataFrame(rows)


def gene_highest_in_population(cohort: str, cfg: dict, groups: pd.DataFrame, samples: list[dict],
                               population: str, parent: str, gene: str, min_cells: int,
                               exclude_labels: list[str] | None = None) -> pd.DataFrame:
    """Per-sample check that `gene` is HIGHEST in `population` among its siblings (R5a).

    Siblings follow the amendment-2 definition (plan §7.1; M-4): the other `Cell_subtype` labels of the
    parent minus the excluded labels (`Unknown` ...) and the population's own constituent labels, each with a
    pseudobulk of >= min_cells cells in that sample.
    """
    from .controls_bio import sibling_groups

    pop_g = _groups_for(groups, population).set_index("sample")
    sib = sibling_groups(groups, cfg, population, parent, {str(x["sample"]) for x in samples}, min_cells)
    if exclude_labels:
        sib = sib[~sib.population.isin(list(exclude_labels))]
    ids = list(_groups_for(groups, population).group_id) + list(sib.group_id)
    raw = load_pseudobulk_genes(cohort, [gene], group_ids=ids)
    expr = cp10k(raw, groups, log1p=True).loc[gene]
    meta = groups.set_index("group_id")
    rows = []
    for s in samples:
        sample = s["sample"]
        sib_ids = [g for g in sib.group_id if meta.loc[g, "sample"] == sample
                   and int(meta.loc[g, "n_cells"]) >= min_cells]
        has_pop = sample in pop_g.index
        n_pop = int(pop_g.loc[sample, "n_cells"]) if has_pop else 0
        v_pop = float(expr.get(pop_g.loc[sample, "group_id"], np.nan)) if has_pop else np.nan
        sib_vals = {str(meta.loc[g, "population"]): float(expr.get(g, np.nan)) for g in sib_ids}
        best = max(sib_vals.values()) if sib_vals else np.nan
        evaluable = bool(has_pop and n_pop >= min_cells and sib_ids)
        rows.append({"cohort": cohort, "sample": sample, "patient": s["patient"], "role": s["role"],
                     "population": population, "gene": gene, "expr_population": v_pop,
                     "max_expr_sibling": best, "n_siblings": len(sib_ids), "n_cells_population": n_pop,
                     "evaluable": evaluable,
                     "highest_in_population": bool(evaluable and np.isfinite(v_pop) and np.isfinite(best)
                                                   and v_pop > best),
                     "top_sibling": max(sib_vals, key=sib_vals.get) if sib_vals else ""})
    return pd.DataFrame(rows)


def population_design_metadata(meta_rows: list[dict], columns: list[str], design: str) -> pd.DataFrame:
    """Metadata for `config: de.designs.paired_population` (amendment 2: `~ sample + population`, the
    pairing unit of R8 and the R2 annex is the SAMPLE). Columns = the formula's terms, in order (pure)."""
    terms = [t.strip() for t in design.replace("~", "").split("+") if t.strip()]
    md = pd.DataFrame(meta_rows).set_index("group_id").loc[list(columns)]
    for t in terms:
        if t not in md.columns:
            raise SystemExit(f"ERROR: design term {t!r} of {design!r} has no metadata column")
    md = md[terms].copy()
    for t in terms:
        md[t] = md[t].astype(str)
    md["population"] = pd.Categorical(md["population"], categories=["comparator", "population"])
    return md


def population_contrast_de(cohort: str, cfg: dict, groups: pd.DataFrame, samples: list[dict],
                           population: str, comparator: str, min_cells: int, n_cpus: int = 1) -> dict:
    """Paired `~ patient + population` PyDESeq2 contrast population vs comparator (R2 / R5a annex, R8).

    Only samples with BOTH pseudobulks >= min_cells contribute ("complete pair", round-3 C11c).
    Returns {"results", "na_genes", "complete_pairs": [...], "n_complete_pairs": int, "note": str}.
    """
    pop_g = _groups_for(groups, population).set_index("sample")
    cmp_g = _groups_for(groups, comparator).set_index("sample")
    complete, cols, meta_rows = [], [], []
    for s in samples:
        sample = s["sample"]
        if sample not in pop_g.index or sample not in cmp_g.index:
            continue
        if int(pop_g.loc[sample, "n_cells"]) < min_cells or int(cmp_g.loc[sample, "n_cells"]) < min_cells:
            continue
        complete.append(sample)
        for pop_label, gid in ((population, pop_g.loc[sample, "group_id"]),
                               (comparator, cmp_g.loc[sample, "group_id"])):
            cols.append(gid)
            meta_rows.append({"group_id": gid, "patient": s["patient"], "sample": sample,
                              "population": "population" if pop_label == population else "comparator"})
    out = {"results": pd.DataFrame(), "na_genes": [], "complete_pairs": complete,
           "n_complete_pairs": len(complete), "note": ""}
    if len(complete) < 2:
        out["note"] = f"only {len(complete)} complete pairs; DE not fitted"
        return out
    counts = load_pseudobulk_genes(cohort, all_genes(cohort), group_ids=cols)
    counts = counts.fillna(0).round().astype(int)
    m = gene_filter_params(cfg)
    counts = filter_low_count(counts, m[0], m[1])
    if counts.empty:
        out["note"] = (f"no gene passes the frozen low-count filter ({cfg['de']['gene_filter']}) with "
                       f"{len(cols)} pseudobulk columns; model not fitted")
        return out
    design = str(cfg["de"]["designs"]["paired_population"])
    md = population_design_metadata(meta_rows, list(counts.columns), design)
    block = [c for c in md.columns if c != "population"]
    if any(md[b].nunique() < 2 for b in block):
        out["note"] = f"fewer than 2 levels of the block in `{design}`; model not fitted"
        return out
    try:
        res = run_deseq2(counts, md, design=design,
                         contrast=["population", "population", "comparator"], de_cfg=cfg["de"], n_cpus=n_cpus)
    except Exception as exc:
        out["note"] = f"model could not be fitted: {type(exc).__name__}: {exc}"
        return out
    out.update({"results": res["results"], "na_genes": res["na_genes"],
                "note": f"{len(complete)} complete pairs, {counts.shape[0]} genes after the low-count filter"})
    return out


SANITY_SPEC = {"R2": ("Myofibroblasts", "Stromal_1_2_3", "Stromal cells"),
               "R5a": ("SPP1+", None, "Myeloids"),
               "R8": ("Regulatory T cells", "T_cells_minus_Tregs", "T cells")}


def presence_flags(groups: pd.DataFrame, cfg: dict, target_id: str) -> dict:
    """`label_present` / `comparator_present` for an annotation-sanity row, derived from the cohort's
    pseudobulk groups (amendment 2, m-9) instead of being hard-coded. R5a's comparator is "any sibling"."""
    population, comparator, parent = SANITY_SPEC[target_id]
    label = not _groups_for(groups, population).empty
    if comparator is not None:
        comp = not _groups_for(groups, comparator).empty
    else:
        excluded = set(str(x) for x in cfg["inclusion"]["excluded_subtypes_from_numerator_and_denominator"])
        own = {population} | set(str(x) for x in cfg["populations"]["R4"]["numerator"])
        comp = not groups[(groups.level == "Cell_subtype") & (groups.parent_cell_type == parent)
                          & (~groups.population.isin(excluded | own))].empty
    return {"label_present": bool(label), "comparator_present": bool(comp)}
