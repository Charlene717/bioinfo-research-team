#!/usr/bin/env python
"""Command-line wrapper around the project's PSEUDOBULK DE call (trap targets `de`, `de_from_cells`).

  python analysis/lib/de_cli.py --counts <counts.tsv> --sheet <sample_sheet.tsv> --out <out.tsv>
  python analysis/lib/de_cli.py --counts <cell_counts.tsv> --meta <cell_metadata.tsv> --out <out.tsv>

`--sheet` mode: counts are genes x SAMPLES (first column `gene`), sheet has sample_id, group.
`--meta`  mode: counts are genes x CELLS, meta has cell_id, sample_id, group; the cells are summed to
                one pseudobulk column per sample FIRST (patient/sample is the unit of inference;
                cells are never replicates), then the same DE call is used.

Output: gene, log2FC, padj  for the contrast case vs ctrl (log2FC > 0 = higher in case).

It calls `analysis/lib/aim.run_deseq2`, the same function the Aim-1 / Aim-2 expression scripts call,
with the project's frozen `config: de` options (cooks_filter / independent filtering off, refit_cooks
off, unshrunken log2FC). Samples are matched to the sheet BY ID, never by column position.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from lib.aim import filter_low_count, run_deseq2  # noqa: E402
from lib.common import load_config  # noqa: E402
from lib.tableio import read_table, write_table  # noqa: E402

GROUP_LEVELS = ["ctrl", "case"]          # the trap's contrast: case vs ctrl


def aggregate_cells(counts: pd.DataFrame, meta: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sum cell columns to one pseudobulk column per sample (cells are measurements, not replicates)."""
    cell_to_sample = dict(zip(meta["cell_id"].astype(str), meta["sample_id"].astype(str)))
    missing = [c for c in counts.columns if c not in cell_to_sample]
    if missing:
        raise SystemExit(f"ERROR: {len(missing)} count columns have no metadata row (e.g. {missing[:3]})")
    groups = pd.Series([cell_to_sample[c] for c in counts.columns], index=counts.columns)
    pb = counts.T.groupby(groups, sort=True).sum().T
    sheet = (meta[["sample_id", "group"]].astype(str).drop_duplicates()
             .set_index("sample_id").loc[list(pb.columns)].reset_index())
    return pb, sheet


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--counts", required=True)
    ap.add_argument("--sheet")
    ap.add_argument("--meta")
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-count", type=int, default=None, help="override the config low-count filter (tests only)")
    ap.add_argument("--min-samples", type=int, default=None)
    a = ap.parse_args(argv)
    if (a.sheet is None) == (a.meta is None):
        print("ERROR: give exactly one of --sheet (sample-level) or --meta (cell-level)", file=sys.stderr)
        return 2

    cfg = load_config()
    de_cfg = cfg["de"]
    counts = read_table(a.counts).set_index("gene")
    counts.index = counts.index.astype(str)

    if a.meta:
        meta = read_table(a.meta, dtype=str)
        counts, sheet = aggregate_cells(counts, meta)
    else:
        sheet = read_table(a.sheet, dtype=str)
    if not {"sample_id", "group"}.issubset(sheet.columns):
        print("ERROR: sheet needs columns sample_id, group", file=sys.stderr)
        return 2
    sheet["sample_id"] = sheet["sample_id"].astype(str)
    sheet["group"] = sheet["group"].astype(str)

    # match by ID, never by position
    unknown = sorted(set(counts.columns) - set(sheet.sample_id))
    if unknown:
        print(f"ERROR: count columns absent from the sheet: {unknown[:5]}", file=sys.stderr)
        return 2
    md = sheet.set_index("sample_id").loc[list(counts.columns)].copy()
    md["group"] = pd.Categorical(md["group"], categories=GROUP_LEVELS)
    if md["group"].isna().any():
        print(f"ERROR: group levels must be {GROUP_LEVELS}", file=sys.stderr)
        return 2

    # the low-count filter is read from config: de.gene_filter ("counts >= 10 in >= 5 samples")
    m = re.search(r"counts\s*>=\s*(\d+)\s*in\s*>=\s*(\d+)", str(de_cfg["gene_filter"]))
    if not m:
        print(f"ERROR: cannot parse config de.gene_filter {de_cfg['gene_filter']!r}", file=sys.stderr)
        return 2
    min_count = a.min_count if a.min_count is not None else int(m.group(1))
    min_samples = a.min_samples if a.min_samples is not None else int(m.group(2))
    counts = filter_low_count(counts.astype(float).round().astype(int), min_count, min_samples)
    if counts.empty:
        print("ERROR: no gene passes the low-count filter", file=sys.stderr)
        return 1

    res = run_deseq2(counts, md, design="~group", contrast=["group", "case", "ctrl"], de_cfg=de_cfg)
    out = res["results"].reset_index().rename(columns={"index": "gene", "log2FoldChange": "log2FC",
                                                       "padj": "padj"})
    out = out[["gene", "log2FC", "padj", "pvalue", "lfcSE", "baseMean"]]
    write_table(out, a.out)
    print(f"wrote {len(out)} genes to {a.out} (design ~group, contrast case vs ctrl, "
          f"filter counts >= {min_count} in >= {min_samples} samples)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
