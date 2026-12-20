#!/usr/bin/env python
"""05 - Technical QC summary (distributions only; author QC was already applied, nothing is filtered).

Run from the project root:  python analysis/05_qc_report.py

Reads the obs tables of results/objects/<COHORT>_counts.h5ad (X is not loaded), the sample sheet and the
build/join tables written by 02 and 03. No threshold is applied here; no biology is interpreted.

Outputs
  results/tables/qc_per_sample.tsv     one row per (cohort, sample, Cell_type) plus Cell_type == 'ALL':
                                       n_cells, UMI / genes per cell (p05, median, p95), mito % (median, p95)
  results/tables/qc_per_cohort.tsv     cohort-level distributions of the per-sample medians and cell minima
  results/summary/data-qc.md           short report with the tables below
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib.common import PROCESSED, RESULTS, TABLES, die, md_table, require_root, setup_log, utcnow  # noqa: E402
from lib.datasets import COHORTS, h5ad_path  # noqa: E402


def q(x, p):
    return float(np.nanpercentile(x, p)) if len(x) else np.nan


def summarise(df: pd.DataFrame) -> dict:
    return {"n_cells": int(len(df)),
            "umi_p05": q(df.total_counts, 5), "umi_median": q(df.total_counts, 50), "umi_p95": q(df.total_counts, 95),
            "genes_p05": q(df.n_genes, 5), "genes_median": q(df.n_genes, 50), "genes_p95": q(df.n_genes, 95),
            "mito_pct_median": q(df.pct_mito, 50), "mito_pct_p95": q(df.pct_mito, 95), "mito_pct_max": q(df.pct_mito, 100)}


def main() -> None:
    require_root()
    log = setup_log(__file__)
    import anndata as ad

    sheet_path = PROCESSED / "sample_sheet.tsv"
    if not sheet_path.exists():
        die(log, "data/processed/sample_sheet.tsv missing; run analysis/03_sample_sheet.py")
    sheet = pd.read_csv(sheet_path, sep="\t", keep_default_na=False, na_values=["NA"])
    rows, cohort_rows = [], []
    for c in COHORTS:
        p = h5ad_path(c)
        if not p.exists():
            die(log, f"{p} missing; run analysis/02_build_h5ad.py")
        a = ad.read_h5ad(p, backed="r")
        obs = a.obs.copy()
        a.file.close()
        for col in obs.columns:
            if str(obs[col].dtype) == "category":
                obs[col] = obs[col].astype(str)
        log.info("[%s] %d cells", c, len(obs))
        for sample, so in obs.groupby("sample", sort=True):
            meta = {"cohort": c, "sample": sample, "patient": so["patient"].iloc[0], "class": so["class"].iloc[0]}
            rows.append({**meta, "cell_type": "ALL", **summarise(so)})
            for ct, co in so.groupby("cell_type", sort=True):
                rows.append({**meta, "cell_type": ct, **summarise(co)})
        s_all = pd.DataFrame([r for r in rows if r["cohort"] == c and r["cell_type"] == "ALL"])
        cohort_rows.append({
            "cohort": c, "n_samples": len(s_all), "n_cells": int(s_all.n_cells.sum()),
            "cells_per_sample_min": int(s_all.n_cells.min()), "cells_per_sample_median": float(s_all.n_cells.median()),
            "cells_per_sample_max": int(s_all.n_cells.max()),
            "median_umi_per_cell_min_sample": float(s_all.umi_median.min()),
            "median_umi_per_cell_median_sample": float(s_all.umi_median.median()),
            "median_umi_per_cell_max_sample": float(s_all.umi_median.max()),
            "median_genes_per_cell_median_sample": float(s_all.genes_median.median()),
            "min_umi_any_cell": int(obs.total_counts.min()), "min_genes_any_cell": int(obs.n_genes.min()),
            "max_mito_pct_any_cell": float(obs.pct_mito.max()),
            "median_mito_pct_median_sample": float(s_all.mito_pct_median.median()),
            "n_cells_zero_mito": int((obs.pct_mito == 0).sum()),
        })
    qc = pd.DataFrame(rows)
    qc.to_csv(TABLES / "qc_per_sample.tsv", sep="\t", index=False, float_format="%.6g")
    coh = pd.DataFrame(cohort_rows)
    coh.to_csv(TABLES / "qc_per_cohort.tsv", sep="\t", index=False, float_format="%.6g")
    log.info("wrote qc_per_sample.tsv (%d rows) and qc_per_cohort.tsv", len(qc))

    # join / build tables written earlier
    def read_all(pattern):
        fs = [TABLES / pattern.format(c=c) for c in COHORTS]
        return pd.concat([pd.read_csv(f, sep="\t") for f in fs if f.exists()], ignore_index=True)

    join = read_all("c1_label_join_{c}.tsv")
    build = read_all("h5ad_build_{c}.tsv")
    allq = qc[qc.cell_type == "ALL"].merge(sheet[["sample", "passes_min200"]], on="sample", how="left")
    small = allq.loc[allq.passes_min200 == False, ["cohort", "sample", "n_cells"]]  # noqa: E712
    ct_med = (qc[qc.cell_type != "ALL"].groupby(["cohort", "cell_type"])
              .agg(n_samples=("sample", "nunique"), n_cells=("n_cells", "sum"),
                   median_of_median_umi=("umi_median", "median"), median_of_median_genes=("genes_median", "median"),
                   median_of_median_mito_pct=("mito_pct_median", "median")).reset_index())
    ct_med.to_csv(TABLES / "qc_per_cell_type.tsv", sep="\t", index=False, float_format="%.6g")

    L = ["# Data technical QC summary\n",
         f"Generated by `analysis/05_qc_report.py` on {utcnow()} (UTC). Source: author-processed GEO count matrices; "
         "author QC had already been applied, so this report **describes** distributions and filters nothing. "
         "Mitochondrial fraction = UMI in genes whose symbol starts with `MT-` over total UMI per cell. "
         "No doublet, ambient-RNA or stress scoring is done at this stage (controls C3/C4 belong to the analysts).\n",
         "## 1. Label join (control C1) and build\n",
         md_table(join[["cohort", "n_cells_matrix", "n_cells_annotation", "n_matched", "n_join_mismatches",
                        "pct_matched_of_matrix", "expected_cells_config", "n_samples",
                        "n_samples_with_multiple_patient_or_class"]]) if len(join) else "_not available_",
         "\n## 2. Matrix build\n",
         md_table(build[["cohort", "n_cells", "n_genes", "nnz", "max_count", "counts_all_integer", "x_dtype",
                         "n_duplicate_symbol_rows", "peak_rss_gb", "seconds"]]) if len(build) else "_not available_",
         "\n## 3. Per-cohort distributions\n", md_table(coh.round(3)),
         "\n## 4. Samples below the minimum-cell threshold (flag only; threshold read from config in step 03)\n",
         md_table(small) if len(small) else "_none_",
         "\n## 5. Per compartment (median across samples of the per-sample medians)\n", md_table(ct_med.round(3)),
         "\n## 6. Files\n",
         "* `results/tables/qc_per_sample.tsv` (per sample x Cell_type, quantiles of UMI, genes, mito %)\n"
         "* `results/tables/qc_per_cohort.tsv`, `results/tables/qc_per_cell_type.tsv`\n"
         "* `data/processed/sample_sheet.tsv` (per-sample counts, flags)\n"
         "* no MultiQC report: there are no FASTQ files in this project (processed matrices only)\n"]
    (RESULTS / "summary").mkdir(parents=True, exist_ok=True)
    (RESULTS / "summary" / "data-qc.md").write_text("\n".join(L) + "\n")
    log.info("wrote results/summary/data-qc.md. Next: python analysis/06_controls_c1_c8.py")


if __name__ == "__main__":
    main()
