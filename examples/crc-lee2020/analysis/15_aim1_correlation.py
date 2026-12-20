#!/usr/bin/env python
"""15 - Aim 1 (SMC) correlation targets R10 and R11, with R11's numeric *FAP* gate (plan §7.2, §7.4.3).

Run from the project root:
    python analysis/15_aim1_correlation.py [--cohort SMC] [--force]

R10  Spearman rho between the myofibroblast-of-stromal and Treg-of-T within-compartment fractions across
     the SMC tumours (predicted rho > 0).
R11  Spearman rho between the SPP1+-of-myeloid and myofibroblast-of-stromal fractions (predicted rho > 0).
Decision statistic: two-sided Monte-Carlo permutation p of Spearman rho, B = 10,000,
p = (b + 1)/(B + 1) with b = #{|rho*| >= |rho_obs|}, the labels of ONE fraction permuted, average ranks for
ties, seed from config. A Clopper-Pearson interval for b/B and a bootstrap CI for rho are reported and are
never verdict inputs.

R11 gate (exact integer rule `3 * n_pass >= 2 * n_both`): *FAP* log1p-CP10K higher in the `Myofibroblasts`
pseudobulk than in the pooled `Stromal 1/2/3` comparator in >= 2/3 of the tumours having both pseudobulks;
if *FAP* is detected (>= 1 UMI in the myofibroblast pseudobulk) in fewer than half of those pseudobulks,
the same rule is evaluated on the `CAF_ACTIVATION` set score and the substitution is recorded.

Outputs results/tables/aim1_correlation_per_tumour.tsv, _correlation_targets.tsv, _r11_fap_gate.tsv.
The shared implementation is analysis/lib/run_correlation.py (Aim 2 reuses it descriptively).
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
    ap.add_argument("--aim", type=int, default=1)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg(args.aim)
    mode = analysis_mode(cfg, log=log)   # C6 gate / amendment 3 (exits on STOP)
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["cohort"])
    np.random.seed(int(cfg["seed"]))

    out_targets = TABLES / f"aim{args.aim}_correlation_targets.tsv"
    if out_targets.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_targets.name)
        return 0

    groups = load_groups(cohort)
    frac, gate, targets = run_correlation(cfg, cohort, groups, log)
    write_table(frac, TABLES / f"aim{args.aim}_correlation_per_tumour.tsv")
    write_table(gate, TABLES / f"aim{args.aim}_r11_fap_gate.tsv")
    write_table(targets, out_targets)
    log.info("wrote %s (%d rows), per-tumour fractions for %d tumours", out_targets.name, len(targets),
             len(frac))

    gate_sum = gate[gate["sample"] == "SUMMARY"]
    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "n_used for R10 / R11 is the number of tumours passing BOTH parent-compartment thresholds",
         "options": "all 23 tumours | tumours passing both minimums",
         "choice": f">= {cfg['inclusion']['min_parent_cells']} usable parent cells in both compartments and "
                   f">= {cfg['inclusion']['min_cells_per_sample']} annotated cells",
         "reason": "plan §7.2 'Usable tumours' and §7.4.3 row 2",
         "plan_section": "§7.2, §7.4.3"},
        {"finding": "the correlation is computed on fractions with Spearman on average ranks",
         "options": "fractions | continuity-corrected logit fractions",
         "choice": "fractions k/N, as the plan names them; the logits are in the same table",
         "reason": "plan §7.2 R10/R11 names the fractions. Correction (stats-audit round 2, A6): the earlier "
                   "wording 'Spearman is invariant to the monotone logit transform, so the transform cannot "
                   "change rho' was WRONG - the plan's transform is the continuity-corrected "
                   "logit((k + 0.5)/(N + 1)), which is not a monotone function of k/N across samples when N "
                   "differs, so rho does change (R10 0.575 on fractions vs 0.553 on corrected logits for the "
                   "same pair and the same 19 tumours, see Aim 3a). The verdict uses the fractions the plan "
                   "names and is unaffected",
         "plan_section": "§7.2 R10/R11"},
        {"finding": "R11 gate statistic actually used",
         "options": "FAP log1p-CP10K | CAF_ACTIVATION score (FAP detected in < 50 % of pseudobulks)",
         "choice": str(gate_sum["statistic"].iloc[0]) if not gate_sum.empty else "not evaluable",
         "reason": "plan §7.2 R11 gate with the '>= 1 FAP UMI' detection definition (round-3 C8)",
         "plan_section": "§7.2 R11 gate"},
    ])
    log.info("15_aim1_correlation finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
