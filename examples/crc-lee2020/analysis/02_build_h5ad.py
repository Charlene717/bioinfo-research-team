#!/usr/bin/env python
"""02 - Convert each GEO text count matrix to a sparse CSR AnnData (raw int32 counts in X) and join
the author annotation on the cell barcode (control C1, label join).

Run from the project root:  python analysis/02_build_h5ad.py [--force] [--cohort SMC|KUL3]

Memory design: the gzip text is streamed one gene (line) at a time; only non-zero entries are kept
(int32 indices + int32 values); the genes x cells CSR is transposed once to cells x genes CSR. A dense
cells x genes matrix is never built. Expected peak RSS: roughly 2.5-3.5 GB for the 63,689-cell matrix
(measured value is logged as `peak_rss_gb` and written to results/tables/h5ad_build_<cohort>.tsv).

The label join is checked BEFORE the big matrix is parsed (barcodes come from the header line), so a
mismatch stops the run in seconds with a non-zero exit code.

Outputs (results/objects/ is git-ignored):
  results/objects/<COHORT>_counts.h5ad            obs: patient, class, sample, cell_type, cell_subtype, cohort,
                                                  total_counts, n_genes, pct_mito ; var: gene_symbol
  results/tables/c1_label_join_<COHORT>.tsv        n in matrix / annotation / matched / mismatches
  results/tables/c1_label_counts_<COHORT>.tsv      per Cell_type and per Cell_subtype cell counts
  results/tables/h5ad_build_<COHORT>.tsv           build statistics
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

from lib.common import (TABLES, die, load_config, manifest_lookup, peak_rss_gb, require_root,  # noqa: E402
                        setup_log, utcnow)
from lib.datasets import COHORTS, DATASETS, h5ad_path, raw_file  # noqa: E402
from lib.matrix import join_report, read_annotation, read_count_matrix, read_header_barcodes  # noqa: E402

CLASS_RECODE = {"tumor": "Tumor", "tumour": "Tumor", "normal": "Normal", "border": "Border"}


def harmonise_class(series: pd.Series, log) -> pd.Series:
    low = series.str.lower()
    bad = sorted(set(series[~low.isin(CLASS_RECODE)]))
    if bad:
        die(log, f"unrecognised Class values {bad}; expected Tumor / Normal / Border")
    return low.map(CLASS_RECODE)


def build(cohort: str, cfg: dict, force: bool, log) -> None:
    import anndata as ad
    import scipy.sparse as sp

    out = h5ad_path(cohort)
    if out.exists() and not force:
        log.info("[%s] %s exists; skipping (use --force to rebuild)", cohort, out.name)
        return
    cm, an = raw_file(cohort, "counts"), raw_file(cohort, "annotation")
    for p in (cm, an):
        if not p.exists():
            die(log, f"missing input {p}; run analysis/01_download.py first")
    expected = cfg["cohorts"][cohort]["expected_cells"]
    t0 = time.time()

    # ---- annotation + C1 join on the header barcodes ------------------------------------------
    ann = read_annotation(an)
    log.info("[%s] annotation: %d rows, columns %s", cohort, len(ann), list(ann.columns))
    barcodes, sep, _ = read_header_barcodes(cm)
    log.info("[%s] matrix header: %d barcodes, separator %r, first %s", cohort, len(barcodes), sep, barcodes[:2])
    rep = join_report(barcodes, ann)
    rep.update({"cohort": cohort, "expected_cells_config": expected,
                "matrix_total_equals_expected": rep["n_cells_matrix"] == expected,
                "annotation_total_equals_expected": rep["n_cells_annotation"] == expected})
    # sample prefix of the barcode vs Sample column (informational)
    a2 = ann.set_index("Index")
    pref = pd.Series(barcodes).str.rsplit("_", n=1).str[0]
    common = [b for b in barcodes if b in a2.index]
    rep["n_barcode_prefix_ne_sample"] = int((pref.values[[i for i, b in enumerate(barcodes) if b in a2.index]]
                                             != a2.loc[common, "Sample"].values).sum()) if common else -1
    # one patient x class per sample (C1)
    ps = ann.groupby("Sample").agg(np=("Patient", "nunique"), nc=("Class", "nunique"))
    rep["n_samples"] = int(len(ps))
    rep["n_samples_with_multiple_patient_or_class"] = int(((ps["np"] > 1) | (ps["nc"] > 1)).sum())
    pd.DataFrame([rep]).to_csv(TABLES / f"c1_label_join_{cohort}.tsv", sep="\t", index=False)
    for k, v in rep.items():
        log.info("[%s] C1 %-45s %s", cohort, k, v)
    if not rep["one_to_one"]:
        die(log, f"[{cohort}] label join is not 1:1 ({rep['n_matched']} matched of {rep['n_cells_matrix']} matrix / "
                 f"{rep['n_cells_annotation']} annotation cells). STOP (control C1).", code=2)
    if not (rep["matrix_total_equals_expected"] and rep["annotation_total_equals_expected"]):
        die(log, f"[{cohort}] cell total {rep['n_cells_matrix']} != config expected_cells {expected} (control C1)", code=2)
    if rep["n_samples_with_multiple_patient_or_class"]:
        die(log, f"[{cohort}] {rep['n_samples_with_multiple_patient_or_class']} sample(s) map to >1 patient or class (C1)", code=2)
    if rep["n_barcode_prefix_ne_sample"]:
        log.warning("[%s] %d barcodes whose prefix differs from the Sample column (informational)",
                    cohort, rep["n_barcode_prefix_ne_sample"])
    obs = a2.loc[barcodes].copy()

    cnt = pd.concat([
        obs.groupby("Cell_type").size().rename("n_cells").reset_index().assign(level="Cell_type")
           .rename(columns={"Cell_type": "label"}).assign(parent=""),
        obs.groupby(["Cell_type", "Cell_subtype"]).size().rename("n_cells").reset_index()
           .assign(level="Cell_subtype").rename(columns={"Cell_subtype": "label", "Cell_type": "parent"}),
    ], ignore_index=True)[["level", "parent", "label", "n_cells"]]
    cnt.insert(0, "cohort", cohort)
    cnt.to_csv(TABLES / f"c1_label_counts_{cohort}.tsv", sep="\t", index=False)

    # ---- stream the matrix ---------------------------------------------------------------------
    log.info("[%s] parsing %s (streaming, one gene per line)", cohort, cm.name)
    try:
        res = read_count_matrix(cm, log=log)
    except ValueError as exc:
        die(log, f"[{cohort}] matrix parse failed: {exc}")
    X, genes, st = res["X"], res["genes"], res["stats"]
    log.info("[%s] matrix: %d genes x %d cells, nnz=%d, max count=%d, MT- genes=%d; peak RSS so far %.2f GB",
             cohort, st["n_genes"], st["n_cells"], st["nnz"], st["max_count"], st["n_mito_genes"], peak_rss_gb())
    if X.dtype != np.int32:
        die(log, f"X dtype is {X.dtype}, expected int32")
    if res["barcodes"] != barcodes:
        die(log, "internal error: barcode order changed")

    total = np.asarray(X.sum(axis=1)).ravel().astype(np.int64)
    n_genes_det = np.diff(X.indptr).astype(np.int64)
    if (total == 0).any():
        log.warning("[%s] %d cells with zero total UMI", cohort, int((total == 0).sum()))
    pct_mito = np.where(total > 0, 100.0 * res["mito_umi"] / np.maximum(total, 1), np.nan)

    dup = pd.Series(genes).duplicated(keep=False)
    n_dup = int(dup.sum())
    if n_dup:
        log.warning("[%s] %d rows share a gene symbol with another row; var_names made unique (suffix -1, -2); "
                    "original symbol kept in var['gene_symbol']", cohort, n_dup)

    new_obs = pd.DataFrame({
        "patient": obs["Patient"].values,
        "class": harmonise_class(obs["Class"], log).values,
        "sample": obs["Sample"].values,
        "cell_type": obs["Cell_type"].values,
        "cell_subtype": obs["Cell_subtype"].values,
        "cohort": cohort,
        "total_counts": total,
        "n_genes": n_genes_det,
        "pct_mito": pct_mito,
    }, index=pd.Index(barcodes, name="barcode"))
    for c in ["patient", "class", "sample", "cell_type", "cell_subtype", "cohort"]:
        new_obs[c] = new_obs[c].astype("category")
    var = pd.DataFrame({"gene_symbol": genes}, index=pd.Index(genes, name="gene"))
    a = ad.AnnData(X=X, obs=new_obs, var=var)
    a.var_names_make_unique()
    man = manifest_lookup()
    rel = f"{DATASETS[cohort]['accession']}/{cm.name}"
    a.uns["provenance"] = {
        "cohort": cohort, "accession": DATASETS[cohort]["accession"], "source_file": cm.name,
        "source_sha256": man.get(rel, "see data/raw/MANIFEST.sha256"),
        "annotation_file": an.name, "built_utc": utcnow(),
        "X": "raw UMI counts, int32, cells x genes CSR; no normalisation, no filtering",
        "pct_mito": "100 * UMI in genes whose symbol starts with 'MT-' / total UMI",
    }
    assert sp.issparse(a.X) and a.X.dtype == np.int32 and a.X.format == "csr"

    tmp = out.with_name(out.name + ".tmp")
    if tmp.exists():
        tmp.unlink()
    log.info("[%s] writing %s", cohort, out.name)
    try:
        a.write_h5ad(tmp, compression="lzf")
    except Exception as exc:
        log.warning("lzf compression failed (%s); writing uncompressed", exc)
        if tmp.exists():
            tmp.unlink()
        a.write_h5ad(tmp)
    os.replace(tmp, out)

    # ---- verify on reload (backed: X is not loaded) ---------------------------------------------
    b = ad.read_h5ad(out, backed="r")
    ok = (b.n_obs == st["n_cells"]) and (b.n_vars == st["n_genes"])
    b.file.close()
    if not ok:
        die(log, "reloaded h5ad has unexpected shape")
    info = {"cohort": cohort, "n_cells": st["n_cells"], "n_genes": st["n_genes"], "nnz": st["nnz"],
            "max_count": st["max_count"], "counts_all_integer": True, "x_dtype": "int32",
            "n_duplicate_symbol_rows": n_dup, "n_mito_genes": st["n_mito_genes"],
            "median_total_umi": float(np.median(total)), "median_genes_detected": float(np.median(n_genes_det)),
            "h5ad_bytes": out.stat().st_size, "peak_rss_gb": round(peak_rss_gb(), 2),
            "seconds": round(time.time() - t0, 1), "built_utc": utcnow()}
    pd.DataFrame([info]).to_csv(TABLES / f"h5ad_build_{cohort}.tsv", sep="\t", index=False)
    log.info("[%s] DONE %s", cohort, info)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="rebuild even if the .h5ad exists")
    ap.add_argument("--cohort", choices=COHORTS, help="only this cohort (default: all, SMC first)")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_config()
    for c in ([args.cohort] if args.cohort else COHORTS):
        build(c, cfg, args.force, log)
    log.info("02_build_h5ad finished; peak RSS of this process %.2f GB. Next: python analysis/03_sample_sheet.py",
             peak_rss_gb())


if __name__ == "__main__":
    main()
