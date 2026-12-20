#!/usr/bin/env python
"""04 - Cell-count table and pseudobulk raw-UMI tables per (cohort, sample, population).

Run from the project root:  python analysis/04_pseudobulk.py [--force] [--cohort SMC|KUL3]
                                                            [--n-markers 20] [--min-detect 0.10]

Outputs
  results/tables/cell_counts_by_sample.tsv      sample x (Cell_type, Cell_subtype) cell counts, ZEROS INCLUDED
                                                (grid = every label pair seen in that cohort x every sample).
                                                Source for all composition analyses.
  results/tables/pseudobulk_groups_<COHORT>.tsv one row per pseudobulk group (metadata, n_cells, total UMI,
                                                passes_min20 / passes_min50 from config)
  results/objects/pseudobulk_counts_<COHORT>.tsv.gz   genes x groups, summed RAW UMI (integers); column name =
                                                group_id = '<sample>::<level>::<population>'
  results/objects/genes_<COHORT>.tsv            row names of the matrix above and original symbols
  results/tables/stromal_subtype_top_markers_<COHORT>.tsv   descriptive top markers of each Stromal 1/2/3

Levels (column `level` of the groups table)
  all           every cell of the sample (control C8, C4 all-cell, C7)
  Cell_type     each compartment
  Cell_subtype  each author subtype (column parent_cell_type gives its compartment)
  pooled        Stromal_1_2_3 (config populations.R2_comparator); T_cells_minus_Tregs; CD8+ T cells is a plain
                subtype; SPP1+ = union of config populations.R4.numerator labels present in the cohort
                (KUL3: SPP1+A + SPP1+B at cell level)
No group is dropped for being small: passes_min20 / passes_min50 are flags (analysts apply them).
Excluded-label cells (Unknown etc.) are kept inside the groups they belong to; the exclusion rule applies to
composition denominators, not to pseudobulk definitions.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import scipy.sparse as sp  # noqa: E402

from lib.common import OBJECTS, TABLES, die, load_config, peak_rss_gb, require_root, setup_log  # noqa: E402
from lib.datasets import COHORTS, h5ad_path  # noqa: E402

SEP = "::"


def read_obs(cohort: str) -> pd.DataFrame:
    import anndata as ad

    a = ad.read_h5ad(h5ad_path(cohort), backed="r")
    obs = a.obs.copy()
    a.file.close()
    for c in obs.columns:
        if str(obs[c].dtype) == "category":
            obs[c] = obs[c].astype(str)
    return obs


def cell_count_table(obs_by: dict) -> pd.DataFrame:
    parts = []
    for cohort, obs in obs_by.items():
        samples = (obs.groupby("sample").agg(patient=("patient", "first"), cls=("class", "first")).reset_index()
                   .rename(columns={"cls": "class"}))
        pairs = obs[["cell_type", "cell_subtype"]].drop_duplicates().sort_values(["cell_type", "cell_subtype"])
        grid = samples.merge(pairs, how="cross")
        n = obs.groupby(["sample", "cell_type", "cell_subtype"]).size().rename("n_cells").reset_index()
        g = grid.merge(n, how="left", on=["sample", "cell_type", "cell_subtype"])
        g["n_cells"] = g["n_cells"].fillna(0).astype(int)
        g.insert(0, "cohort", cohort)
        parts.append(g)
    out = pd.concat(parts, ignore_index=True)
    return out[["cohort", "patient", "sample", "class", "cell_type", "cell_subtype", "n_cells"]]


def define_groups(obs: pd.DataFrame, cfg: dict, cohort: str, log):
    """Return (meta DataFrame, list of positional index arrays)."""
    pops = cfg["populations"]
    comp_stromal = pops["R2_comparator"]
    treg = pops["R7"]["numerator"][0]
    t_parent = pops["R7"]["denominator_cell_type"]
    stromal_parent = pops["R1"]["denominator_cell_type"]
    spp1_labels = pops["R4"]["numerator"]
    myeloid_parent = pops["R4"]["denominator_cell_type"]
    present = set(obs.cell_subtype)
    for lab in pops["R9_populations"]["verdict"] + [treg] + comp_stromal:
        if lab not in present:
            log.warning("[%s] label %r from config not present in the annotation", cohort, lab)
    spp1_present = [x for x in spp1_labels if x in present]
    log.info("[%s] pooled SPP1+ = %s", cohort, spp1_present)

    meta, members = [], []

    def add(sample, patient, cls, level, parent, pop, definition, idx):
        if len(idx) == 0:
            return
        meta.append({"group_id": SEP.join([sample, level, pop]), "cohort": cohort, "sample": sample,
                     "patient": patient, "class": cls, "level": level, "parent_cell_type": parent,
                     "population": pop, "definition": definition, "n_cells": int(len(idx))})
        members.append(np.asarray(idx, dtype=np.int64))

    for sample, sidx in obs.groupby("sample", sort=True).indices.items():
        sub = obs.iloc[sidx]
        patient, cls = sub["patient"].iloc[0], sub["class"].iloc[0]
        ct, st = sub["cell_type"].to_numpy(), sub["cell_subtype"].to_numpy()
        add(sample, patient, cls, "all", "ALL", "ALL", "all cells of the sample", sidx)
        for c in np.unique(ct):
            add(sample, patient, cls, "Cell_type", c, c, f"Cell_type == {c}", sidx[ct == c])
        for c, s in sorted(set(zip(ct, st))):
            add(sample, patient, cls, "Cell_subtype", c, s, f"Cell_type == {c} & Cell_subtype == {s}",
                sidx[(ct == c) & (st == s)])
        add(sample, patient, cls, "pooled", stromal_parent, "Stromal_1_2_3", f"Cell_subtype in {comp_stromal}",
            sidx[np.isin(st, comp_stromal) & (ct == stromal_parent)])
        add(sample, patient, cls, "pooled", t_parent, "T_cells_minus_Tregs",
            f"Cell_type == {t_parent} & Cell_subtype != {treg}", sidx[(ct == t_parent) & (st != treg)])
        add(sample, patient, cls, "pooled", myeloid_parent, "SPP1+", f"Cell_subtype in {spp1_present}",
            sidx[np.isin(st, spp1_present) & (ct == myeloid_parent)])
    return pd.DataFrame(meta), members


def stromal_markers(X, obs, cfg, cohort, n_markers, min_detect, genes, log) -> pd.DataFrame:
    comp = cfg["populations"]["R2_comparator"]
    parent = cfg["populations"]["R1"]["denominator_cell_type"]
    sel = np.flatnonzero(((obs.cell_type == parent) & obs.cell_subtype.isin(comp)).to_numpy())
    if len(sel) == 0:
        log.warning("[%s] no Stromal 1/2/3 cells; marker table skipped", cohort)
        return pd.DataFrame()
    Xs = X[sel].tocsr()
    Bs = Xs.copy()
    Bs.data = np.ones_like(Bs.data)
    sub = obs.iloc[sel].cell_subtype.to_numpy()
    total_s = np.asarray(Xs.sum(axis=1)).ravel()
    del total_s
    rows = []
    sums_all = np.asarray(Xs.sum(axis=0)).ravel().astype(np.float64)
    det_all = np.asarray(Bs.sum(axis=0)).ravel().astype(np.float64)
    for lab in comp:
        m = sub == lab
        n_in, n_out = int(m.sum()), int((~m).sum())
        if n_in == 0 or n_out == 0:
            continue
        ind = sp.csr_matrix((np.ones(n_in), (np.zeros(n_in, dtype=int), np.flatnonzero(m))), shape=(1, len(sel)))
        s_in = np.asarray((ind @ Xs).todense()).ravel().astype(np.float64)
        d_in = np.asarray((ind @ Bs).todense()).ravel().astype(np.float64)
        s_out, d_out = sums_all - s_in, det_all - d_in
        cp_in = s_in / s_in.sum() * 1e4
        cp_out = s_out / s_out.sum() * 1e4
        lfc = np.log2((cp_in + 1.0) / (cp_out + 1.0))
        f_in, f_out = d_in / n_in, d_out / n_out
        ok = f_in >= min_detect
        order = np.argsort(-np.where(ok, lfc, -np.inf))[:n_markers]
        for r, j in enumerate(order, start=1):
            if not ok[j]:
                break
            rows.append({"cohort": cohort, "subtype": lab, "rank": r, "gene": genes[j],
                         "log2fc_cp10k_vs_other_stromal": lfc[j], "frac_cells_detected_in": f_in[j],
                         "frac_cells_detected_other": f_out[j], "n_cells_in": n_in, "n_cells_other": n_out})
    return pd.DataFrame(rows)


def run_cohort(cohort, cfg, args, log) -> None:
    import anndata as ad

    out_counts = OBJECTS / f"pseudobulk_counts_{cohort}.tsv.gz"
    if out_counts.exists() and not args.force:
        log.info("[%s] %s exists; skipping (use --force)", cohort, out_counts.name)
        return
    t0 = time.time()
    a = ad.read_h5ad(h5ad_path(cohort))  # X sparse int32 (about 1 GB for SMC)
    obs = a.obs.copy()
    for c in obs.columns:
        if str(obs[c].dtype) == "category":
            obs[c] = obs[c].astype(str)
    X = a.X.tocsr()
    genes = list(a.var_names)
    symbols = list(a.var["gene_symbol"].astype(str)) if "gene_symbol" in a.var else genes
    del a
    log.info("[%s] loaded %d cells x %d genes, nnz=%d, dtype=%s; RSS %.2f GB", cohort, X.shape[0], X.shape[1],
             X.nnz, X.dtype, peak_rss_gb())
    meta, members = define_groups(obs, cfg, cohort, log)
    log.info("[%s] %d pseudobulk groups", cohort, len(meta))

    rows = np.concatenate([np.full(len(m), i, dtype=np.int32) for i, m in enumerate(members)])
    cols = np.concatenate(members).astype(np.int32)
    P = sp.csr_matrix((np.ones(len(rows), dtype=np.int32), (rows, cols)), shape=(len(members), X.shape[0]))
    PB = (P @ X).toarray()  # groups x genes, int32 (dense but small: groups x genes)
    if PB.dtype != np.int32:
        PB = PB.astype(np.int64)
    meta["total_umi"] = PB.sum(axis=1, dtype=np.int64)
    inc = cfg["inclusion"]
    meta["passes_min20"] = meta["n_cells"] >= inc["min_cells_per_pseudobulk"]
    meta["passes_min50"] = meta["n_cells"] >= inc["min_cells_per_pseudobulk_sensitivity"]
    meta.to_csv(TABLES / f"pseudobulk_groups_{cohort}.tsv", sep="\t", index=False)
    pd.DataFrame({"row_name": genes, "original_symbol": symbols}).to_csv(OBJECTS / f"genes_{cohort}.tsv", sep="\t", index=False)

    # sanity: the 'all' groups must sum to the h5ad totals
    tot_all = meta.loc[meta.level == "all", "total_umi"].sum()
    tot_x = int(np.asarray(X.sum()).sum())
    if tot_all != tot_x:
        die(log, f"[{cohort}] pseudobulk total UMI {tot_all} != matrix total {tot_x}")
    for lvl in ("Cell_type", "Cell_subtype"):
        s = meta.loc[meta.level == lvl, "total_umi"].sum()
        if s != tot_x:
            die(log, f"[{cohort}] level {lvl} total UMI {s} != matrix total {tot_x}")
    log.info("[%s] UMI conservation check passed (%d UMI)", cohort, tot_x)

    tmp = out_counts.with_name("pseudobulk_counts_" + cohort + ".tmp.tsv.gz")
    df = pd.DataFrame(PB.T, index=pd.Index(genes, name="gene"), columns=meta["group_id"].tolist())
    del PB
    df.to_csv(tmp, sep="\t", compression={"method": "gzip", "compresslevel": 4})
    os.replace(tmp, out_counts)
    del df
    log.info("[%s] wrote %s (%.1f MB)", cohort, out_counts.name, out_counts.stat().st_size / 1e6)

    mk = stromal_markers(X, obs, cfg, cohort, args.n_markers, args.min_detect, symbols, log)
    mk.to_csv(TABLES / f"stromal_subtype_top_markers_{cohort}.tsv", sep="\t", index=False)
    log.info("[%s] stromal markers: %d rows; done in %.0f s; peak RSS %.2f GB", cohort, len(mk),
             time.time() - t0, peak_rss_gb())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--cohort", choices=COHORTS)
    ap.add_argument("--n-markers", type=int, default=20, help="descriptive marker table length (not a config threshold)")
    ap.add_argument("--min-detect", type=float, default=0.10,
                    help="min fraction of cells detecting a marker gene (descriptive; not a config threshold)")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_config()
    for c in COHORTS:
        if not h5ad_path(c).exists():
            die(log, f"{h5ad_path(c)} missing; run analysis/02_build_h5ad.py")
    obs_by = {c: read_obs(c) for c in COHORTS}
    cc = cell_count_table(obs_by)
    cc.to_csv(TABLES / "cell_counts_by_sample.tsv", sep="\t", index=False)
    for c in COHORTS:
        s = cc[cc.cohort == c]
        log.info("[%s] cell_counts_by_sample: %d rows, total %d cells, %d zero cells in grid", c, len(s),
                 int(s.n_cells.sum()), int((s.n_cells == 0).sum()))
        exp = cfg["cohorts"][c]["expected_cells"]
        if int(s.n_cells.sum()) != exp:
            die(log, f"[{c}] cell count total {int(s.n_cells.sum())} != expected {exp}")
    for c in ([args.cohort] if args.cohort else COHORTS):
        run_cohort(c, cfg, args, log)
    log.info("04_pseudobulk finished; peak RSS %.2f GB. Next: python analysis/05_qc_report.py", peak_rss_gb())


if __name__ == "__main__":
    main()
