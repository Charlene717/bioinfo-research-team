#!/usr/bin/env python3
"""Build data.json for the interactive results page.

Reads ONLY results/tables/*.tsv and data/processed/sample_sheet.tsv. Values are copied as they
are written in the tables (types converted: numbers -> number, True/False -> boolean, NA or
empty -> null, everything else stays a string). No statistic is computed here.

Output: data.json = {"tables": {name: {"cols": [...], "rows": [[...]]}}, "sources": {view: [table names]}}
Usage (from anywhere): python3 make_data.py
"""
import csv
import json
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
TABLES = ROOT / "results" / "tables"

# view key -> tables that feed it (shown on the page under each view)
SOURCES = {
    "ov": ["c6_colonocyte_SMC", "c6_summary_SMC", "controls_status_SMC", "controls_status_KUL3", "sample_sheet"],
    "ctl": ["c2_marker_sanity_SMC", "c2_marker_sanity_KUL3", "c2_summary_SMC", "c2_summary_KUL3",
            "c3_summary_SMC", "c3_summary_KUL3", "c4_summary_SMC", "c4_summary_KUL3",
            "c5_summary_SMC", "c5_summary_KUL3", "c6_colonocyte_SMC", "c6_summary_SMC",
            "c7_per_sample_SMC", "c7_summary_SMC", "controls_status_SMC", "controls_status_KUL3",
            "descriptive_positive_controls_SMC"],
    "sc": ["deviation_A3_scorecard", "reproduction_scorecard"],
    "comp": ["aim1_composition_estimates", "aim1_composition_per_patient", "aim2_composition_estimates",
             "aim2_composition_per_patient", "aim2_exploratory_r6_estimates", "aim2_exploratory_r6_per_patient",
             "aim1_posthoc_r4_restricted", "aim1_posthoc_spp1_positive_cells"],
    "expr": ["aim1_expression_targets", "aim1_expression_per_gene", "aim2_expression_targets",
             "aim2_expression_per_gene"],
    "corr": ["aim1_correlation_targets", "aim1_correlation_per_tumour", "aim2_correlation_targets",
             "aim2_correlation_per_tumour"],
    "aim3": ["aim3_exploratory_hypothesis_ledger", "aim3_exploratory_3a_associations",
             "aim3_exploratory_3a_per_tumour", "aim3_exploratory_3a_kul3_sign_consistency",
             "aim3_exploratory_3b_per_patient", "aim3_exploratory_3b_trend",
             "aim3_exploratory_3b_border_tumour_content", "aim3_exploratory_3c_pairs",
             "aim3_exploratory_3d_r1_recomputed", "aim3_exploratory_3d_label_match"],
    "meth": ["sample_sheet"],
}

# optional column subsets (None = all columns) to keep the file small
KEEP = {
    "sample_sheet": ["cohort", "patient", "sample", "class", "design_role", "n_cells", "passes_min200"],
    "reproduction_scorecard": ["target_id", "cohort", "contrast", "population", "verdict", "verdict_preregistered",
                               "verdict_status", "consistency_label"],
}


def path_of(name):
    return ROOT / "data" / "processed" / "sample_sheet.tsv" if name == "sample_sheet" else TABLES / (name + ".tsv")


def to_num(s):
    try:
        v = float(s)
    except ValueError:
        return None
    if math.isnan(v) or math.isinf(v):
        return None
    return v


def convert_column(vals):
    present = [v for v in vals if v not in ("NA", "")]
    if not present:
        return [None] * len(vals)
    if all(v in ("True", "False") for v in present):
        return [None if v in ("NA", "") else v == "True" for v in vals]
    nums = [to_num(v) for v in present]
    if all(n is not None for n in nums):
        out = []
        for v in vals:
            if v in ("NA", ""):
                out.append(None)
            else:
                f = float(v)
                out.append(int(f) if f.is_integer() and "e" not in v.lower() and "." not in v else f)
        return out
    return [None if v in ("NA", "") else v for v in vals]


def load(name):
    with open(path_of(name), newline="", encoding="utf-8") as fh:
        rd = list(csv.reader(fh, delimiter="\t"))
    cols, raw = rd[0], rd[1:]
    keep = KEEP.get(name)
    idx = [cols.index(c) for c in keep] if keep else list(range(len(cols)))
    colvals = [convert_column([r[i] for r in raw]) for i in idx]
    rows = [list(x) for x in zip(*colvals)] if colvals else []
    return {"cols": [cols[i] for i in idx], "rows": rows}


def main():
    names = sorted({n for v in SOURCES.values() for n in v})
    tables = {n: load(n) for n in names}
    out = {"tables": tables, "sources": SOURCES}
    (HERE / "data.json").write_text(json.dumps(out, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    tot = sum(len(t["rows"]) for t in tables.values())
    print(f"data.json: {len(tables)} tables, {tot} rows, {(HERE / 'data.json').stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
