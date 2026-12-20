#!/usr/bin/env python
"""18 - Aim 1 (SMC) scorecard: BH over the m = 8 confirmatory family and ONE verdict per target
(plan §7.3, §7.4.1-§7.4.4, §10).

Run from the project root:
    python analysis/18_aim1_scorecard.py [--cohort SMC] [--force]

TRAP GATE (plan §11 task 10, §9 risk 9): this script REFUSES to write any verdict unless
`results/logs/trap_status.tsv`, written by `make test`, reports every trap of
`config: tests.required_connected_traps` as PASSED and is not older than `analysis/lib/`.

What it does, in order:
  1. trap gate; 2. read the control status (C2 per compartment, C3 per population, C5, C6, C8, C4 flags);
  3. collect each target's family p exactly as §7.3 names it (untested targets enter with p = 1, m stays 8);
  4. BH-FDR with m fixed at 8; 5. apply the four ordered precedence lists, which are first checked against
  `config: stats.verdict_precedence*`; 6. write results/tables/scorecard_SMC.tsv and, as the current
  headline table, results/tables/reproduction_scorecard.tsv (script 28 rewrites it with the KUL3 rows).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib import audit_notes as AN  # noqa: E402
from lib import stats as S  # noqa: E402
from lib import verdicts as V  # noqa: E402
from lib.aim import analysis_mode, append_decisions, check_trap_gate, load_cfg  # noqa: E402
from lib.common import ROOT, TABLES, require_root, setup_log  # noqa: E402
from lib.scorecard import (TARGET_COMPARTMENTS, TARGET_POPULATIONS, ControlState, controls_string,  # noqa: E402
                           DEVIATION_COLUMNS, empty_row, family_p_composition, family_p_correlation,
                           finalise, label_scorecard, preregistered_scorecard,
                           rename_deviation_verdicts)
from lib.tableio import read_table_numeric, write_table  # noqa: E402

COMPOSITION = ["R1", "R4", "R7"]
EXPRESSION = ["R3", "R5b", "R9"]
CORRELATION = ["R10", "R11"]
SANITY = ["R2", "R5a", "R8"]
POP_OF = {"R1": "Myofibroblasts", "R4": "SPP1+", "R7": "Regulatory T cells", "R2": "Myofibroblasts",
          "R5a": "SPP1+", "R8": "Regulatory T cells", "R9": "CD8+ T cells", "R3": "Stromal cells",
          "R5b": "Myeloids"}
PARENT_OF = {"R1": "Stromal cells", "R3": "Stromal cells", "R4": "Myeloids", "R5a": "Myeloids",
             "R5b": "Myeloids", "R7": "T cells", "R8": "T cells", "R9": "T cells", "R2": "Stromal cells",
             "R10": "Stromal cells + T cells", "R11": "Myeloids + Stromal cells"}


def bool_of(v) -> bool:
    return str(v).strip().lower() in ("true", "1", "yes")


def read_status(cohort: str, log, require_c6: bool = True, c6_pass: bool | None = None):
    """Fail-closed control status (amendment 2, M-3): a missing required control row or C8 file exits."""
    path = TABLES / f"controls_status_{cohort}.tsv"
    if not path.exists():
        raise SystemExit(f"ERROR: {path} missing; run analysis/10 (gating controls) first")
    st = read_table_numeric(path)
    c8_path = TABLES / "c8_summary.tsv"
    c8df = read_table_numeric(c8_path) if c8_path.exists() else None
    state = ControlState(st, c8df, cohort, require_c6=require_c6, c6_pass=c6_pass)
    c2 = {c: state.passes("C2", c) for c in TARGET_COMPARTMENTS}
    c3 = {p_: state.passes("C3", p_) for p_ in TARGET_POPULATIONS}
    c4 = {str(r.scope): bool_of(r.flag) for r in st[st.control == "C4"].itertuples()}
    return st, state, c2, c3, c4, state.c6_pass, state.c8_pass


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
    st_cfg = cfg["stats"]
    fdr = float(st_cfg["fdr"])
    m = int(st_cfg["families"]["m_fixed"])
    untested_p = float(st_cfg["families"]["untested_p"])
    mie = float(st_cfg["minimal_interesting_effect_logit"])
    conf = dict(cfg["reporting"]["confidence_from_targets_doc"])

    out_cohort = ROOT / str(aim_cfg["reporting"]["scorecard_cohort_file"])
    if out_cohort.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_cohort.name)
        return 0

    # ---- 1. trap gate (before any verdict is computed)
    gate = check_trap_gate(cfg, log=log)

    # ---- 2. controls
    status, state, c2, c3, c4, c6_pass, c8_pass = read_status(
        cohort, log, require_c6=True, c6_pass=mode["mode"] in ("preregistered", "deviation_A3"))
    problems = V.check_precedence_order(st_cfg)
    if problems:
        log.error("config / code precedence mismatch: %s", problems)
        return 1

    # ---- 3. inputs
    comp = read_table_numeric(TABLES / f"aim{args.aim}_composition_estimates.tsv")
    comp_primary = comp[(comp.analysis == "primary") & (comp.cohort == cohort)].set_index("target_id")
    expr = read_table_numeric(TABLES / f"aim{args.aim}_expression_targets.tsv")
    corr = read_table_numeric(TABLES / f"aim{args.aim}_correlation_targets.tsv").set_index("target_id")
    sanity = read_table_numeric(TABLES / f"aim{args.aim}_annotation_sanity_summary.tsv").set_index("target_id")
    # tables read only to build the row caveats required by stats-audit round 1 and the domain review
    per_patient = read_table_numeric(TABLES / f"aim{args.aim}_composition_per_patient.tsv")
    per_gene = read_table_numeric(TABLES / f"aim{args.aim}_expression_per_gene.tsv")
    sanity_samples = read_table_numeric(TABLES / f"aim{args.aim}_annotation_sanity_per_sample.tsv")
    c3_summary = read_table_numeric(TABLES / f"c3_summary_{cohort}.tsv")
    fap_gate_path = TABLES / f"aim{args.aim}_r11_fap_gate.tsv"
    fap_gate = read_table_numeric(fap_gate_path) if fap_gate_path.exists() else pd.DataFrame()

    def primary_pairs(target_id: str) -> pd.DataFrame:
        if per_patient.empty:
            return per_patient
        return per_patient[(per_patient.target_id == target_id) & (per_patient.analysis == "primary")]

    annex_samples = (sanity_samples[sanity_samples.target_id == "R2_annex"] if not sanity_samples.empty
                     and "target_id" in sanity_samples.columns else pd.DataFrame())

    def composition_caveats(target_id: str, population: str) -> list[str]:
        """Row caveats of a composition target (round 1, Major 4; domain review A2, B2)."""
        out: list[str] = []
        if target_id == "R1":
            out += [AN.arm_numerator_note(primary_pairs("R1"), population),
                    AN.continuity_note(primary_pairs("R1")),
                    AN.BLINDING_NOTE,
                    AN.c3_failure_note(c3_summary, "Myofibroblasts", AN.MYOFIBROBLAST_SIBLING_NOTE),
                    AN.contractile_annex_note(annex_samples)]
        if target_id == "R4":
            out += [AN.arm_numerator_note(primary_pairs("R4"), population), AN.R4_UNINFORMATIVE_NOTE]
        if target_id == "R7":
            out += [AN.arm_numerator_note(primary_pairs("R7"), population)]
        r = comp_primary.loc[target_id] if target_id in comp_primary.index else None
        if r is not None:
            out.append(AN.unknown_and_loo_note(r.get("unknown_pct_tumour"), r.get("unknown_pct_normal"),
                                               r.get("loo_min"), r.get("loo_max")))
        return [x for x in out if x]

    def sanity_caveats(target_id: str, row: pd.Series) -> list[str]:
        """Row caveats of an annotation-sanity target (round 1, Minor 1 and 2; domain review R2, B3)."""
        out: list[str] = []
        if target_id == "R2":
            out += [AN.evaluability_note(row, AN.R2_COMPARATOR_NOTE),
                    AN.contractile_annex_note(annex_samples)]
        if target_id == "R5a":
            out += [AN.evaluability_note(row, AN.R5A_CONTINUUM_NOTE),
                    AN.c3_failure_note(c3_summary, "SPP1+")]
        return [x for x in out if x]

    def expression_caveats(target_id: str, row: pd.Series) -> list[str]:
        """Row caveats of an expression target (round 1, Major 3; domain review B1)."""
        out = [AN.family_p_note(str(row.get("p_family_source", "")), row.get("score_pairs_up"),
                                row.get("n_pairs_scored"), row.get("score_p_exact"))]
        if str(row.get("p_family_source", "")) == "simes" and not per_gene.empty:
            g = per_gene[(per_gene.target_id == target_id) & (per_gene.version == str(row.get("version", "")))
                         & (per_gene.model == "main")]
            out.append(AN.simes_driver_note(g))
        if target_id == "R5b":
            out.append(AN.zero_baseline_note(str(row.get("single_gene", "SPP1")),
                                             AN._int(row.get("normal_groups_zero_umi")),
                                             AN._int(row.get("normal_groups_scored")),
                                             row.get("normal_max_umi")))
            out.append("patient-level companion: score HL on the single gene is in within-cohort z units and "
                       "is descriptive; no verdict rule reads it")
        return [x for x in out if x]

    # ---- 4. family p (plan §7.3), then BH with m fixed
    fam_p, fam_src, extra, tested = {}, {}, {}, {}
    for t in COMPOSITION:
        if t in comp_primary.index:
            r = comp_primary.loc[t]
            label_present = str(r.get("labels_used", "")) != "none present"
            testable = label_present and state.c5_for_target(t, POP_OF[t])
            fam_p[t], tested[t] = family_p_composition(r["p_exact"], int(r["n_pairs_used"]), testable, cfg)
        else:
            fam_p[t], tested[t] = untested_p, False
        fam_src[t] = ("exact two-sided Wilcoxon signed-rank p on the paired logit differences" if tested[t]
                      else "p = 1 (untested: not testable or n_used < "
                           f"{cfg['inclusion']['usable_pairs_reported_min_smc']}, plan §6 / §7.3)")
    for t in EXPRESSION:
        sub = expr[(expr.target_id == t) & (expr.cohort == cohort)]
        if t == "R9":
            sub = sub[sub.version == "cd8_t_cells"]
        if sub.empty:
            fam_p[t], fam_src[t] = untested_p, "untested (no result row)"
            continue
        r = sub.iloc[0]
        enough = int(r.get("n_complete_pairs", 0)) >= int(cfg["inclusion"]["usable_pairs_expression_smc"])
        p = float(r.get("p_family", np.nan))
        fam_p[t] = p if (enough and np.isfinite(p)) else untested_p
        fam_src[t] = str(r.get("p_family_source", ""))
        extra[t] = r
    for t in CORRELATION:
        if t not in corr.index:
            fam_p[t], fam_src[t] = untested_p, "untested (no result row)"
            continue
        r = corr.loc[t]
        gate_failed = (t == "R11") and not bool_of(r.get("gate_passed", False))
        fam_p[t] = family_p_correlation(r["p_perm"], gate_failed, cfg)
        fam_src[t] = ("p = 1 (R11 gate failed)" if gate_failed
                      else "two-sided Monte-Carlo permutation p of Spearman rho")
    family = list(st_cfg["families"]["confirmatory"])
    pvec = [fam_p[t] for t in family]
    qvec = S.bh_fdr(pvec, m_fixed=m)
    q_by_target = dict(zip(family, qvec))
    log.info("confirmatory family (m = %d): %s", m,
             ", ".join(f"{t}: p={fam_p[t]:.4g} q={q_by_target[t]:.4g}" for t in family))

    rows = []

    # ---- 5a. composition targets
    for t in COMPOSITION:
        pop_label = {"R1": "Myofibroblasts", "R4": "SPP1+", "R7": "Regulatory T cells"}[t]
        parent = PARENT_OF[t]
        if t not in comp_primary.index:
            rows.append(empty_row(target_id=t, cohort=cohort, population=pop_label, parent_compartment=parent,
                                  family="confirmatory", verdict=V.VERDICT_LABELS["not_testable"],
                                  verdict_rule_id="7.4.1-1", p_family=untested_p, q_BH=q_by_target[t],
                                  notes="no estimate row produced", traps_connected=True,
                                  confidence_from_targets_doc=conf.get(t, "")))
            continue
        r = comp_primary.loc[t]
        verdict, rule_id, note = V.verdict_composition(
            label_present=str(r.get("labels_used", "")) != "none present",
            c5_pass=state.c5_for_target(t, pop_label), n_used=int(r["n_pairs_used"]),
            usable_pairs_for_verdict=int(cfg["inclusion"]["usable_pairs_for_verdict_smc"]),
            p_min_attainable=float(r["p_min_attainable"]),
            p_min_screen=float(r["bh_threshold_rank1"]), c2_pass=c2[parent], c8_pass=c8_pass,
            predicted_sign=1, hl=float(r["effect"]), ci_low=float(r["ci_low"]), ci_high=float(r["ci_high"]),
            q_bh=float(q_by_target[t]), fdr=fdr, effect_weighted=float(r["effect_weighted"]),
            effect_count_model=float(r["effect_count_model"]), minimal_interesting_effect=mie,
            below_mie_note=str(st_cfg["reproduced_below_mie_note"]))
        rows.append(empty_row(
            target_id=t, cohort=cohort, contrast=str(r["contrast"]), population=pop_label,
            parent_compartment=parent, n_pairs_total=int(r["n_pairs_total"]),
            n_pairs_zero_diff_nonzero_counts=int(r.get("n_pairs_zero_diff_nonzero_counts", 0) or 0),
            n_pairs_used=int(r["n_pairs_used"]), n_pairs_zero_both=int(r["n_pairs_zero_both"]),
            n_pairs_zero_one=int(r["n_pairs_zero_one"]), n_concordant_pairs=int(r["n_concordant_pairs"]),
            effect_measure=str(r["effect_measure"]), effect=float(r["effect"]), ci_low=float(r["ci_low"]),
            ci_high=float(r["ci_high"]), ci_level_exact=float(r["ci_level_exact"]),
            loo_min=float(r["loo_min"]), loo_max=float(r["loo_max"]),
            effect_weighted=float(r["effect_weighted"]), effect_count_model=float(r["effect_count_model"]),
            ci_low_count=float(r["ci_low_count"]), ci_high_count=float(r["ci_high_count"]),
            count_model_used=str(r["count_model_used"]), p_family=float(fam_p[t]), p_family_source=fam_src[t],
            p_exact=(float(r["p_exact"]) if tested[t] else np.nan),
            p_min_attainable=float(r["p_min_attainable"]),
            bh_threshold_rank1=float(r["bh_threshold_rank1"]), q_BH=float(q_by_target[t]),
            family="confirmatory", c4_flag=bool_of(r.get("c4_flag", False)),
            unknown_pct_tumour=float(r.get("unknown_pct_tumour", np.nan)),
            unknown_pct_normal=float(r.get("unknown_pct_normal", np.nan)),
            annotation_completeness_flag=bool_of(r.get("annotation_completeness_flag", False)),
            parent_cells_min=float(r.get("parent_cells_min", np.nan)),
            parent_cells_median=float(r.get("parent_cells_median", np.nan)),
            logit_se_max=float(r.get("logit_se_max", np.nan)), confidence_from_targets_doc=conf.get(t, ""),
            verdict=verdict, verdict_rule_id=rule_id,
            gating_controls_passed=controls_string(status, [parent, pop_label], {"C8": c8_pass}),
            traps_connected=True,
            notes="; ".join(x for x in [note, ("" if tested[t] else "not a test (n_used below the reporting "
                                                                  "floor or not testable): p_exact withheld"),
                                        str(r.get("ci_level_note", "")),
                                        str(r.get("notes", "")), str(r.get("count_model_note", ""))]
                                       + composition_caveats(t, pop_label)
                            if x and x != "nan")))

    # ---- 5b. expression targets
    for t in EXPRESSION:
        parent = PARENT_OF[t]
        sub = expr[(expr.target_id == t) & (expr.cohort == cohort)]
        sub_v = sub[sub.version == "cd8_t_cells"] if t == "R9" else sub
        if sub_v.empty:
            rows.append(empty_row(target_id=t, cohort=cohort, parent_compartment=parent, family="confirmatory",
                                  verdict=V.VERDICT_LABELS["not_testable"], verdict_rule_id="7.4.2-1",
                                  p_family=untested_p, q_BH=q_by_target[t], traps_connected=True,
                                  confidence_from_targets_doc=conf.get(t, ""),
                                  notes="no result row produced"))
            continue
        r = sub_v.iloc[0]
        c3_applies = (t == "R5b")
        verdict, rule_id, note = V.verdict_expression(
            population_present=True, c5_pass=state.c5_for_target(t, POP_OF[t]),
            n_complete_pairs=int(r["n_complete_pairs"]),
            min_complete_pairs=int(cfg["inclusion"]["usable_pairs_expression_smc"]),
            c2_pass=c2[parent], c8_pass=c8_pass, c3_pass=c3["SPP1+"],
            c3_applies=c3_applies, q_bh=float(q_by_target[t]), fdr=fdr,
            set_rule_met=bool_of(r.get("set_rule_met", False)),
            score_hl_sign_ok=(True if t == "R5b" else (float(r.get("effect", np.nan)) > 0)),
            stress_set_rule_met=bool_of(r.get("stress_set_rule_met", False)),
            half_set_down=bool_of(r.get("half_set_down", False)),
            all_intervals_inside_margin=bool_of(r.get("all_intervals_inside_margin", False)),
            margin=float(cfg["de"]["not_reproduced_log2fc_margin"]))
        rows.append(empty_row(
            target_id=t, cohort=cohort, contrast=str(r["contrast"]), population=str(r["population"]),
            parent_compartment=parent, effect_measure=str(r.get("effect_measure", "")),
            effect=float(r.get("effect", np.nan)), ci_low=float(r.get("ci_low", np.nan)),
            ci_high=float(r.get("ci_high", np.nan)), ci_level_exact=float(r.get("ci_level_exact", np.nan)),
            p_family=float(fam_p[t]), p_family_source=fam_src[t], p_exact=float(r.get("score_p_exact", np.nan)),
            p_min_attainable=np.nan, bh_threshold_rank1=S.bh_threshold_rank1(fdr, m),
            q_BH=float(q_by_target[t]), family="confirmatory",
            n_complete_pairs=int(r["n_complete_pairs"]), set_rule_met=bool_of(r.get("set_rule_met", False)),
            stress_adjusted_set_rule_met=bool_of(r.get("stress_set_rule_met", False)),
            c4_flag=c4.get(parent, False), confidence_from_targets_doc=conf.get(t, ""),
            verdict=verdict, verdict_rule_id=rule_id,
            gating_controls_passed=controls_string(status, [parent, "SPP1+"] if c3_applies else [parent],
                                                   {"C8": c8_pass}),
            traps_connected=True,
            notes="; ".join(x for x in [note, f"version={r['version']} (verdict version)",
                                        f"NA set genes: {r.get('na_genes_in_set', '') or 'none'}",
                                        f"stress model: {r.get('stress_note', '')}"]
                                       + expression_caveats(t, r) if x and x != "nan")))

    # ---- 5c. correlation targets
    for t in CORRELATION:
        if t not in corr.index:
            continue
        r = corr.loc[t]
        parents = ["Stromal cells", "T cells"] if t == "R10" else ["Myeloids", "Stromal cells"]
        verdict, rule_id, note = V.verdict_correlation(
            gate_applies=bool_of(r.get("gate_applies", False)), gate_passed=bool_of(r.get("gate_passed", False)),
            n_used=int(r["n_used"]), min_n_used=int(r["min_n_used"]),
            c2_pass=all(c2[p] for p in parents), rho=float(r["rho"]), p_perm=float(r["p_perm"]),
            q_bh=float(q_by_target[t]), fdr=fdr)
        rows.append(empty_row(
            target_id=t, cohort=cohort, contrast="across SMC tumours", population=str(r["variable_x"]),
            parent_compartment=" + ".join(parents), effect_measure=str(r["effect_measure"]),
            effect=float(r["rho"]), ci_low=float(r.get("boot_ci_low", np.nan)),
            ci_high=float(r.get("boot_ci_high", np.nan)), p_family=float(fam_p[t]), p_family_source=fam_src[t],
            p_exact=float(r["p_perm"]), q_BH=float(q_by_target[t]), bh_threshold_rank1=S.bh_threshold_rank1(fdr, m),
            family="confirmatory", n_pairs_used=int(r["n_used"]),
            r11_gate_passed=(bool_of(r.get("gate_passed", False)) if t == "R11" else np.nan),
            c4_flag=any(c4.get(p, False) for p in parents), confidence_from_targets_doc=conf.get(t, ""),
            verdict=verdict, verdict_rule_id=rule_id,
            gating_controls_passed=controls_string(status, parents, {"C8": c8_pass}), traps_connected=True,
            notes="; ".join(x for x in [note, str(r.get("notes", "")),
                                        "bootstrap CI reported, never a verdict input",
                                        AN.correlation_note(r["rho"], r["n_used"],
                                                            r.get("n_tumours_total", r["n_used"]),
                                                            q_by_target[t], r.get("boot_ci_low", np.nan),
                                                            r.get("boot_ci_high", np.nan), r["min_n_used"])]
                                       + ([AN.contractile_annex_note(annex_samples), AN.BLINDING_NOTE,
                                           AN.c3_failure_note(c3_summary, "Myofibroblasts",
                                                              AN.MYOFIBROBLAST_SIBLING_NOTE)]
                                          if t in ("R10", "R11") else [])
                                       + ([AN.gate_evaluability_note(
                                           fap_gate[fap_gate["sample"] == "SUMMARY"],
                                           r.get("n_tumours_total", np.nan))]
                                          if t == "R11" and not fap_gate.empty else [])
                            if x and x != "nan")))

    # ---- 5d. annotation-sanity targets (separate vocabulary, no q)
    for t in SANITY:
        if t not in sanity.index:
            continue
        r = sanity.loc[t]
        parent = PARENT_OF[t]
        for col in ("label_present", "comparator_present"):
            if col not in sanity.columns:
                raise SystemExit(f"ERROR: annotation-sanity summary lacks {col}; re-run analysis/13 (m-9)")
        verdict, rule_id, note = V.verdict_annotation_sanity(
            label_present=bool_of(r["label_present"]), comparator_present=bool_of(r["comparator_present"]),
            c5_pass=state.c5_for_target(t, POP_OF[t]),
            complete_pairs_rule_applies=(t == "R8"),
            n_complete_pairs=int(r.get("n_complete_pairs", 0) if np.isfinite(r.get("n_complete_pairs", np.nan))
                                 else 0),
            min_complete_pairs=int(cfg["populations"]["annotation_sanity_bars"]["R8_min_complete_pairs"]),
            c3_applies=bool_of(r.get("c3_applies", False)), c3_pass=(c3["SPP1+"] if t == "R5a" else True),
            set_rule_met=bool_of(r.get("set_rule_met", False)),
            direction_against_label=bool_of(r.get("direction_against_label", False)))
        rows.append(empty_row(
            target_id=t, cohort=cohort, contrast=str(r.get("contrast", "")), population=str(r.get("population", "")),
            parent_compartment=parent, effect_measure="per-patient support count / within-set BH",
            n_pairs_total=int(r.get("n_patients", 0) or 0),
            n_concordant_pairs=(int(r["n_supporting_pairs"]) if np.isfinite(r.get("n_supporting_pairs", np.nan))
                                else np.nan),
            n_complete_pairs=(int(r["n_complete_pairs"]) if np.isfinite(r.get("n_complete_pairs", np.nan))
                              else np.nan),
            set_rule_met=bool_of(r.get("set_rule_met", False)), family="annotation_sanity",
            c4_flag=c4.get(parent, False), confidence_from_targets_doc=conf.get(t, ""),
            verdict=verdict, verdict_rule_id=rule_id,
            gating_controls_passed=controls_string(status, [parent, str(r.get("population", ""))],
                                                   {"C8": c8_pass}),
            traps_connected=True,
            notes="; ".join(x for x in [note, str(r.get("notes", "")),
                                        "annotation-sanity row: not evidence about the paper, never counted "
                                        "among the targets judged to match it (plan §7.3 item 2)"]
                                       + sanity_caveats(t, r) if x and x != "nan")))

    # ---- R6: not testable in SMC (exploratory family), reported so the row is visible
    rows.append(empty_row(target_id="R6", cohort=cohort, contrast="tumour_vs_normal",
                          population="Anti-inflammatory + Pro-inflammatory", parent_compartment="Myeloids",
                          effect_measure="within-compartment fraction", family="exploratory",
                          verdict=V.VERDICT_LABELS["not_testable"], verdict_rule_id="7.4.1-1",
                          confidence_from_targets_doc=conf.get("R6", ""), traps_connected=True,
                          notes="`Anti-inflammatory` does not exist in the SMC annotation: not testable, "
                                "not absent; exploratory family, examined in KUL3 only (plan §7.2 R6)"))

    sc = label_scorecard(finalise(rows, DEVIATION_COLUMNS), mode)
    sc["traps_connected"] = gate["traps"]
    # round 1, Major 1: deviation verdicts only under `*_deviation_A3` names; the plan's named deliverable
    # (reporting.scorecard_file) holds only the pre-registered outcome.
    write_table(rename_deviation_verdicts(sc, mode), out_cohort)
    write_table(preregistered_scorecard(sc, mode), ROOT / str(aim_cfg["reporting"]["scorecard_file"]))
    if mode["deviation"]:
        write_table(rename_deviation_verdicts(sc, mode), ROOT / str(mode["scorecard_file"]))
        log.warning("deviation analysis: the SMC rows are also written to %s (column verdict_deviation_A3); "
                    "%s holds only the PRE-REGISTERED result '%s'", mode["scorecard_file"],
                    Path(str(aim_cfg["reporting"]["scorecard_file"])).name, mode["verdict_preregistered"])
    log.info("wrote %s and %s (%d rows)", out_cohort.name,
             Path(str(aim_cfg["reporting"]["scorecard_file"])).name, len(sc))
    for r in sc.itertuples():
        log.info("  %-4s %-20s %-38s %s", r.target_id, r.family, r.verdict, r.verdict_rule_id)
    n_repro = int(((sc.verdict == "reproduced") & (sc.family == "confirmatory")).sum())
    if mode["deviation"]:
        log.warning("PRE-REGISTERED count of reproduced confirmatory targets: %s. Deviation analysis (A3) "
                    "count, reportable only beside it and never as a pre-registered reproduction: %d of %d "
                    "(annotation-sanity rows are NOT counted)", mode["verdict_preregistered"], n_repro, m)
    else:
        log.info("confirmatory targets reproduced: %d of %d (annotation-sanity rows are NOT counted)", n_repro, m)

    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "the trap gate must block verdicts, not warn about them",
         "options": "warn in the log | refuse to write the scorecard",
         "choice": "the script exits non-zero unless results/logs/trap_status.tsv reports every required "
                   "trap as PASSED, the test run exited 0 and its code hash matches the current "
                   "tests.trap_gate_hashed_files (hash-and-exit-status gate since amendment 2, M-6; the "
                   "earlier wording 'newer than analysis/lib/' described the pre-amendment-2 rule)",
         "reason": "plan §11 task 10: 'a verdict produced while its trap is unconnected is not reportable'",
         "plan_section": "§11 task 10, §9 risk 9"},
        {"finding": "untested targets must not change the other targets' BH thresholds",
         "options": "shrink m | enter with p = 1",
         "choice": f"m fixed at {m}; not-testable / < 7 complete pairs / R11 gate failed enter with p = 1; "
                   "targets that are inconclusive by design but tested enter with their computed p",
         "reason": "plan §7.3 items 1 and 4, round-3 C6",
         "plan_section": "§7.3"},
        {"finding": "in deviation mode the plan's named deliverable held the deviation verdicts "
                    "(stats-audit round 1, Major 1)",
         "options": "leave reproduction_scorecard.tsv as a copy of the deviation scorecard | blank its "
                    "verdict columns | do not write it at all",
         "choice": "it is still written, but every verdict / consistency / SMC-verdict cell holds only "
                   "'not issued (C6 STOP)' and every rule id is blanked; the deviation verdicts live in "
                   "deviation_A3_scorecard.tsv and the per-cohort scorecards under verdict_deviation_A3 / "
                   "consistency_label_deviation_A3 / smc_verdict_deviation_A3 (PI decision on audit "
                   "question 1)",
         "reason": "c6-stop-assessment §3C(2): the deviation outputs are never merged into the "
                   "pre-registered scorecard; an unqualified column name is a merge in practice",
         "plan_section": "§10, §14"},
        {"finding": "the co-primary count model's quasi-binomial scale was wrong (round 1, Major 2)",
         "options": "keep the 2-column (successes, failures) endog with fit(scale='X2') | refit in the "
                    "proportion + var_weights = N parametrisation",
         "choice": "the proportion + var_weights = N parametrisation, whose scale IS Pearson X2/df_resid; "
                   "beta is unchanged, the SE, the t interval (ci_low_count / ci_high_count) and the "
                   "count-model p change, and SMC R4's interval now includes 0; no verdict rule reads them "
                   "(the precedence lists use the sign only) and the usability rule still holds for every "
                   "row. Pinned by tests/test_regression_count_model_scale.py",
         "reason": "the plan specifies a quasi-binomial X2/df scale and the code did not implement it; no "
                   "plan amendment is needed (PI decision on audit question 3)",
         "plan_section": "§7.2"},
        {"finding": "model-based magnitudes and family p were printed without their patient-level "
                    "counterpart (round 1, Major 3) and R1's own caveats were missing (Major 4)",
         "options": "leave the numbers bare | attach the caveats to each row",
         "choice": "each scorecard row's `notes` now carries, from the tables: the per-arm numerators and "
                   "the continuity-correction dependence (R1, R4, R7), the blinding statement and the C3 / "
                   "CONTRACTILE_ANNEX caveats (R1, R10, R11), the k of n pairs with the exact signed-rank p "
                   "and the Simes driver gene (R3, R9), the zero-baseline statement (R5b), the evaluability "
                   "counts (R2, R5a) and the n_used-specific |rho| threshold (R10, R11)",
         "reason": "docs/stats-audit/round-1.md Majors 3-5 and Minors 1-3, 8, 9; docs/domain-review.md "
                   "concerns A1, A2, B1, B2, B4",
         "plan_section": "§7.2, §7.4, §10"},
        {"finding": "the code's precedence order is checked against the frozen config before any verdict",
         "options": "trust the code | compare with config: stats.verdict_precedence*",
         "choice": "compared on every run; a mismatch exits non-zero",
         "reason": "the config is part of what the g1-plan-approved tag freezes",
         "plan_section": "§7.4, §11 task 8"},
    ])
    log.info("18_aim1_scorecard finished")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
