#!/usr/bin/env python
"""24 - R6 in KUL3: exploratory myeloid-state composition, nominal p only (plan §7.2 "R6 - status", §7.3 item 3).

Run from the project root:
    python analysis/24_aim2_r6_exploratory.py [--cohort KUL3] [--force]

`Anti-inflammatory` does not exist in the SMC annotation, so R6 is *not testable* in SMC (reported as
such, never as absence) and sits in the EXPLORATORY family, examined in KUL3 only: n = 5 core-vs-normal
pairs with its own interval, **nominal p only - no q, no BH, no verdict vocabulary**. M1/M2 language is
not used: "pro-/anti-inflammatory" is a label, not a polarity. A failure here must not be counted against
the paper (its original confidence was "low", figure title only).

Outputs results/tables/aim2_exploratory_r6_estimates.tsv and _per_patient.tsv.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib.aim import analysis_mode, append_decisions, load_cell_counts, load_cfg  # noqa: E402
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.run_composition import run_composition  # noqa: E402
from lib.tableio import read_table_numeric, write_table  # noqa: E402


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

    out = TABLES / f"aim{args.aim}_exploratory_r6_estimates.tsv"
    if out.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out.name)
        return 0

    cell_counts = load_cell_counts()
    labels = [str(x) for x in cfg["populations"]["R6"]["numerator"]]
    present = sorted(set(cell_counts.loc[cell_counts.cohort == cohort, "cell_subtype"]) & set(labels))
    log.info("R6 labels present in %s: %s", cohort, present or "none")
    if not present:
        write_table(pd.DataFrame([{"cohort": cohort, "target_id": "R6", "verdict": "not testable",
                                   "note": "neither R6 label exists in this cohort"}]), out)
        return 0

    status_path = TABLES / f"controls_status_{cohort}.tsv"
    c4_flags = {}
    if status_path.exists():
        status = read_table_numeric(status_path)
        c4_flags = {str(r.scope): str(r.flag).strip().lower() in ("true", "1")
                    for r in status[status.control == "C4"].itertuples()}

    parts, pair_parts = [], []
    parent = str(cfg["populations"]["R6"]["denominator_cell_type"])
    excluded = [str(x) for x in cfg["inclusion"]["excluded_subtypes_from_numerator_and_denominator"]]
    for contrast in contrasts:
        # each label separately (the plan's statement is directional per label), plus the pair of labels
        for label in present:
            cfg_local = {**cfg}
            cfg_local["populations"] = {**cfg["populations"],
                                        "R6": {**cfg["populations"]["R6"], "numerator": [label],
                                               "cohorts": [cohort]}}
            est, pairs = run_composition(cfg_local, cohort, contrast, ["R6"], log, include_unpaired=False,
                                        c4_flags=c4_flags, family_label="exploratory")
            if not est.empty:
                est["r6_label"] = label
                est["contrast_role"] = "primary" if contrast == contrasts[0] else "secondary"
                parts.append(est)
            if not pairs.empty:
                pairs["r6_label"] = label
                pair_parts.append(pairs)
    if not parts:
        log.error("R6 produced no estimate")
        return 1
    est = pd.concat(parts, ignore_index=True)
    est["family"] = "exploratory"
    est["q_BH"] = np.nan
    est["reporting_rule"] = ("nominal p only - no q, no BH, no verdict; a failure is not counted against "
                             "the paper (plan §7.2 R6, §7.3 item 3)")
    est["wording_rule"] = "M1/M2 language is not used; pro-/anti-inflammatory is a label, not a polarity"
    write_table(est, out)
    write_table(pd.concat(pair_parts, ignore_index=True), TABLES / f"aim{args.aim}_exploratory_r6_per_patient.tsv")
    log.info("wrote %s (%d rows) - parent compartment %s, excluded labels %s", out.name, len(est), parent,
             excluded)

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "R6 names two labels with opposite predicted directions",
         "options": "one row for both labels pooled | one row per label",
         "choice": "one row per label (Anti-inflammatory predicted up, Pro-inflammatory predicted down), "
                   "both contrasts, nominal p only",
         "reason": "plan §7.2 R6 states the two directions separately; pooling them would cancel",
         "plan_section": "§7.2 R6"},
        {"finding": "R6 stays outside the confirmatory family",
         "options": "add it to m | keep it exploratory",
         "choice": "exploratory family, no q column; m stays 8",
         "reason": "plan §7.3 item 3 and the R6 status paragraph",
         "plan_section": "§7.3"},
    ])
    log.info("24_aim2_r6_exploratory finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
