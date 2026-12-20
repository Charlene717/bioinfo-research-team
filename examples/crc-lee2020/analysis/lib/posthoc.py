"""Post-hoc annex computations (requested by reviewers AFTER the results were seen).

Everything in this module is descriptive and nominal. It answers the five checks of the G2 domain review
and the two reporting questions of `docs/stats-audit/round-1.md` (Major 3 / PI question 2). No function
here reads or writes a verdict, a consistency label, a control outcome or a multiplicity family, and every
row the callers write carries

    evidence_level = post hoc (requested by reviewers after results were seen; nominal; changes no verdict)

beside the amendment-3 `deviation` label. The paired statistics are the same estimators as the primary
analysis (exact signed-rank, Hodges-Lehmann, exact Walsh interval), used here without any threshold.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import stats as S
from .aim import (all_genes, cp10k, filter_low_count, gene_filter_params, load_pseudobulk_genes,
                  resolve_gene_set, run_deseq2, score_gene_set)
from .expression import CASE_CLASS, complete_pairs, subtype_decomposition

EVIDENCE_LEVEL = ("post hoc (requested by reviewers after results were seen; nominal; changes no verdict)")

# domain review A1: tip / sprouting-front markers against venular / capillary markers
EC_TIP_MARKERS = ["ESM1", "APLN", "ANGPT2", "NID2", "PGF", "CXCR4", "DLL4"]
EC_VENULAR_MARKERS = ["ACKR1", "SELE", "SELP", "PLVAP", "VWF", "CD36"]
EC_SUBTYPES = ["Tip-like ECs", "Stalk-like ECs", "Proliferative ECs", "Lymphatic ECs"]


def stamp(df: pd.DataFrame, annex: str) -> pd.DataFrame:
    """Label every row of an annex table as post hoc. The amendment-3 `deviation` column is added by
    `tableio.write_table` from the active output labels, so it is not set here."""
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    out.insert(0, "annex", annex)
    out["evidence_level"] = EVIDENCE_LEVEL
    return out


def paired_descriptives(pairs: list[dict], seed: int = 1234) -> dict:
    """Exact signed-rank p, HL pseudomedian and exact Walsh interval on paired (k, N) records.

    Nominal and descriptive: this annex applies no threshold and enters no multiplicity family.
    """
    pd_obj = S.paired_logit_differences(pairs)
    d = pd_obj.d_used
    if len(d) == 0:
        return {"n_pairs_total": pd_obj.n_pairs_total, "n_used": 0, "n_concordant_pairs": 0,
                "effect_hl_logit": np.nan, "ci_low": np.nan, "ci_high": np.nan, "ci_level_exact": np.nan,
                "p_exact_nominal": np.nan}
    ci = S.walsh_interval(d)
    test = S.wilcoxon_exact(d, seed=int(seed))
    return {"n_pairs_total": pd_obj.n_pairs_total, "n_used": pd_obj.n_used,
            "n_concordant_pairs": int(np.sum(d > 0)), "effect_hl_logit": S.hodges_lehmann(d),
            "ci_low": ci["ci_low"], "ci_high": ci["ci_high"], "ci_level_exact": ci["ci_level_exact"],
            "p_exact_nominal": test["p"]}


# --------------------------------------------------------------------------------------
# 1. SPP1 composition-vs-within decomposition in the myeloid compartment (domain review B1(a))
# --------------------------------------------------------------------------------------

def spp1_decomposition(cohort: str, cfg: dict, groups: pd.DataFrame, sheet: pd.DataFrame, contrast: str,
                       gene: str = "SPP1", parent: str = "Myeloids") -> tuple[pd.DataFrame, pd.DataFrame]:
    """The R9-style decomposition applied to `gene` in `parent`: more such cells, or more per cell?"""
    min_cells = int(cfg["inclusion"]["min_cells_per_pseudobulk"])
    ok, _ = complete_pairs(groups, sheet, cohort, contrast, "Cell_type", parent, min_cells)
    if len(ok) < 2:
        return pd.DataFrame(), pd.DataFrame()
    dec, comp = subtype_decomposition(cohort, cfg, groups, ok, parent, [gene])
    return dec, comp


# --------------------------------------------------------------------------------------
# 2. endothelial tip vs venular marker print-out (domain review A1)
# --------------------------------------------------------------------------------------

def ec_marker_table(cohort: str, groups: pd.DataFrame, subtypes=None, tip=None, venular=None) -> pd.DataFrame:
    """CP10K of the tip and venular markers in every endothelial subtype pseudobulk, per sample and class.

    If the `Tip-like ECs` label carries no ESM1 / APLN signal, brief positive control 8 is untestable with
    this taxonomy; this table is what the reader needs to judge that.
    """
    subs = list(subtypes or EC_SUBTYPES)
    tip = list(tip or EC_TIP_MARKERS)
    ven = list(venular or EC_VENULAR_MARKERS)
    sel = groups[(groups.level == "Cell_subtype") & (groups.population.isin(subs))]
    if sel.empty:
        return pd.DataFrame()
    ids = list(sel.group_id)
    raw = load_pseudobulk_genes(cohort, tip + ven, group_ids=ids)
    expr = cp10k(raw, groups, log1p=False)
    meta = sel.set_index("group_id")
    rows = []
    for gid in ids:
        if gid not in expr.columns:
            continue
        for gene in tip + ven:
            if gene not in expr.index:
                continue
            rows.append({"cohort": cohort, "sample": str(meta.loc[gid, "sample"]),
                         "class": str(meta.loc[gid, "class"]), "subtype": str(meta.loc[gid, "population"]),
                         "n_cells": int(meta.loc[gid, "n_cells"]), "marker_group":
                         "tip / sprouting front" if gene in tip else "venular / capillary",
                         "gene": gene, "cp10k": float(expr.loc[gene, gid])})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# 3. ambient epithelial load beside R5b (domain review B1(c))
# --------------------------------------------------------------------------------------

def ambient_spp1_table(cohort: str, cfg: dict, groups: pd.DataFrame, parent: str = "Myeloids",
                       epi: str = "Epithelial cells") -> pd.DataFrame:
    """AMBIENT_EPI score and the SPP1:EPCAM ratio in the myeloid and epithelial pseudobulks of each sample.

    If myeloid SPP1 were epithelial soup, the myeloid and epithelial SPP1:EPCAM ratios would track.
    """
    sel = groups[(groups.level == "Cell_type") & (groups.population.isin([parent, epi]))]
    if sel.empty:
        return pd.DataFrame()
    ids = list(sel.group_id)
    amb = resolve_gene_set(cfg, "AMBIENT_EPI")
    sc = score_gene_set(cohort, ids, amb, groups, set_name="AMBIENT_EPI")
    raw = load_pseudobulk_genes(cohort, ["SPP1", "EPCAM"], group_ids=ids)
    expr = cp10k(raw, groups, log1p=False)
    meta = sel.set_index("group_id")
    rows = []
    for gid in ids:
        if gid not in expr.columns:
            continue
        spp1 = float(expr.loc["SPP1", gid]) if "SPP1" in expr.index else np.nan
        epcam = float(expr.loc["EPCAM", gid]) if "EPCAM" in expr.index else np.nan
        rows.append({"cohort": cohort, "sample": str(meta.loc[gid, "sample"]),
                     "class": str(meta.loc[gid, "class"]),
                     "compartment": str(meta.loc[gid, "population"]),
                     "n_cells": int(meta.loc[gid, "n_cells"]),
                     "ambient_epi_score": float(sc["score"].get(gid, np.nan)),
                     "spp1_cp10k": spp1, "epcam_cp10k": epcam,
                     "spp1_to_epcam_ratio": (spp1 / epcam) if (np.isfinite(spp1) and np.isfinite(epcam)
                                                               and epcam > 0) else np.nan})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# 4. SPP1 restricted to cells that carry the transcript (domain review B2) - needs the h5ad
# --------------------------------------------------------------------------------------

def spp1_positive_cells(cohort: str, h5ad: "Path", label: str, parent: str, gene: str = "SPP1",
                        min_umi: int = 1, chunk: int = 4000, log=None) -> pd.DataFrame:
    """Per-sample counts of `parent` cells, cells carrying `label`, and those with >= `min_umi` of `gene`.

    One cohort at a time, one gene column, never a dense matrix: the h5ad is opened in backed mode and read
    in CONTIGUOUS row blocks (the cells of one compartment are scattered over the whole matrix, so slicing
    by their indices would pull almost every row at once). Each block costs about
    `chunk x mean_nnz_per_cell` and only the one gene's column is kept. Returns one row per sample.
    """
    import anndata as ad

    a = ad.read_h5ad(h5ad, backed="r")
    try:
        obs = a.obs[["patient", "class", "sample", "cell_type", "cell_subtype"]].astype(str).copy()
        var_names = list(a.var_names)
        if gene not in var_names:
            return pd.DataFrame()
        gidx = int(var_names.index(gene))
        n_obs = int(a.shape[0])
        vals = np.zeros(n_obs, dtype=float)
        for start in range(0, n_obs, int(chunk)):
            stop = min(start + int(chunk), n_obs)
            block = a.X[start:stop]
            col = block[:, gidx]
            vals[start:stop] = (np.asarray(col.todense()).ravel() if hasattr(col, "todense")
                                else np.asarray(col).ravel())
            if log is not None and (start // int(chunk)) % 5 == 0:
                log.info("  %s UMI read for %d of %d cells", gene, stop, n_obs)
    finally:
        try:
            a.file.close()
        except Exception:                                  # pragma: no cover - backed handle already closed
            pass
    idx = np.flatnonzero((obs["cell_type"] == parent).to_numpy())
    sub = obs.iloc[idx].copy()
    sub["umi"] = vals[idx]
    sub["is_label"] = sub["cell_subtype"].str.startswith(label)
    rows = []
    for sample, g in sub.groupby("sample"):
        lab = g[g.is_label]
        rows.append({"cohort": cohort, "sample": str(sample), "patient": str(g.patient.iloc[0]),
                     "class": str(g["class"].iloc[0]), "parent": parent,
                     "n_parent_cells": int(len(g)), "n_label_cells": int(len(lab)),
                     "n_label_cells_with_umi": int((lab.umi >= min_umi).sum()),
                     "n_label_cells_zero_umi": int((lab.umi == 0).sum()),
                     "frac_label_cells_zero_umi": (float((lab.umi == 0).mean()) if len(lab) else np.nan),
                     "n_parent_cells_with_umi": int((g.umi >= min_umi).sum()),
                     "gene": gene, "min_umi": int(min_umi)})
    return pd.DataFrame(rows).sort_values("sample")


def r4_restricted_pairs(counts: pd.DataFrame, sheet: pd.DataFrame, cohort: str, contrast: str,
                        numerator: str = "n_label_cells_with_umi") -> list[dict]:
    """Paired (k, N) records of the R4 re-tabulation: k = labelled cells carrying the transcript."""
    from .aim import declared_pairs

    idx = counts.set_index("sample")
    pairs = []
    for p in declared_pairs(sheet, cohort, contrast):
        a, b = p["sample_case"], p["sample_control"]
        if a not in idx.index or b not in idx.index:
            continue
        pairs.append({"patient": p["patient"], "sample_case": a, "sample_control": b,
                      "k_t": int(idx.loc[a, numerator]), "n_t": int(idx.loc[a, "n_parent_cells"]),
                      "k_n": int(idx.loc[b, numerator]), "n_n": int(idx.loc[b, "n_parent_cells"])})
    return pairs


# --------------------------------------------------------------------------------------
# 5. the SPP1+-excluded myeloid pseudobulk (round 1, Major 3 / PI question 2)
# --------------------------------------------------------------------------------------

def label_excluded_pseudobulk_de(cohort: str, cfg: dict, groups: pd.DataFrame, sheet: pd.DataFrame,
                                 contrast: str, parent: str = "Myeloids", exclude_prefix: str = "SPP1+",
                                 gene: str = "SPP1", n_cpus: int = 1) -> dict:
    """`~ patient + class` DE on a pseudobulk of `parent` cells EXCLUDING the `exclude_prefix` labels.

    Answers "is R5b just the SPP1+ label?" - post hoc, nominal, no threshold applied. Returns the gene's
    row plus the per-sample UMI of the gene in the reduced pseudobulk.
    """
    from .aim import declared_pairs

    min_cells = int(cfg["inclusion"]["min_cells_per_pseudobulk"])
    sub = groups[(groups.level == "Cell_subtype") & (groups.parent_cell_type == parent)
                 & ~groups.population.astype(str).str.startswith(exclude_prefix)]
    if sub.empty:
        return {"note": f"no {parent} subtype group outside {exclude_prefix}", "gene_row": pd.DataFrame(),
                "per_sample": pd.DataFrame()}
    counts_all = load_pseudobulk_genes(cohort, all_genes(cohort), group_ids=list(sub.group_id))
    counts_all = counts_all.fillna(0)
    meta = sub.set_index("group_id")
    by_sample: dict[str, pd.Series] = {}
    cells: dict[str, int] = {}
    for gid in counts_all.columns:
        s = str(meta.loc[gid, "sample"])
        by_sample[s] = by_sample.get(s, 0) + counts_all[gid]
        cells[s] = cells.get(s, 0) + int(meta.loc[gid, "n_cells"])
    mat = pd.DataFrame(by_sample).round().astype(int)
    case_class = CASE_CLASS[contrast]
    rows, used = [], []
    for p in declared_pairs(sheet, cohort, contrast):
        a, b = p["sample_case"], p["sample_control"]
        if a in mat.columns and b in mat.columns and cells.get(a, 0) >= min_cells \
                and cells.get(b, 0) >= min_cells:
            used.append(p["patient"])
            rows += [{"group_id": a, "patient": p["patient"], "sample": a, "class": case_class},
                     {"group_id": b, "patient": p["patient"], "sample": b, "class": "Normal"}]
    if len(used) < 2:
        return {"note": f"{len(used)} eligible pairs after excluding {exclude_prefix}; model not fitted",
                "gene_row": pd.DataFrame(), "per_sample": pd.DataFrame(), "n_pairs": len(used)}
    md = pd.DataFrame(rows).set_index("group_id")
    counts = mat[list(md.index)]
    min_count, min_samples = gene_filter_params(cfg)
    counts = filter_low_count(counts, min_count, min_samples)
    md["class"] = pd.Categorical(md["class"], categories=["Normal", case_class])
    md["patient"] = md["patient"].astype(str)
    res = run_deseq2(counts, md[["patient", "class"]], design=str(cfg["de"]["designs"]["paired_class"]),
                     contrast=["class", case_class, "Normal"], de_cfg=cfg["de"], n_cpus=n_cpus)
    gene_row = res["results"][res["results"].index == gene].copy() if not res["results"].empty \
        else pd.DataFrame()
    if not gene_row.empty:
        gene_row = gene_row.reset_index().rename(columns={"index": "gene"})
    per_sample = pd.DataFrame([
        {"cohort": cohort, "sample": s, "class": str(md.loc[s, "class"]), "n_cells_in_pseudobulk": cells[s],
         f"{gene}_umi": int(mat.loc[gene, s]) if gene in mat.index else np.nan}
        for s in md.index])
    return {"note": f"{len(used)} eligible pairs; genes after the low-count filter: {counts.shape[0]}",
            "gene_row": gene_row, "per_sample": per_sample, "n_pairs": len(used),
            "patients": ",".join(used)}
