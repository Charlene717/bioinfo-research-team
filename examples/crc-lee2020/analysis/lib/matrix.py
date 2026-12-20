"""Chunk-safe readers for the GEO text count matrices and annotation tables (no dense matrix, ever).

The matrices are genes x cells, tab separated, one gene per line. `read_count_matrix` streams the
gzip text line by line, keeps only the non-zero entries of each gene row (int32), and returns a
cells x genes CSR matrix. Pure numpy / scipy / pandas so that it can be unit-tested on tiny files.
"""
from __future__ import annotations

import gzip
import io
import warnings

import numpy as np
import pandas as pd
import scipy.sparse as sp

ANNOTATION_COLUMNS = ["Index", "Patient", "Class", "Sample", "Cell_type", "Cell_subtype"]


def _clean(s: str) -> str:
    return s.strip().strip('"').strip("'").strip()


def _detect_sep(header: str) -> str:
    if "\t" in header:
        return "\t"
    if "," in header:
        return ","
    raise ValueError("header line has neither tab nor comma separators")


def open_text_gz(path):
    return io.BufferedReader(gzip.GzipFile(str(path), "rb"), buffer_size=16 * 1024 * 1024)


def read_annotation(path) -> pd.DataFrame:
    """Annotation table with string columns exactly as published (no NA coercion)."""
    with gzip.open(path, "rt") as fh:
        header = fh.readline()
    sep = _detect_sep(header)
    df = pd.read_csv(path, sep=sep, dtype=str, keep_default_na=False, na_values=[], compression="gzip")
    df.columns = [_clean(c) for c in df.columns]
    if df.columns[0] != "Index" and "Index" not in df.columns:
        df = df.rename(columns={df.columns[0]: "Index"})
    for c in df.columns:
        df[c] = df[c].map(_clean)
    missing = [c for c in ANNOTATION_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"annotation table lacks columns {missing}; found {list(df.columns)}")
    return df


def read_header_barcodes(path):
    """Return (barcodes, sep, header_has_gene_column_label) from the first line only."""
    with open_text_gz(path) as fh:
        header = fh.readline().decode("utf-8").rstrip("\r\n")
        first = fh.readline().decode("utf-8").rstrip("\r\n")
    sep = _detect_sep(header)
    fields = [_clean(x) for x in header.split(sep)]
    n_row = len(first.split(sep))
    if n_row == len(fields) + 1:  # header omits the label of the gene column
        return fields, sep, False
    if n_row == len(fields):
        return fields[1:], sep, True
    raise ValueError(f"header has {len(fields)} fields but first data row has {n_row}")


def _parse_body(body: str, n_cells: int, sep: str, gene: str, lineno: int) -> np.ndarray:
    vals = None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # a DeprecationWarning means 'could not be read to its end'
            vals = np.fromstring(body, dtype=np.float64, sep=sep)
    except (ValueError, DeprecationWarning, RuntimeWarning):
        vals = None
    if vals is None or vals.size != n_cells:
        parts = body.rstrip("\r\n").split(sep)
        try:
            vals = np.array(parts, dtype=np.float64)
        except ValueError:
            try:
                vals = np.array([_clean(x) for x in parts], dtype=np.float64)
            except ValueError as exc:
                raise ValueError(f"line {lineno} (gene {gene!r}): non-numeric value ({exc})") from None
    if vals.size != n_cells:
        raise ValueError(f"line {lineno} (gene {gene!r}): {vals.size} values, expected {n_cells}")
    return vals


