#!/usr/bin/env python
"""10 - Aim 1 (SMC) gating controls C2, C3, C4, C5 and the C6 STOP gate (plan §7.0).

Run from the project root:
    python analysis/10_aim1_controls_c2_c6.py [--cohort SMC] [--contrast tumour_vs_normal] [--force]

Order matters (plan §11 task 6): nothing biological is interpreted until these are written.
  C2  compartment marker sanity      STOP for the affected compartment  -> results/tables/c2_*_<COHORT>.tsv
  C3  ambient / purity annex         blocks expression claims only      -> results/tables/c3_*_<COHORT>.tsv
  C4  dissociation-stress flag       NON-GATING flag, changes no verdict-> results/tables/c4_*_<COHORT>.tsv
  C5  patient coverage               target -> not testable             -> results/tables/c5_*_<COHORT>.tsv
  C6  colonocyte differentiation     STOP ALL BIOLOGY on failure        -> results/tables/c6_*_<COHORT>.tsv
plus results/tables/controls_status_<COHORT>.tsv, the one table the later scripts read.
The control code itself lives in analysis/lib/controls_bio.py + run_controls.py, so Aim 2 runs literally
the same code (analysis/20_aim2_controls.py).

Exit codes: 0 = frozen C6 passed (C4/C7 flags may be set); 4 = frozen C6 FAILED but the post-data
amendment-3 rule passes ("pre-registered STOP; deviation analysis permitted" - `make analysis` continues and
every later output is labelled `-A3`); 3 = C6 failed under both rules -> STOP all biology; 1 = input or
configuration error. A C2 failure does NOT stop the script: it is recorded per compartment and makes that
compartment's targets *inconclusive (control failed)* (§7.4.1 row 3 / §7.4.2 row 3).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from lib.aim import append_decisions, load_cfg  # noqa: E402
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.run_controls import run_controls  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aim", type=int, default=1)
    ap.add_argument("--cohort", default=None, help="default: the aim config's cohort")
    ap.add_argument("--contrast", default=None, help="default: the aim config's primary contrast")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg(args.aim)
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["cohort"])
    contrast = args.contrast or str(aim_cfg.get("contrast", aim_cfg.get("contrast_primary")))
    np.random.seed(int(cfg["seed"]))
    log.info("Aim %s controls: cohort=%s contrast=%s seed=%s", args.aim, cohort, contrast, cfg["seed"])

    status_path = TABLES / f"controls_status_{cohort}.tsv"
    if status_path.exists() and not args.force:
        log.info("%s exists; use --force to recompute", status_path.name)
        return 0

    res = run_controls(cfg, args.aim, cohort, [contrast], log)

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": f"C2 computed on cohort-pooled Cell_type pseudobulks for {cohort}",
         "options": "cohort-pooled pseudobulk ranks | per-sample ranks",
         "choice": "cohort-pooled CP10K; rank = 1 + number of compartments strictly higher; per-sample ranks "
                   "descriptive only",
         "reason": "D2 accepted by amendment 2 (config controls.C2_aggregation, C2_rank_definition)",
         "plan_section": "§7.0 C2 (amendment 2)"},
        {"finding": "C2 marker lists and should-be-absent rule",
         "options": "literal rank >= 3 | rank >= 3 OR >= 10-fold below the top compartment",
         "choice": "frozen config controls.C2_markers; should-be-absent passes iff rank >= "
                   f"{cfg['controls']['C2_should_be_absent_rank_min']} OR cp10k <= "
                   f"{cfg['controls']['C2_should_be_absent_max_fraction_of_top']} x top; Stromal/Epithelial "
                   "may swap with each other only",
         "reason": "D1 changed by amendment 2: the literal rank rule compares ambient/doublet loads among "
                   "non-expressing compartments",
         "plan_section": "§7.0 C2 (amendment 2)"},
        {"finding": "C3/C4/C6 sibling sets and z-scope",
         "options": "all subtype / compartment pseudobulks | eligible pseudobulks only",
         "choice": "siblings exclude excluded labels and the population's own labels and need >= 20 cells; z over "
                   "the eligible pseudobulks entering the comparison (C4/C6: the eligible pairs only)",
         "reason": "D3/D13 changed by amendment 2 (config scoring.z_scope, scoring.sibling_set)",
         "plan_section": "§7.1, §7.0 C3/C4/C6 (amendment 2)"},
        {"finding": f"C6 eligibility for {cohort}",
         "options": "all declared pairs | pairs with >= 20 epithelial cells in both members and both >= 200 cells",
         "choice": "pairs with both epithelial pseudobulks >= inclusion.min_cells_per_pseudobulk and both "
                   "members passing inclusion.min_cells_per_sample",
         "reason": "C6's n_used must be the number of epithelial pairs that 'pass the thresholds' (§7.0 C6)",
         "plan_section": "§7.0 C6"},
    ])

    if not res["c6_pass"]:
        if res.get("c6_pass_amendment3") and bool(cfg["controls"]["C6_amendment3"]["enabled"]):
            log.warning("C6 FAILED the frozen rule: the PRE-REGISTERED result is a STOP (no verdict issued). "
                        "The post-data amendment-3 rule passes (one-sided sign p = %.5g), so a labelled "
                        "deviation analysis is permitted (exit code 4).", res.get("sign_test_p_one_sided"))
            return 4
        log.error("C6 FAILED under the frozen rule AND under amendment 3: STOP all biology (plan §7.0 C6). "
                  "No composition, expression or correlation target may be computed.")
        return 3
    log.info("controls C2-C6 finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
