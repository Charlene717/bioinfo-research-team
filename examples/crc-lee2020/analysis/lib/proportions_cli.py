#!/usr/bin/env python
"""Command-line wrapper around the project's DENOMINATOR logic (trap target `proportions`).

  python analysis/lib/proportions_cli.py --cells <cells.tsv> --out <out.tsv>

Input  (tests/traps/denominator/cells.tsv): cell_id, sample_id, cell_type, qc_pass
Output: sample_id, cell_type, proportion

It calls exactly the function the Aim-1 / Aim-2 composition scripts call
(`analysis/lib/aim.composition_counts`), with the trap's cells mapped onto the project's cell-count
layout: QC-failed cells are the "excluded labels" of the plan (out of numerator AND denominator), the
parent compartment is "all cells of the sample", and one row is produced per (sample, cell type).
A proportion is therefore k / N with N = QC-passing cells of that sample - the mistake the trap
checks for is keeping QC-failed cells in the denominator.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from lib.aim import composition_counts  # noqa: E402
from lib.tableio import read_table, write_table  # noqa: E402

PARENT = "ALL_CELLS"
QC_FAIL_LABEL = "__qc_failed__"


def cells_to_counts(cells: pd.DataFrame) -> pd.DataFrame:
    """Trap cell table -> the project's cell_counts_by_sample layout (one row per sample x label)."""
    truthy = cells["qc_pass"].astype(str).str.lower().isin(("true", "1", "yes"))
    label = cells["cell_type"].astype(str).where(truthy, QC_FAIL_LABEL)
    df = pd.DataFrame({"cohort": "trap", "patient": cells["sample_id"].astype(str),
                       "sample": cells["sample_id"].astype(str), "class": "Tumor",
                       "cell_type": PARENT, "cell_subtype": label, "n_cells": 1})
    return (df.groupby(["cohort", "patient", "sample", "class", "cell_type", "cell_subtype"],
                       as_index=False, sort=True).agg(n_cells=("n_cells", "sum")))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cells", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    cells = read_table(a.cells, dtype=str)
    for col in ("cell_id", "sample_id", "cell_type", "qc_pass"):
        if col not in cells.columns:
            print(f"ERROR: input lacks column {col}", file=sys.stderr)
            return 2
    counts = cells_to_counts(cells)
    labels = sorted(set(counts.cell_subtype) - {QC_FAIL_LABEL})
    rows = []
    for label in labels:
        cc = composition_counts(counts, cohort="trap", numerator_labels=[label], parent_cell_type=PARENT,
                                excluded_labels=[QC_FAIL_LABEL], retain_excluded=False)
        for r in cc.itertuples():
            rows.append({"sample_id": r.sample, "cell_type": label,
                         "proportion": (float(r.k) / float(r.N)) if r.N > 0 else float("nan"),
                         "k": int(r.k), "n_denominator": int(r.N), "n_all_cells": int(r.n_parent_all)})
    out = pd.DataFrame(rows).sort_values(["sample_id", "cell_type"])
    write_table(out, a.out)
    print(f"wrote {len(out)} proportions to {a.out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
