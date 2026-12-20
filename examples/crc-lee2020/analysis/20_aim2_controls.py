#!/usr/bin/env python
"""20 - Aim 2 (KUL3) gating controls C2, C3, C4, C5 (plan §7.0), run with literally the same code as Aim 1.

Run from the project root:
    python analysis/20_aim2_controls.py [--cohort KUL3] [--force]

C4 is computed for BOTH KUL3 contrasts (core vs normal and border vs normal; never pooled) and the flag
recorded per compartment is the OR over the two, with the per-contrast rows kept in the C4 tables.
C6 and C7 are specified for the discovery cohort in the plan and are not run here (config/aim-2.yaml,
D6 accepted by amendment 2): KUL3 issues no verdict, so a STOP gate on its epithelium would gate nothing.

Exit codes: 0 fine, 1 input/configuration error.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from lib.aim import analysis_mode, append_decisions, load_cfg  # noqa: E402
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.run_controls import run_controls  # noqa: E402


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
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["cohort"])
    contrasts = [str(aim_cfg["contrast_primary"]), str(aim_cfg["contrast_secondary"])]
    np.random.seed(int(cfg["seed"]))
    log.info("Aim %s controls: cohort=%s contrasts=%s seed=%s", args.aim, cohort, contrasts, cfg["seed"])

    status_path = TABLES / f"controls_status_{cohort}.tsv"
    if status_path.exists() and not args.force:
        log.info("%s exists; use --force to recompute", status_path.name)
        return 0

    run_controls(cfg, args.aim, cohort, contrasts, log)

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "the KUL3 control-status row for C6 reported `passes = True` for a control that was "
                    "not run (stats-audit round 1, Minor 7)",
         "options": "leave True | write NA",
         "choice": "`passes = NA` for a control that was not run in this cohort; C6 is not a KUL3 gate (D6), "
                   "so no downstream rule reads it, and a reader no longer sees a pass that never happened",
         "reason": "a control that was not run has no outcome",
         "plan_section": "§7.0 C6"},
        {"finding": "C4 in KUL3 has two contrasts (core and border), which are never pooled",
         "options": "core only | border only | both, flag = OR",
         "choice": "both contrasts computed; the per-compartment flag is the OR, per-contrast rows kept",
         "reason": "plan §7.0 C4 names the KUL3 majority counts for core (4/5) and border (5/6) separately; "
                   "§6 forbids pooling core and border",
         "plan_section": "§7.0 C4, §6"},
        {"finding": "C6 and C7 are written for the discovery cohort",
         "options": "run them in KUL3 too | report the colonocyte score descriptively",
         "choice": "not run in KUL3; KUL3 issues no verdict, so there is nothing for a STOP gate to protect",
         "reason": "plan §7.0 C6 states the rule over the 10 SMC pairs; C7 is defined against the pooled "
                   "normal-mucosa epithelial reference of the discovery cohort (accepted by amendment 2, D6)",
         "plan_section": "§7.0 C6, C7; §7.5"},
        {"finding": "the KUL3 C4 flag is close to uninformative at n = 5 (37.5 % null firing)",
         "options": "suppress it | report it with the audit's null rate",
         "choice": "reported, with the audit's null firing rate named in the control table note",
         "reason": "plan audit round 3 §4 and plan §7.0 C4: the flag changes no verdict anywhere",
         "plan_section": "§7.0 C4"},
    ])
    log.info("20_aim2_controls finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
