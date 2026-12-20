#!/usr/bin/env python
"""12 - Aim 1 (SMC) composition targets R1, R4, R7 with every pre-specified sensitivity (plan §7.2).

Run from the project root:
    python analysis/12_aim1_composition.py [--cohort SMC] [--contrast tumour_vs_normal]
                                           [--targets R1,R4,R7] [--force]

Primary per target: paired within-compartment fraction, logit((k+0.5)/(N+1)), exact two-sided Wilcoxon
signed-rank on the paired differences, Hodges-Lehmann pseudomedian with the exact Walsh-average interval
at the smallest attainable level >= 0.95, the co-primary binomial GLM with patient as a fixed effect
(quasi-binomial scale, t(df_resid) interval, Mantel-Haenszel fallback) and the precision-weighted
estimate; leave-one-patient-out range reported.

Sensitivity rows, identical downstream steps (plan §7.2 Sensitivities 1-5 and the secondary contrast):
  sens_min50 | sens_retain_excluded | sens_clr | sens_bca | sens_gee | sens_unpaired

Outputs results/tables/aim1_composition_estimates.tsv and aim1_composition_per_patient.tsv.
No verdict here: BH over the m = 8 family and the §7.4.1 precedence list run in analysis/18 behind the
trap gate. The shared implementation is analysis/lib/run_composition.py (Aim 2 uses the same code).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from lib.aim import analysis_mode, append_decisions, load_cfg  # noqa: E402
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.run_composition import run_composition  # noqa: E402
from lib.tableio import read_table_numeric, write_table  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aim", type=int, default=1)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--contrast", default=None)
    ap.add_argument("--targets", default="R1,R4,R7")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg(args.aim)
    mode = analysis_mode(cfg, log=log)   # C6 gate / amendment 3 (exits on STOP)
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["cohort"])
    contrast = args.contrast or str(aim_cfg.get("contrast", aim_cfg.get("contrast_primary")))
    np.random.seed(int(cfg["seed"]))
    targets = [t.strip() for t in args.targets.split(",") if t.strip()]

    out_est = TABLES / f"aim{args.aim}_composition_estimates.tsv"
    out_pat = TABLES / f"aim{args.aim}_composition_per_patient.tsv"
    if out_est.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_est.name)
        return 0

    status_path = TABLES / f"controls_status_{cohort}.tsv"
    if not status_path.exists():
        log.error("%s missing: run analysis/10 (gating controls) first (plan §11 task 6)", status_path.name)
        return 1
    status = read_table_numeric(status_path)
    c4_flags = {str(r.scope): str(r.flag).strip().lower() in ("true", "1")
                for r in status[status.control == "C4"].itertuples()}

    est, pairs = run_composition(cfg, cohort, contrast, targets, log, include_unpaired=True,
                                c4_flags=c4_flags, family_label="confirmatory")
    if est.empty:
        log.error("no composition target produced an estimate for %s", cohort)
        return 1
    write_table(est, out_est)
    write_table(pairs, out_pat)
    log.info("wrote %s (%d rows) and %s (%d pair rows)", out_est.name, len(est), out_pat.name, len(pairs))

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "zero-in-both pairs contribute a difference of exactly 0 and are then dropped",
         "options": "drop before the difference | difference 0, then zero_method='wilcox' drops it",
         "choice": "difference set to exactly 0, counted in n_pairs_zero_both, dropped by zero_method=wilcox; "
                   "n_used (and so p_min_attainable and the interval level) is the realised n",
         "reason": "plan §6 'Zero-count pairs' and §7.4.1; this is what the `proportions` trap checks",
         "plan_section": "§6, §7.2, §7.4.1"},
        {"finding": "the 20/50-cell minimum applies to the denominator of the analysis it is used in",
         "options": "always usable parent cells | always all compartment cells | per analysis",
         "choice": "usable parent cells in the primary and the >= 50 row; all compartment cells in the "
                   "retain-excluded sensitivity",
         "reason": "plan amendment 1 (§6; config inclusion.min_parent_cells_counts)",
         "plan_section": "§6 (amendment 1)"},
        {"finding": "annotation-completeness flag needs an aggregation over samples",
         "options": "per-pair gaps | compartment-level means",
         "choice": f"flag iff |mean tumour % - mean normal %| > {cfg['inclusion']['unknown_gap_flag_pp']} pp; "
                   "the number of pairs whose own gap exceeds the threshold is reported beside it",
         "reason": "the plan states the rule at compartment level without naming the aggregation (accepted by amendment 2, D7)",
         "plan_section": "§6 'Unannotated cells'"},
        {"finding": "the unpaired secondary contrast must not double-count the paired patients",
         "options": "all 23 tumours vs 10 normals | 13 tumour-only patients vs 10 normals",
         "choice": "13 tumour-only patients (design_role == tumour_only) vs the 10 normals",
         "reason": "plan §6 / §7.2 (round-2 Major 1): the 23-vs-10 version shared 10 patients between arms",
         "plan_section": "§6, §7.2"},
    ])
    log.info("12_aim1_composition finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
