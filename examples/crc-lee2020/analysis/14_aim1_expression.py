#!/usr/bin/env python
"""14 - Aim 1 (SMC) expression targets R3, R5b, R9 by pseudobulk PyDESeq2 (plan §7.2, §7.4.2).

Run from the project root:
    python analysis/14_aim1_expression.py [--cohort SMC] [--contrast tumour_vs_normal]
                                          [--targets R3,R5b,R9] [--force]

Exactly as specified: paired `~ patient + class`; low-count filter `counts >= 10 in >= 5 samples` FIRST;
size factors and dispersions on the full filtered matrix; `cooks_filter=False`,
`independent_filter=False`, `refit_cooks=False`; UNSHRUNKEN log2FC for inference; NA genes listed by name
and entering the within-set BH and the Simes combination with p = 1 at the full set size k; the
stress-covariate model `~ patient + stress + class` reported unconditionally beside the main analysis,
which stays the verdict of record.

R9 carries its verdict from the `CD8+ T cells` version, with the all-T and Treg-excluded versions beside
it, plus the proportion-versus-within-population decomposition of the aggregate change.

Outputs results/tables/aim1_expression_per_gene.tsv, _targets.tsv, _pairs.tsv, aim1_r9_decomposition.tsv,
aim1_r9_subtype_composition.tsv. No verdict here: §7.4.2 runs in analysis/18 behind the trap gate.
The shared implementation is analysis/lib/run_expression.py (Aim 2 uses the same code).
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
    ap.add_argument("--aim", type=int, default=1)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--contrast", default=None)
    ap.add_argument("--targets", default="R3,R5b,R9")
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

    out_targets = TABLES / f"aim{args.aim}_expression_targets.tsv"
    if out_targets.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_targets.name)
        return 0

    res = run_expression(cfg, cohort, contrast, targets, log, apply_significance=True)
    if res["targets"].empty:
        log.error("no expression target produced a result row for %s", cohort)
        return 1
    write_table(res["targets"], out_targets)
    write_table(res["genes"], TABLES / f"aim{args.aim}_expression_per_gene.tsv")
    write_table(res["pairs"], TABLES / f"aim{args.aim}_expression_pairs.tsv")
    write_table(res["decomposition"] if not res["decomposition"].empty
                else pd.DataFrame([{"note": "no decomposition rows"}]),
                TABLES / f"aim{args.aim}_r9_decomposition.tsv")
    write_table(res["composition"] if not res["composition"].empty
                else pd.DataFrame([{"note": "no composition rows"}]),
                TABLES / f"aim{args.aim}_r9_subtype_composition.tsv")
    log.info("wrote %s (%d target-version rows), per-gene (%d rows)", out_targets.name,
             len(res["targets"]), len(res["genes"]))
    if not res["decomposition"].empty:
        med = (res["decomposition"].groupby("gene")[["share_composition", "share_within"]].median())
        log.info("R9 decomposition (median share over pairs):\n%s", med.to_string())

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "the expression rows printed a model-based magnitude with no patient-level counterpart "
                    "(stats-audit round 1, Major 3)",
         "options": "report the model numbers alone | add the paired, distribution-free companion",
         "choice": "every expression target now also reports the k of n pairs in each direction, the exact "
                   "signed-rank p of the paired score and (for R5b) the single-gene version of the same "
                   "score plus the number of normal pseudobulks with zero UMI of the gene; all of it is "
                   "descriptive and no verdict rule reads it",
         "reason": "a family p of 1e-30 from 9-10 patients overstates the patient-level evidence; the "
                   "distribution-free floor at n = 9-10 is 0.0039 / 0.00195",
         "plan_section": "§7.2, §7.3"},
        {"finding": "the stress covariate must be the sample's compartment-level DISSOC_STRESS score",
         "options": "the C4 table's score (z over all C4 pairs) | recomputed over the samples in this model",
         "choice": "recomputed over exactly the samples entering the model, then centred",
         "reason": "the frozen scoring rule is 'z across the samples being compared, within compartment' "
                   "(plan §7.1); the C4 table's z-set is the C4 comparison, not this model's",
         "plan_section": "§7.1, §7.2 stress-adjusted bullet"},
        {"finding": "the family p of each expression target",
         "options": "minimum within-set BH q | Simes | the single gene's Wald p",
         "choice": "R5b: the SPP1 Wald p; R3 and R9: Simes at the full set size k (5 and 3), with NA set "
                   "genes entering at p = 1",
         "reason": "plan §7.3 table, round-3 C9 and audit answer (b): Simes equals the minimum within-set BH q",
         "plan_section": "§7.3, §7.4.2"},
        {"finding": "'the stress-adjusted model reverses sign' needs an operand",
         "options": "sum of signs (vacuous given the set rule) | mean adjusted log2FC over non-NA set genes",
         "choice": "R3/R9: reversed iff the mean stress-adjusted unshrunken log2FC over the non-NA set genes "
                   "is <= 0 (0 within tolerance counts as reversed); R5b: adjusted SPP1 log2FC <= 0; an empty or "
                   "missing stress score means the adjusted rule is not met",
         "reason": "D9 changed by amendment 2 (config de.stress_reverses_sign_R3_R9); plan C10",
         "plan_section": "§7.2, §7.4.2 row 5 (amendment 2)"},
        {"finding": "R9's verdict version and the decomposition",
         "options": "all T cells | Treg-excluded all T | CD8+ T cells",
         "choice": "CD8+ T cells carries the verdict; both all-T versions are reported; the aggregate change "
                   "is split exactly into composition shift and within-population change with UMI-share weights",
         "reason": "plan §7.2 R9 (established biology is CD8 exhaustion; PI item P7) and "
                   "docs/analysis-conventions.md ('more cells, or more per cell?')",
         "plan_section": "§7.2 R9"},
    ])
    log.info("14_aim1_expression finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
