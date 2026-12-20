#!/usr/bin/env python
"""23 - Aim 2 (KUL3) expression statements R3, R5b, R9 for core vs normal (primary) and border vs normal
(secondary), never pooled (plan §7.2, §7.5).

Run from the project root:
    python analysis/23_aim2_expression.py [--cohort KUL3] [--targets R3,R5b,R9] [--force]

Identical pre-specified statements and identical code as Aim 1 (analysis/lib/run_expression.py), with one
difference that the plan demands: **no significance criterion is applied anywhere in KUL3**. All
statistics (unshrunken log2FC, Wald interval, within-set BH q, Simes p) are reported, the set-rule columns
are marked descriptive, and no q column enters the confirmatory family. The consistency labels of §7.5 are
assigned by analysis/28 from the SMC and KUL3 point estimates and intervals.

Outputs results/tables/aim2_expression_targets.tsv, _per_gene.tsv, _pairs.tsv, aim2_r9_decomposition.tsv,
aim2_r9_subtype_composition.tsv.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib.aim import analysis_mode, append_decisions, load_cfg  # noqa: E402
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.run_expression import run_expression  # noqa: E402
from lib.tableio import write_table  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aim", type=int, default=2)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--targets", default="R3,R5b,R9")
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

    out_targets = TABLES / f"aim{args.aim}_expression_targets.tsv"
    if out_targets.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_targets.name)
        return 0

    tgt, genes, pairs, dec, comp = [], [], [], [], []
    for contrast in contrasts:
        role = "primary" if contrast == contrasts[0] else "secondary"
        log.info("=== KUL3 %s contrast: %s ===", role, contrast)
        res = run_expression(cfg, cohort, contrast, targets, log, apply_significance=False)
        for key, store in (("targets", tgt), ("genes", genes), ("pairs", pairs), ("decomposition", dec),
                           ("composition", comp)):
            df = res[key]
            if not df.empty:
                df = df.copy()
                df["contrast_role"] = role
                store.append(df)
    if not tgt:
        log.error("no KUL3 expression result row produced")
        return 1
    t = pd.concat(tgt, ignore_index=True)
    t["cohort_note"] = ("consistency check only - no verdict, no significance criterion, no BH (plan §7.5); "
                        "core and border are never pooled")
    write_table(t, out_targets)
    write_table(pd.concat(genes, ignore_index=True) if genes else pd.DataFrame([{"note": "no genes"}]),
                TABLES / f"aim{args.aim}_expression_per_gene.tsv")
    write_table(pd.concat(pairs, ignore_index=True) if pairs else pd.DataFrame([{"note": "no pairs"}]),
                TABLES / f"aim{args.aim}_expression_pairs.tsv")
    write_table(pd.concat(dec, ignore_index=True) if dec else pd.DataFrame([{"note": "no decomposition"}]),
                TABLES / f"aim{args.aim}_r9_decomposition.tsv")
    write_table(pd.concat(comp, ignore_index=True) if comp else pd.DataFrame([{"note": "no composition"}]),
                TABLES / f"aim{args.aim}_r9_subtype_composition.tsv")
    log.info("wrote %s (%d target-version-contrast rows)", out_targets.name, len(t))

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "KUL3 expression statements must use the identical model but no significance criterion",
         "options": "apply the set rule as in SMC | report the statistics and mark the set rule descriptive",
         "choice": "identical model and identical statistics; set-rule columns marked descriptive and no q "
                   "column enters any family",
         "reason": "plan §7.5: 'There is no significance criterion anywhere in KUL3'",
         "plan_section": "§7.5, §7.3 item 1"},
        {"finding": "which KUL3 quantity the consistency label compares",
         "options": "the gene-set score HL and its exact interval | the per-gene Wald statistics",
         "choice": "the scorecard effect of the target: the gene-set score HL + exact interval for R3 / R9, "
                   "the SPP1 log2FC + Wald interval for R5b",
         "reason": "§7.5 is written for an estimate with an interval; these are the plan's own scorecard "
                   "effect columns for the expression targets (accepted by amendment 2, D10)",
         "plan_section": "§7.4.2, §7.5"},
    ])
    log.info("23_aim2_expression finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