def read_count_matrix(path, log=None, chunk_genes: int = 1000, mito_prefix: str = "MT-"):
    """Stream a genes x cells text matrix.

    Returns dict with: X (cells x genes CSR int32), genes (list[str]), barcodes (list[str]),
    mito_umi (per-cell UMI in genes starting with mito_prefix, int64), stats (dict).
    Raises ValueError on non-integer / negative / NaN values or ragged rows.
    """
    barcodes, sep, _ = read_header_barcodes(path)
    n_cells = len(barcodes)
    genes, mito_idx = [], []
    mito_umi = np.zeros(n_cells, dtype=np.int64)
    idx_chunks, val_chunks, lens = [], [], []
    cur_idx, cur_val = [], []
    max_val, n_rows = 0, 0
    with open_text_gz(path) as fh:
        fh.readline()  # header
        for lineno, raw in enumerate(fh, start=2):
            line = raw.decode("utf-8")
            if not line.strip():
                continue
            cut = line.find(sep)
            if cut < 0:
                raise ValueError(f"line {lineno}: no separator")
            gene = _clean(line[:cut])
            vals = _parse_body(line[cut + 1:], n_cells, sep, gene, lineno)
            nz = np.flatnonzero(vals)
            v = vals[nz]
            if v.size:
                if (v < 0).any() or not np.isfinite(v).all() or (v != np.rint(v)).any():
                    raise ValueError(f"line {lineno} (gene {gene!r}): negative, non-finite or non-integer counts")
                vmax = int(v.max())
                if vmax >= 2**31 - 1:
                    raise ValueError(f"line {lineno} (gene {gene!r}): count {vmax} exceeds int32")
                max_val = max(max_val, vmax)
            genes.append(gene)
            if mito_prefix and gene.upper().startswith(mito_prefix):
                mito_idx.append(n_rows)
                np.add.at(mito_umi, nz, v.astype(np.int64))
            lens.append(nz.size)
            cur_idx.append(nz.astype(np.int32))
            cur_val.append(v.astype(np.int32))
            n_rows += 1
            if len(cur_idx) >= chunk_genes:
                idx_chunks.append(np.concatenate(cur_idx))
                val_chunks.append(np.concatenate(cur_val))
                cur_idx, cur_val = [], []
            if log is not None and n_rows % 5000 == 0:
                log.info("  parsed %d genes", n_rows)
    if cur_idx:
        idx_chunks.append(np.concatenate(cur_idx))
        val_chunks.append(np.concatenate(cur_val))
    del cur_idx, cur_val
    indptr = np.zeros(n_rows + 1, dtype=np.int64)
    np.cumsum(lens, out=indptr[1:])
    indices = np.concatenate(idx_chunks) if idx_chunks else np.zeros(0, np.int32)
    del idx_chunks
    data = np.concatenate(val_chunks) if val_chunks else np.zeros(0, np.int32)
    del val_chunks
    idx_dtype = np.int32 if indptr[-1] < 2**31 - 1 else np.int64
    gc = sp.csr_matrix((data, indices, indptr.astype(idx_dtype)), shape=(n_rows, n_cells))
    del data, indices
    X = gc.T.tocsr()  # cells x genes
    del gc
    X.sort_indices()
    stats = {"n_genes": n_rows, "n_cells": n_cells, "nnz": int(X.nnz), "max_count": max_val,
             "n_mito_genes": len(mito_idx)}
    return {"X": X, "genes": genes, "barcodes": barcodes, "mito_umi": mito_umi, "stats": stats}


def join_report(matrix_barcodes, ann: pd.DataFrame) -> dict:
    """Control C1 numbers: 1:1 join of matrix barcodes to annotation `Index`."""
    mb = pd.Series(matrix_barcodes)
    ai = ann["Index"]
    n_dup_matrix = int(mb.duplicated().sum())
    n_dup_ann = int(ai.duplicated().sum())
    in_ann = mb.isin(set(ai))
    in_mat = ai.isin(set(mb))
    n_matched = int(in_ann.sum()) if n_dup_matrix == 0 else int(mb[in_ann].nunique())
    rep = {
        "n_cells_matrix": int(len(mb)),
        "n_cells_annotation": int(len(ai)),
        "n_duplicate_barcodes_matrix": n_dup_matrix,
        "n_duplicate_index_annotation": n_dup_ann,
        "n_matrix_not_in_annotation": int((~in_ann).sum()),
        "n_annotation_not_in_matrix": int((~in_mat).sum()),
        "n_matched": n_matched,
    }
    rep["n_join_mismatches"] = (rep["n_matrix_not_in_annotation"] + rep["n_annotation_not_in_matrix"]
                                + n_dup_matrix + n_dup_ann)
    rep["pct_matched_of_matrix"] = 100.0 * n_matched / max(len(mb), 1)
    rep["one_to_one"] = bool(rep["n_join_mismatches"] == 0 and rep["n_cells_matrix"] == rep["n_cells_annotation"])
    return rep
