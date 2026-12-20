#!/usr/bin/env python
"""25 - Aim 2 (KUL3): R10 / R11 computed DESCRIPTIVELY across the core samples (plan §7.2, §7.5, C12).

Run from the project root:
    python analysis/25_aim2_correlation_descriptive.py [--cohort KUL3] [--force]

"R10/R11 have no exact interval. KUL3 reports rho (n = 5-6) descriptively and **no consistency label is
computed**" (plan §7.5, round-3 C12). This script therefore produces rho, its permutation p and its
bootstrap interval with the same code as Aim 1 (analysis/lib/run_correlation.py) and marks every row
descriptive; analysis/28 copies them into the scorecard with `consistency_label = no consistency label
computed`.

Outputs results/tables/aim2_correlation_per_tumour.tsv, _correlation_targets.tsv, _r11_fap_gate.tsv.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from lib.aim import analysis_mode, append_decisions, load_cfg, load_groups  # noqa: E402
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.run_correlation import run_correlation  # noqa: E402
from lib.tableio import write_table  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aim", type=int, default=2)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg(args.aim)
    mode = analysis_mode(cfg, log=log)   # C6 gate / amendment 3 (exits on STOP)
    cohort = args.cohort or str(cfg["aim"]["cohort"])
    np.random.seed(int(cfg["seed"]))

    out_targets = TABLES / f"aim{args.aim}_correlation_targets.tsv"
    if out_targets.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_targets.name)
        return 0

    groups = load_groups(cohort)
    frac, gate, targets = run_correlation(cfg, cohort, groups, log)
    if not targets.empty:
        targets["descriptive_only"] = True
        targets["consistency_label"] = "no consistency label computed"
        targets["notes"] = ("KUL3 n = 5-6 core samples: descriptive rho only; no exact interval exists and "
                            "no consistency label is computed (plan §7.5, round-3 C12)")
    write_table(frac, TABLES / f"aim{args.aim}_correlation_per_tumour.tsv")
    write_table(gate, TABLES / f"aim{args.aim}_r11_fap_gate.tsv")
    write_table(targets, out_targets)
    log.info("wrote %s (%d rows) for %d core samples", out_targets.name, len(targets), len(frac))

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "R10 / R11 in KUL3 carry no consistency label",
         "options": "compute a consistency label from the bootstrap interval | descriptive rho only",
         "choice": "descriptive rho, permutation p and bootstrap interval; no consistency label",
         "reason": "plan §7.5 and round-3 C12: these targets have no exact interval, and no interval may act "
                   "as a test in KUL3",
         "plan_section": "§7.5, C12"},
        {"finding": "which KUL3 samples enter the correlation",
         "options": "core + border | core only",
         "choice": "core samples passing the inclusion thresholds (class Tumor; KUL31-T is excluded by the "
                   "200-cell rule)",
         "reason": "plan §7.2 defines the correlation across tumours; border is a sampling category and is "
                   "never pooled with core",
         "plan_section": "§6, §7.2"},
    ])
    log.info("25_aim2_correlation_descriptive finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
