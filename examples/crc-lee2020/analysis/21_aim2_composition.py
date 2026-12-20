#!/usr/bin/env python
"""21 - Aim 2 (KUL3) composition statements R1, R4, R7: tumour CORE vs normal (primary, n = 5 pairs) and
BORDER vs normal (secondary, n = 6), never pooled (plan §6, §7.2, §7.5).

Run from the project root:
    python analysis/21_aim2_composition.py [--cohort KUL3] [--targets R1,R4,R7] [--force]

Label harmonisation (plan §7.2): `SPP1+A` + `SPP1+B` are pooled AT THE CELL LEVEL before the denominator
is formed (that pooled group is the primary `SPP1+`), and each label alone is a pre-specified sensitivity
row, reported with the group's cell count so that "A is the low-depth tail of B" stays visible.

No verdict, no significance criterion and no BH anywhere in KUL3: the consistency labels of §7.5 are
assigned by analysis/28 from the SMC and KUL3 intervals. The estimators are literally the same code as
Aim 1 (analysis/lib/run_composition.py).

Outputs results/tables/aim2_composition_estimates.tsv, aim2_composition_per_patient.tsv.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib.aim import analysis_mode, append_decisions, load_cfg, load_groups  # noqa: E402
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.run_composition import run_composition  # noqa: E402
from lib.tableio import read_table_numeric, write_table  # noqa: E402


def spp1_label_annex(cohort: str, cfg: dict, groups: pd.DataFrame) -> pd.DataFrame:
    """Per-sample cell count and median UMI per cell of SPP1+A / SPP1+B (domain review C3)."""
    labels = [x for x in cfg["populations"]["R4"]["numerator"] if x != "SPP1+"]
    sel = groups[(groups.level == "Cell_subtype") & (groups.population.isin(labels))]
    rows = []
    for _, r in sel.iterrows():          # `class` is a Python keyword, so itertuples would rename it
        rows.append({"cohort": cohort, "sample": str(r["sample"]), "class": str(r["class"]),
                     "population": str(r["population"]), "n_cells": int(r["n_cells"]),
                     "total_umi": int(r["total_umi"]),
                     "mean_umi_per_cell": float(r["total_umi"]) / max(int(r["n_cells"]), 1)})
    return pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aim", type=int, default=2)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--targets", default="R1,R4,R7")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg(args.aim)
    mode = analysis_mode(cfg, log=log)   # C6 gate / amendment 3 (exits on STOP)
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["cohort"])
    contrasts = [str(aim_cfg["contrast_primary"]), str(aim_cfg["contrast_secondary"])]
    np.random.seed(int(cfg["seed"]))
    targets = [t.strip() for t in args.targets.split(",") if t.strip()]

    out_est = TABLES / f"aim{args.aim}_composition_estimates.tsv"
    if out_est.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_est.name)
        return 0

    status_path = TABLES / f"controls_status_{cohort}.tsv"
    if not status_path.exists():
        log.error("%s missing: run analysis/20 first", status_path.name)
        return 1
    status = read_table_numeric(status_path)
    c4_flags = {str(r.scope): str(r.flag).strip().lower() in ("true", "1")
                for r in status[status.control == "C4"].itertuples()}

    est_parts, pair_parts = [], []
    for contrast in contrasts:
        role = "primary" if contrast == contrasts[0] else "secondary"
        log.info("=== KUL3 %s contrast: %s ===", role, contrast)
        est, pairs = run_composition(cfg, cohort, contrast, targets, log, include_unpaired=False,
                                    c4_flags=c4_flags, family_label="consistency_check")
        if not est.empty:
            est["contrast_role"] = role
            est_parts.append(est)
        if not pairs.empty:
            pairs["contrast_role"] = role
            pair_parts.append(pairs)
    if not est_parts:
        log.error("no KUL3 composition estimate produced")
        return 1
    est = pd.concat(est_parts, ignore_index=True)
    est["cohort_note"] = ("consistency check only - no verdict, no significance criterion, no BH "
                          "(plan §7.5); core and border are never pooled")
    write_table(est, out_est)
    write_table(pd.concat(pair_parts, ignore_index=True), TABLES / f"aim{args.aim}_composition_per_patient.tsv")
    log.info("wrote %s (%d rows)", out_est.name, len(est))

    groups = load_groups(cohort)
    annex = spp1_label_annex(cohort, cfg, groups)
    if not annex.empty:
        write_table(annex, TABLES / f"aim{args.aim}_spp1_label_annex.tsv")
        log.info("wrote aim%s_spp1_label_annex.tsv (%d rows)", args.aim, len(annex))

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "KUL3 SPP1+ must be pooled at the cell level, not averaged over two fractions",
         "options": "average the A and B fractions | pool A + B cells before forming the denominator",
         "choice": "pooled at the cell level (the `pooled` pseudobulk group built by analysis/04); A and B "
                   "alone are sensitivity rows with their cell counts and median UMI per cell",
         "reason": "plan §7.2 KUL3 SPP1+ definition and domain review C3",
         "plan_section": "§7.2"},
        {"finding": "core and border are separate contrasts with separate n",
         "options": "pool core and border | core primary, border secondary",
         "choice": "core vs normal primary (5 pairs), border vs normal secondary (6 pairs), never pooled",
         "reason": "plan §6: border is a sampling category containing invasive front plus adjacent normal "
                   "tissue (domain brief artefact 5)",
         "plan_section": "§6, §7.5"},
        {"finding": "no significance criterion may be applied in KUL3",
         "options": "report p with a threshold | report the estimate and interval only",
         "choice": "exact p is printed for completeness but no threshold is applied, no q column exists, "
                   "and the consistency label uses only sign and interval overlap",
         "reason": "plan §7.5 and PI item P4: at n = 5 a bootstrap interval excludes 0 in 7.5 % of null runs",
         "plan_section": "§7.5"},
    ])
    log.info("21_aim2_composition finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
