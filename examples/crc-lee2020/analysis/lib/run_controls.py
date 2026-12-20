"""Run the gating controls C2-C6 for one cohort (shared by analysis/10 [SMC] and analysis/20 [KUL3]).

Separated from the scripts so that both aims run literally the same control code (plan §7.0); the two
scripts differ only in which cohort and contrasts they pass in and in their decision-log rows.
"""
from __future__ import annotations

import pandas as pd

from .aim import load_cell_counts, load_groups, load_sample_sheet
from .common import TABLES
from .controls_bio import c2_marker_sanity, c3_ambient_annex, c4_stress_flag, c5_patient_coverage, c6_colonocyte
from .tableio import write_table


def _write(tables: dict, cohort: str, log, suffix: str = "") -> None:
    for name, df in tables.items():
        path = TABLES / f"{name}{suffix}_{cohort}.tsv"
        write_table(df if df is not None and not df.empty else pd.DataFrame([{"note": "no rows"}]), path)
        log.info("wrote %s (%d rows)", path.name, 0 if df is None else len(df))


def run_controls(cfg: dict, aim: int, cohort: str, contrasts: list[str], log) -> dict:
    """Compute C2-C6 and write results/tables/controls_status_<COHORT>.tsv.

    Returns {"c6_pass": bool, "status": DataFrame}. C4 is computed for every contrast given (KUL3: core
    and border), and the flag recorded per compartment is the OR over contrasts, with the per-contrast
    rows in the C4 tables.
    """
    aim_cfg = cfg["aim"]
    groups = load_groups(cohort)
    sheet = load_sample_sheet()
    cell_counts = load_cell_counts()
    if groups.empty:
        raise SystemExit(f"ERROR: no pseudobulk groups for {cohort}")
    rows = []

    log.info("C2 - compartment marker sanity (%s) ...", cohort)
    t2, s2 = c2_marker_sanity(cohort, cfg, aim_cfg, groups, log=log)
    _write(t2, cohort, log)
    for comp, ok in s2["pass_by_compartment"].items():
        rows.append({"cohort": cohort, "control": "C2", "scope": comp, "gating": True, "passes": bool(ok),
                     "flag": False, "contrast": "",
                     "action_on_failure": "STOP for this compartment; its targets become inconclusive "
                                          "(control failed)"})

    log.info("C3 - ambient / purity annex (%s) ...", cohort)
    t3, s3 = c3_ambient_annex(cohort, cfg, aim_cfg, groups, sheet, log=log)
    _write(t3, cohort, log)
    for pop, ok in s3["pass_by_population"].items():
        rows.append({"cohort": cohort, "control": "C3", "scope": pop, "gating": True, "passes": bool(ok),
                     "flag": False, "contrast": "",
                     "action_on_failure": "blocks expression claims for that population (R5b inconclusive "
                                          "(control failed); R5a not testable)"})

    flags: dict[str, bool] = {}
    c4_tables: dict[str, list] = {}
    for contrast in contrasts:
        log.info("C4 - dissociation-stress flag, %s (non-gating) ...", contrast)
        t4, s4 = c4_stress_flag(cohort, cfg, aim_cfg, groups, sheet, contrast, log=log)
        for name, df in t4.items():
            c4_tables.setdefault(name, []).append(df)
        for comp, flag in s4["flag_by_compartment"].items():
            flags[comp] = bool(flags.get(comp, False) or flag)
    _write({k: pd.concat(v, ignore_index=True) for k, v in c4_tables.items()}, cohort, log)
    for comp, flag in flags.items():
        rows.append({"cohort": cohort, "control": "C4", "scope": comp, "gating": False, "passes": True,
                     "flag": bool(flag), "contrast": ";".join(contrasts),
                     "action_on_failure": "flag only; changes no verdict (plan §7.0 C4, §10 limitation 11)"})

    log.info("C5 - patient coverage (%s) ...", cohort)
    t5, s5 = c5_patient_coverage(cohort, cfg, cell_counts, log=log)
    _write(t5, cohort, log)
    for pop, ok in s5["pass_by_population"].items():
        rows.append({"cohort": cohort, "control": "C5", "scope": pop, "gating": True, "passes": bool(ok),
                     "flag": False, "contrast": "", "action_on_failure": "target -> not testable"})

    c6_cfg = aim_cfg["controls"]["C6"]
    run_c6 = bool(c6_cfg.get("run_in_kul3", True)) or cohort == "SMC"
    c6_pass, c6_pass_a3, c6_p = True, True, float("nan")
    if run_c6:
        log.info("C6 - terminal colonocyte differentiation, STOP gate (%s) ...", cohort)
        t6, s6 = c6_colonocyte(cohort, cfg, aim_cfg, groups, sheet, contrasts[0], log=log)
        _write(t6, cohort, log)
        c6_pass = bool(s6["c6_pass"])
        c6_pass_a3 = bool(s6["c6_pass_amendment3"])
        c6_p = float(s6["sign_test_p_one_sided"])
        rows.append({"cohort": cohort, "control": "C6", "scope": str(c6_cfg["compartment"]), "gating": True,
                     "passes": c6_pass, "passes_amendment3": c6_pass_a3, "sign_test_p_one_sided": c6_p,
                     "flag": False, "contrast": contrasts[0],
                     "action_on_failure": "STOP all biology (plan §7.0 C6, §9 risk 1); `passes` is the frozen "
                                          "pre-registered rule; `passes_amendment3` (post-data) only permits a "
                                          "labelled deviation analysis"})
    else:
        # round 1, Minor 7: a control that was not run has no outcome; `passes = True` read as a pass
        rows.append({"cohort": cohort, "control": "C6", "scope": str(c6_cfg["compartment"]), "gating": False,
                     "passes": "NA", "flag": False, "contrast": "",
                     "action_on_failure": f"not run in {cohort} (config/aim-{aim}.yaml; D6 accepted by amendment 2)"})

    status = pd.DataFrame(rows)
    write_table(status, TABLES / f"controls_status_{cohort}.tsv")
    log.info("wrote controls_status_%s.tsv (%d rows)", cohort, len(status))
    return {"c6_pass": c6_pass, "c6_pass_amendment3": c6_pass_a3, "sign_test_p_one_sided": c6_p,
            "status": status}
