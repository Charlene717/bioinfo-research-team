#!/usr/bin/env python
"""28 - Aim 2 (KUL3) consistency labels and the assembled headline scorecard (plan §7.5, §10).

Run from the project root:
    python analysis/28_aim2_scorecard.py [--cohort KUL3] [--force]

KUL3 issues NO verdict, carries NO q column and the word "replicated" is not used. Each SMC-testable
target gets a KUL3 direction, effect size and exact interval and a **consistency label** by §7.5:
  directionally consistent  same sign as SMC AND overlapping exact intervals
  not consistent            opposite sign with non-overlapping intervals
  inconclusive              anything else (a point estimate of exactly 0 has no sign)
  not testable              label missing, thresholds unmet, or n_used <= 4 after zero-dropping
R10 / R11: descriptive rho only, no consistency label (round-3 C12).
R12 is not an independent test: it is one row summarising sign agreement between the cohorts for R1, R4
and R7 (plan §7.2 R12).

The same trap gate as analysis/18 applies before anything is written. Outputs
results/tables/scorecard_KUL3.tsv and the assembled results/tables/reproduction_scorecard.tsv
(SMC rows + KUL3 rows, one row per target and cohort).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib import verdicts as V  # noqa: E402
from lib.aim import analysis_mode, append_decisions, check_trap_gate, load_cfg  # noqa: E402
from lib.common import ROOT, TABLES, require_root, setup_log  # noqa: E402
from lib.scorecard import (AIM2_EXTRA_COLUMNS, TARGET_POPULATIONS, ControlState, controls_string,  # noqa: E402
                           DEVIATION_COLUMNS, canonical_verdict_columns, empty_row, finalise,
                           kul3_thresholds_met, label_scorecard, preregistered_scorecard,
                           r12_summary, rename_deviation_verdicts)
from lib.tableio import read_table_numeric, write_table  # noqa: E402

COMPOSITION = ["R1", "R4", "R7"]
EXPRESSION = ["R3", "R5b", "R9"]
SANITY = ["R2", "R5a", "R8"]
PARENT_OF = {"R1": "Stromal cells", "R3": "Stromal cells", "R4": "Myeloids", "R5a": "Myeloids",
             "R5b": "Myeloids", "R7": "T cells", "R8": "T cells", "R9": "T cells", "R2": "Stromal cells"}


def bool_of(v) -> bool:
    return str(v).strip().lower() in ("true", "1", "yes")


def smc_row(smc: pd.DataFrame, target_id: str) -> dict:
    sub = smc[smc.target_id == target_id]
    if sub.empty:
        return {"smc_effect": np.nan, "smc_ci_low": np.nan, "smc_ci_high": np.nan, "smc_verdict": "absent"}
    r = sub.iloc[0]
    return {"smc_effect": float(r.get("effect", np.nan)), "smc_ci_low": float(r.get("ci_low", np.nan)),
            "smc_ci_high": float(r.get("ci_high", np.nan)), "smc_verdict": str(r.get("verdict", ""))}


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
    np.random.seed(int(cfg["seed"]))
    conf = dict(cfg["reporting"]["confidence_from_targets_doc"])
    min_n_interval = int(cfg["inclusion"]["min_n_used_for_interval"])
    need_all = cfg["reporting"]["kul3_consistency_requires_all_pairs"]     # amendment 2 (D10, m-3)
    need_core = int(need_all["core"])
    need_border = int(need_all["border"])

    out_cohort = ROOT / str(aim_cfg["reporting"]["scorecard_cohort_file"])
    if out_cohort.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_cohort.name)
        return 0

    gate = check_trap_gate(cfg, log=log)
    smc_path = ROOT / str(aim_cfg["reporting"]["smc_scorecard_file"])
    if not smc_path.exists():
        log.error("%s missing: run analysis/18 (Aim-1 scorecard) first", smc_path.name)
        return 1
    # the SMC scorecard carries its verdicts under `verdict_deviation_A3` in deviation mode (round 1, Major 1)
    smc = canonical_verdict_columns(read_table_numeric(smc_path))
    status_path = TABLES / f"controls_status_{cohort}.tsv"
    if not status_path.exists():
        log.error("%s missing: run analysis/20 first", status_path.name)
        return 1
    status = read_table_numeric(status_path)
    c8_path = TABLES / "c8_summary.tsv"
    # fail closed on missing controls (amendment 2, M-3); C6 is not a KUL3 gate (D6)
    state = ControlState(status, read_table_numeric(c8_path) if c8_path.exists() else None, cohort,
                         require_c6=False)          # C6 is not a KUL3 gate (D6); the mode logic ran above
    c3 = {p_: state.passes("C3", p_) for p_ in TARGET_POPULATIONS}
    c4 = {str(r.scope): bool_of(r.flag) for r in status[status.control == "C4"].itertuples()}
    c8_pass = state.c8_pass

    comp = read_table_numeric(TABLES / f"aim{args.aim}_composition_estimates.tsv")
    expr = read_table_numeric(TABLES / f"aim{args.aim}_expression_targets.tsv")
    sanity = read_table_numeric(TABLES / f"aim{args.aim}_annotation_sanity_summary.tsv").set_index("target_id")
    corr_path = TABLES / f"aim{args.aim}_correlation_targets.tsv"
    corr = read_table_numeric(corr_path) if corr_path.exists() else pd.DataFrame()

    rows = []
    for contrast_role, need in (("primary", need_core), ("secondary", need_border)):
        sub_all = comp[comp.contrast_role == contrast_role] if "contrast_role" in comp.columns else comp
        for t in COMPOSITION:
            sub = sub_all[(sub_all.target_id == t) & (sub_all.analysis == "primary")]
            pop_label = {"R1": "Myofibroblasts", "R4": "SPP1+", "R7": "Regulatory T cells"}[t]
            parent = PARENT_OF[t]
            smc_r = smc_row(smc, t)
            if sub.empty:
                rows.append(empty_row(target_id=t, cohort=cohort, population=pop_label,
                                      parent_compartment=parent, family="consistency_check",
                                      consistency_label=V.CONSISTENCY_LABELS["not_testable"],
                                      consistency_rule_id="7.5-not_testable", **smc_r,
                                      confidence_from_targets_doc=conf.get(t, ""), traps_connected=True,
                                      notes=f"{contrast_role} contrast: no estimate row"))
                continue
            r = sub.iloc[0]
            label, rule_id, note = V.consistency_label(
                label_present=str(r.get("labels_used", "")) != "none present",
                thresholds_met=kul3_thresholds_met(int(r["n_pairs_total"]), contrast_role, cfg), n_used=int(r["n_pairs_used"]),
                min_n_used_for_interval=min_n_interval, kul_effect=float(r["effect"]),
                kul_ci_low=float(r["ci_low"]), kul_ci_high=float(r["ci_high"]),
                smc_effect=smc_r["smc_effect"], smc_ci_low=smc_r["smc_ci_low"],
                smc_ci_high=smc_r["smc_ci_high"])
            rows.append(empty_row(
                target_id=t, cohort=cohort, contrast=f"{r['contrast']} ({contrast_role})",
                population=pop_label, parent_compartment=parent, n_pairs_total=int(r["n_pairs_total"]),
                n_pairs_used=int(r["n_pairs_used"]), n_pairs_zero_both=int(r["n_pairs_zero_both"]),
                n_pairs_zero_one=int(r["n_pairs_zero_one"]), n_concordant_pairs=int(r["n_concordant_pairs"]),
                effect_measure=str(r["effect_measure"]), effect=float(r["effect"]),
                ci_low=float(r["ci_low"]), ci_high=float(r["ci_high"]),
                ci_level_exact=float(r["ci_level_exact"]), loo_min=float(r.get("loo_min", np.nan)),
                loo_max=float(r.get("loo_max", np.nan)), effect_weighted=float(r.get("effect_weighted", np.nan)),
                effect_count_model=float(r.get("effect_count_model", np.nan)),
                ci_low_count=float(r.get("ci_low_count", np.nan)),
                ci_high_count=float(r.get("ci_high_count", np.nan)),
                count_model_used=str(r.get("count_model_used", "")), p_exact=float(r["p_exact"]),
                p_min_attainable=float(r["p_min_attainable"]), q_BH=np.nan, family="consistency_check",
                c4_flag=bool_of(r.get("c4_flag", False)),
                unknown_pct_tumour=float(r.get("unknown_pct_tumour", np.nan)),
                unknown_pct_normal=float(r.get("unknown_pct_normal", np.nan)),
                annotation_completeness_flag=bool_of(r.get("annotation_completeness_flag", False)),
                parent_cells_min=float(r.get("parent_cells_min", np.nan)),
                parent_cells_median=float(r.get("parent_cells_median", np.nan)),
                logit_se_max=float(r.get("logit_se_max", np.nan)),
                confidence_from_targets_doc=conf.get(t, ""), verdict="", verdict_rule_id="",
                consistency_label=label, consistency_rule_id=rule_id, consistency_notes=note, **smc_r,
                gating_controls_passed=controls_string(status, [parent, pop_label], {"C8": c8_pass}),
                traps_connected=True,
                notes=f"KUL3 {contrast_role} contrast; no verdict, no q, no significance criterion "
                      f"(plan §7.5). {r.get('notes', '') or ''}"))

        sub_e = expr[expr.contrast_role == contrast_role] if "contrast_role" in expr.columns else expr
        for t in EXPRESSION:
            s = sub_e[(sub_e.target_id == t)]
            if t == "R9":
                s = s[s.version == "cd8_t_cells"]
            parent = PARENT_OF[t]
            smc_r = smc_row(smc, t)
            if s.empty:
                continue
            r = s.iloc[0]
            label, rule_id, note = V.consistency_label(
                label_present=True,
                thresholds_met=kul3_thresholds_met(int(r["n_complete_pairs"]), contrast_role, cfg), n_used=int(r["n_complete_pairs"]),
                min_n_used_for_interval=min_n_interval, kul_effect=float(r.get("effect", np.nan)),
                kul_ci_low=float(r.get("ci_low", np.nan)), kul_ci_high=float(r.get("ci_high", np.nan)),
                smc_effect=smc_r["smc_effect"], smc_ci_low=smc_r["smc_ci_low"],
                smc_ci_high=smc_r["smc_ci_high"])
            rows.append(empty_row(
                target_id=t, cohort=cohort, contrast=f"{r['contrast']} ({contrast_role})",
                population=str(r["population"]), parent_compartment=parent,
                effect_measure=str(r.get("effect_measure", "")), effect=float(r.get("effect", np.nan)),
                ci_low=float(r.get("ci_low", np.nan)), ci_high=float(r.get("ci_high", np.nan)),
                ci_level_exact=float(r.get("ci_level_exact", np.nan)), q_BH=np.nan,
                family="consistency_check", n_complete_pairs=int(r["n_complete_pairs"]),
                set_rule_met=bool_of(r.get("set_rule_met", False)),
                stress_adjusted_set_rule_met=bool_of(r.get("stress_set_rule_met", False)),
                c4_flag=c4.get(parent, False), confidence_from_targets_doc=conf.get(t, ""),
                consistency_label=label, consistency_rule_id=rule_id, consistency_notes=note, **smc_r,
                gating_controls_passed=controls_string(status, [parent, "SPP1+"] if t == "R5b" else [parent],
                                                       {"C8": c8_pass}),
                traps_connected=True,
                notes=f"KUL3 {contrast_role} contrast; set-rule columns are DESCRIPTIVE - no significance "
                      f"criterion is applied in KUL3 (plan §7.5). {r.get('note', '') or ''}"))

    # ---- annotation sanity in KUL3 (label vocabulary, no consistency label needed)
    for t in SANITY:
        if t not in sanity.index:
            continue
        r = sanity.loc[t]
        parent = PARENT_OF[t]
        for col in ("label_present", "comparator_present"):
            if col not in sanity.columns:
                raise SystemExit(f"ERROR: annotation-sanity summary lacks {col}; re-run analysis/22 (m-9)")
        label, rule_id, note = V.verdict_annotation_sanity(
            label_present=bool_of(r["label_present"]), comparator_present=bool_of(r["comparator_present"]),
            c5_pass=state.c5_for_target(t, str(r.get("population", ""))),
            complete_pairs_rule_applies=False, n_complete_pairs=0, min_complete_pairs=0,
            c3_applies=bool_of(r.get("c3_applies", False)), c3_pass=(c3["SPP1+"] if t == "R5a" else True),
            set_rule_met=bool_of(r.get("set_rule_met", False)),
            direction_against_label=bool_of(r.get("direction_against_label", False)))
        rows.append(empty_row(
            target_id=t, cohort=cohort, contrast=str(r.get("contrast", "")),
            population=str(r.get("population", "")), parent_compartment=parent,
            effect_measure="per-sample support count (no significance criterion in KUL3)",
            n_pairs_total=int(r.get("n_core_samples", 0) or 0),
            n_concordant_pairs=int(r.get("n_supporting_core_samples", 0) or 0),
            set_rule_met=bool_of(r.get("set_rule_met", False)), family="annotation_sanity",
            c4_flag=c4.get(parent, False), confidence_from_targets_doc=conf.get(t, ""),
            verdict=label, verdict_rule_id=rule_id,
            gating_controls_passed=controls_string(status, [parent, str(r.get("population", ""))],
                                                   {"C8": c8_pass}),
            traps_connected=True,
            notes="; ".join(x for x in [note, str(r.get("notes", "")),
                                        "annotation-sanity row: not evidence about the paper"] if x
                            and x != "nan")))

    # ---- R10 / R11 descriptive, no consistency label (round-3 C12)
    for _, r in corr.iterrows():
        rows.append(empty_row(
            target_id=str(r["target_id"]), cohort=cohort, contrast="across KUL3 core samples",
            population=str(r["variable_x"]), parent_compartment="see Aim 1",
            effect_measure=str(r["effect_measure"]), effect=float(r["rho"]),
            ci_low=float(r.get("boot_ci_low", np.nan)), ci_high=float(r.get("boot_ci_high", np.nan)),
            p_exact=float(r["p_perm"]), q_BH=np.nan, n_pairs_used=int(r["n_used"]),
            family="descriptive", confidence_from_targets_doc=conf.get(str(r["target_id"]), ""),
            consistency_label=V.CONSISTENCY_LABELS["no_label_computed"], consistency_rule_id="7.5-C12",
            **smc_row(smc, str(r["target_id"])), traps_connected=True,
            notes=str(r.get("notes", ""))))

    # ---- R12 (amendment 2, D18 / m-4): k of 3 of R1/R4/R7 directionally consistent, no label of its own
    prim = {x["target_id"]: str(x.get("consistency_label", "")) for x in rows
            if x["target_id"] in COMPOSITION and str(x.get("contrast", "")).endswith("(primary)")}
    k, text = r12_summary(prim)
    rows.append(empty_row(
        target_id="R12", cohort=cohort, contrast="core vs normal (primary) compared with SMC",
        population="R1 + R4 + R7", parent_compartment="three compartments",
        effect_measure="k of 3 targets directionally consistent (no test, no label)", effect=float(k),
        family="consistency_check", traps_connected=True, consistency_label="",
        consistency_rule_id="7.5-R12", notes=f"{text}. R12 is not an independent test (plan §7.2 R12, §7.5)."))

    kul = label_scorecard(finalise(rows, AIM2_EXTRA_COLUMNS + DEVIATION_COLUMNS), mode)
    kul["traps_connected"] = gate["traps"]
    write_table(rename_deviation_verdicts(kul, mode), out_cohort)
    log.info("wrote %s (%d rows)", out_cohort.name, len(kul))

    combined = label_scorecard(
        finalise(pd.concat([smc, kul], ignore_index=True).to_dict("records"),
                 AIM2_EXTRA_COLUMNS + DEVIATION_COLUMNS), mode)
    # round 1, Major 1: the plan's deliverable holds only the pre-registered outcome
    write_table(preregistered_scorecard(combined, mode), ROOT / str(aim_cfg["reporting"]["scorecard_file"]))
    log.info("wrote %s (%d rows: %d SMC + %d KUL3)",
             Path(str(aim_cfg["reporting"]["scorecard_file"])).name, len(combined), len(smc), len(kul))
    if mode["deviation"]:
        write_table(rename_deviation_verdicts(combined, mode), ROOT / str(mode["scorecard_file"]))
        log.warning("deviation analysis: the combined scorecard is also written to %s (columns "
                    "verdict_deviation_A3 / consistency_label_deviation_A3); %s holds only the "
                    "pre-registered result '%s'", mode["scorecard_file"],
                    Path(str(aim_cfg["reporting"]["scorecard_file"])).name, mode["verdict_preregistered"])
    def _first(*vals):
        for v in vals:
            if isinstance(v, str) and v.strip():
                return v
        return ""

    for r in kul.itertuples():
        log.info("  %-4s %-20s %-30s %s", r.target_id, r.family,
                 _first(r.consistency_label, r.verdict), _first(r.consistency_rule_id, r.verdict_rule_id))

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "KUL3 rows labelled 'not testable' carry estimates whose intervals exclude 0 "
                    "(round 1, Minor 5 / domain review R12)",
         "options": "print the label alone | print the estimate and interval beside it",
         "choice": "the estimate, its interval and the number of usable pairs are printed beside every "
                   "'not testable' label, with the sentence that a label is an inclusion outcome and not a "
                   "null; the frozen label and the frozen inclusion rule are unchanged",
         "reason": "a reader otherwise takes the absence of a label for an absence of signal",
         "plan_section": "§7.5"},
        {"finding": "in deviation mode the combined scorecard held unqualified verdict columns "
                    "(round 1, Major 1)",
         "options": "keep the unqualified names | rename them in the deviation outputs",
         "choice": "reproduction_scorecard.tsv holds only 'not issued (C6 STOP)'; scorecard_KUL3.tsv and "
                   "deviation_A3_scorecard.tsv carry verdict_deviation_A3 / "
                   "consistency_label_deviation_A3 / smc_verdict_deviation_A3",
         "reason": "the pre-registered deliverable may not contain post-data verdicts",
         "plan_section": "§10, §14"},
        {"finding": "the KUL3 consistency label needs the SMC interval of the same target",
         "options": "recompute SMC here | read results/tables/scorecard_SMC.tsv",
         "choice": "read the frozen Aim-1 scorecard; a missing SMC row makes the KUL3 row descriptive",
         "reason": "one source of numbers (CLAUDE.md rule 2); §7.5 compares the two intervals",
         "plan_section": "§7.5"},
        {"finding": "the KUL3 thresholds for a consistency label",
         "options": "any number of pairs | all eligible pairs",
         "choice": f"all {need_core} eligible core pairs (or all {need_border} border pairs); n_used <= "
                   f"{min_n_interval - 1} after zero-dropping -> not testable",
         "reason": "plan §6 usable-pair bar for KUL3 and §7.5 'not testable'",
         "plan_section": "§6, §7.5"},
        {"finding": "R12 is a summary row, not a test",
         "options": "give R12 a p | count sign agreements",
         "choice": "count of sign agreements for R1, R4, R7 between SMC and the KUL3 primary contrast",
         "reason": "plan §7.2 R12",
         "plan_section": "§7.2"},
    ])
    log.info("28_aim2_scorecard finished")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
