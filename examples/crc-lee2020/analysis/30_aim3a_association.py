#!/usr/bin/env python
"""30 - Aim 3a (EXPLORATORY): patient-level three-way association across the SMC tumours (plan §7.6 3a).

Run from the project root:
    python analysis/30_aim3a_association.py [--cohort SMC] [--force]

Variables, one value per TUMOUR (patient): logit myofibroblast-of-stromal, logit SPP1+-of-myeloid, logit
Treg-of-T. For each of the three pairs: Spearman rho with a bootstrap CI and the exact / Monte-Carlo
permutation p; **partial Spearman** adjusting for the third variable and for the four covariates of
`config: aim3.aim3a_covariates` (log parent cells, log total cells, the per-compartment `Unknown`
percentage, `frac_epithelial`), with rho BEFORE and AFTER adjustment; leave-one-patient-out range over the
n refits; and the sign in the KUL3 core samples (descriptive, n <= 6).

Hypothesis-generating only: nominal p, no multiplicity-corrected decision, no verdict vocabulary. No
multiplicity correction can make an n = 23 partial correlation anything other than exploratory (plan §7.6 3a).

Outputs results/tables/aim3_exploratory_3a_per_tumour.tsv, _3a_associations.tsv and the ledger row.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import scipy.stats as sstats  # noqa: E402

from lib import stats as S  # noqa: E402
from lib.aim import (analysis_mode, append_decisions, composition_counts, load_cell_counts,  # noqa: E402
                     load_sample_sheet)
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.tableio import read_table_numeric  # noqa: E402
from lib_aim3.assoc import (bootstrap_ci, leave_one_out_range, n_informative_covariates,  # noqa: E402
                            interpretation_3a, partial_spearman, support_3a)
from lib_aim3.common3 import (append_ledger, c3_failed_populations, control_caveats, load_cfg3,  # noqa: E402
                              write_aim3_table)

VARIABLES = {"myofibroblast_of_stromal": ("R1", "Myofibroblasts", "Stromal cells"),
             "spp1_of_myeloid": ("R4", "SPP1+", "Myeloids"),
             "treg_of_t": ("R7", "Regulatory T cells", "T cells")}
PAIRS = [("myofibroblast_of_stromal", "spp1_of_myeloid"),
         ("myofibroblast_of_stromal", "treg_of_t"),
         ("spp1_of_myeloid", "treg_of_t")]
COMPARTMENT_KEY = {"Stromal cells": "Stromal_cells", "Myeloids": "Myeloids", "T cells": "T_cells"}


def tumour_table(cfg: dict, cohort: str, cell_counts: pd.DataFrame, sheet: pd.DataFrame) -> pd.DataFrame:
    """One row per tumour sample: the three logit fractions and the four adjustment covariates."""
    inc = cfg["inclusion"]
    excluded = [str(x) for x in inc["excluded_subtypes_from_numerator_and_denominator"]]
    min_parent = int(inc["min_parent_cells"])
    s = sheet[(sheet.cohort == cohort) & (sheet["class"] == "Tumor") & sheet["passes_min200"]]
    out = pd.DataFrame({"cohort": cohort, "sample": s["sample"].astype(str),
                        "patient": s["patient"].astype(str)}).set_index("sample")
    sheet_idx = s.set_index("sample")
    out["total_cells"] = [float(sheet_idx.loc[x, "n_cells"]) for x in out.index]
    out["log_total_cells"] = np.log(out["total_cells"].where(out["total_cells"] > 0))
    out["frac_epithelial"] = [float(sheet_idx.loc[x, "frac_epithelial"]) for x in out.index]
    for name, (key, _pop, parent) in VARIABLES.items():
        pop = cfg["populations"][key]
        cc = composition_counts(cell_counts, cohort, pop["numerator"], parent, excluded).set_index("sample")
        out[f"k_{name}"] = [float(cc.loc[x, "k"]) if x in cc.index else np.nan for x in out.index]
        out[f"N_{name}"] = [float(cc.loc[x, "N"]) if x in cc.index else np.nan for x in out.index]
        out[f"frac_{name}"] = out[f"k_{name}"] / out[f"N_{name}"]
        out[f"logit_{name}"] = [S.logit_fraction(k, n) for k, n in zip(out[f"k_{name}"], out[f"N_{name}"])]
        out[f"log_parent_cells_{name}"] = np.log(out[f"N_{name}"].where(out[f"N_{name}"] > 0))
        col = f"pct_unknown_{COMPARTMENT_KEY[parent]}"
        if col not in sheet_idx.columns:
            raise SystemExit(f"ERROR: the sample sheet has no column {col}, which the plan's Aim-3a "
                             f"covariate `unknown_pct_in_parent` requires (plan §7.6 3a; "
                             f"config: aim3.aim3a_covariates). Re-run analysis/03_sample_sheet.py")
        out[f"unknown_pct_in_parent_{name}"] = [float(sheet_idx.loc[x, col]) for x in out.index]
        out[f"passes_min_parent_{name}"] = out[f"N_{name}"] >= min_parent
    out["usable_all_three"] = np.logical_and.reduce([out[f"passes_min_parent_{n}"] for n in VARIABLES])
    return out.reset_index()


def covariate_matrix(df: pd.DataFrame, a: str, b: str, third: str, covariates: list[str]) -> list:
    """The adjustment set of plan §7.6 3a: the third variable plus the four named covariates.

    `log_parent_cells` and `unknown_pct_in_parent` are compartment-specific, so the columns of BOTH
    compartments in the pair enter (docs/deviations-proposed-aim3.md A3-3).
    """
    cols = [df[f"logit_{third}"].to_numpy(float)]
    for cov in covariates:
        if cov in ("log_parent_cells", "unknown_pct_in_parent"):
            cols.append(df[f"{cov}_{a}"].to_numpy(float))
            cols.append(df[f"{cov}_{b}"].to_numpy(float))
        else:
            cols.append(df[cov].to_numpy(float))
    return cols


def kul3_signs(cfg: dict, cell_counts: pd.DataFrame, sheet: pd.DataFrame, cohort: str, log) -> dict:
    """Descriptive sign of each pair's rho across the KUL3 core samples (n <= 6; plan §7.6 3a)."""
    try:
        df = tumour_table(cfg, cohort, cell_counts, sheet)
    except Exception as exc:                                   # pragma: no cover - defensive
        log.warning("KUL3 sign consistency not computed: %s", exc)
        return {}, pd.DataFrame()
    ok = df[df.usable_all_three]
    rows, signs = [], {}
    for a, b in PAIRS:
        x, y = ok[f"logit_{a}"].to_numpy(float), ok[f"logit_{b}"].to_numpy(float)
        m = np.isfinite(x) & np.isfinite(y)
        rho = (float(np.corrcoef(sstats.rankdata(x[m]), sstats.rankdata(y[m]))[0, 1])
               if m.sum() >= 3 else float("nan"))
        signs[f"{a}__{b}"] = int(np.sign(rho)) if np.isfinite(rho) else 0
        rows.append({"cohort": cohort, "pair": f"{a}__{b}", "n_core_samples": int(m.sum()),
                     "rho_descriptive": rho, "sign": signs[f"{a}__{b}"],
                     "note": "descriptive sign only, n <= 6 (plan §7.6 3a); no p and no interval"})
    return signs, pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg3()
    mode = analysis_mode(cfg, log=log)        # C6 gate / amendment-3 labelling (exits on STOP)
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["discovery_cohort"])
    val_cohort = str(aim_cfg["validation_cohort"])
    np.random.seed(int(cfg["seed"]))
    sp = cfg["stats"]["spearman"]
    covariates = [str(c) for c in cfg["aim3"]["aim3a_covariates"]]
    prefix = str(aim_cfg["reporting"]["table_prefix"])

    out_path = TABLES / f"{prefix}3a_associations.tsv"
    if out_path.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_path.name)
        return 0

    sheet = load_sample_sheet()
    cell_counts = load_cell_counts()
    df = tumour_table(cfg, cohort, cell_counts, sheet)
    write_aim3_table(df, "3a_per_tumour", cfg, log)
    ok = df[df.usable_all_three].reset_index(drop=True)
    n = len(ok)
    log.info("3a: %d of %d %s tumours usable for all three fractions (covariates: %s)", n, len(df), cohort,
             ", ".join(covariates))

    ksigns, ktab = kul3_signs(cfg, cell_counts, sheet, val_cohort, log)
    if not ktab.empty:
        write_aim3_table(ktab, "3a_kul3_sign_consistency", cfg, log)

    rows, k_informative = [], {}
    for a, b in PAIRS:
        third = [v for v in VARIABLES if v not in (a, b)][0]
        x = ok[f"logit_{a}"].to_numpy(float)
        y = ok[f"logit_{b}"].to_numpy(float)
        covs = covariate_matrix(ok, a, b, third, covariates)
        k_informative[f"{a}__{b}"] = n_informative_covariates(covs)   # text only; no table column (round 2)

        unadj = S.permutation_spearman(x, y, n_permutations=int(sp["n_permutations"]),
                                       seed=int(sp["permutation_seed"]),
                                       bootstrap_resamples=int(sp["n_resamples"]))
        rho_un = unadj["rho"]
        rho_adj = partial_spearman(x, y, covs)
        boot = bootstrap_ci(lambda idx: partial_spearman(x[idx], y[idx], [c[idx] for c in covs]),
                            n=n, n_resamples=int(sp["n_resamples"]), seed=int(cfg["seed"]))
        loo = leave_one_out_range(lambda keep: partial_spearman(x[keep], y[keep], [c[keep] for c in covs]),
                                  n=n)
        loo_un = leave_one_out_range(lambda keep: partial_spearman(x[keep], y[keep], []), n=n)
        rows.append({"cohort": cohort, "analysis": "3a", "pair": f"{a}__{b}", "variable_x": a,
                     "variable_y": b, "adjusted_for": ";".join(["logit_" + third] + covariates),
                     "n_tumours_total": int(len(df)), "n_used": n,
                     "rho_unadjusted": rho_un, "rho_ci_low": unadj["boot_ci_low"],
                     "rho_ci_high": unadj["boot_ci_high"], "p_permutation_nominal": unadj["p_perm"],
                     "b_permutations_ge_obs": unadj["b"], "B": unadj["B"],
                     "rho_unadjusted_loo_min": loo_un["loo_min"], "rho_unadjusted_loo_max": loo_un["loo_max"],
                     "partial_rho_adjusted": rho_adj, "partial_ci_low": boot["ci_low"],
                     "partial_ci_high": boot["ci_high"],
                     "partial_bootstrap_resamples": boot["n_effective_resamples"],
                     "partial_loo_min": loo["loo_min"], "partial_loo_max": loo["loo_max"],
                     "partial_loo_sign_stable": loo["loo_sign_stable"], "partial_loo_refits": loo["n_refits"],
                     "kul3_core_sign": ksigns.get(f"{a}__{b}", 0),
                     "multiplicity": "nominal p only; no correction can make an n = 23 partial correlation "
                                     "anything other than exploratory (plan §7.6 3a)",
                     "notes": "one value per tumour (patient); fractions are of recovered cells"})
        log.info("3a %s: rho %.3f (CI %.3f, %.3f) -> partial %.3f (CI %.3f, %.3f), LOO [%.3f, %.3f], "
                 "KUL3 sign %+d, nominal p %.4g", f"{a}__{b}", rho_un, unadj["boot_ci_low"],
                 unadj["boot_ci_high"], rho_adj, boot["ci_low"], boot["ci_high"], loo["loo_min"],
                 loo["loo_max"], ksigns.get(f"{a}__{b}", 0), unadj["p_perm"])

    assoc = pd.DataFrame(rows)
    # BH within Aim 3's own analyses, reported never decisive (plan §7.3 item 3)
    assoc["q_BH_within_3a_exploratory"] = S.bh_fdr(assoc["p_permutation_nominal"].tolist(),
                                                   m_fixed=len(assoc))
    write_aim3_table(assoc, "3a_associations", cfg, log)

    # round 2, A3: the covariate count enters the TEXT only (no table column changes)
    rule_rows = [{**r, "n_covariates_informative": k_informative.get(r["pair"])} for r in rows]
    verdict, reason = support_3a(rule_rows, ksigns)
    caveat = control_caveats(cohort, [p for _k, p, _c in VARIABLES.values()])
    c3fail = c3_failed_populations(cohort)
    eff = "; ".join(f"{r['pair']}: partial rho {r['partial_rho_adjusted']:.3f} "
                    f"(bootstrap CI {r['partial_ci_low']:.3f} to {r['partial_ci_high']:.3f}; "
                    f"leave-one-out {r['partial_loo_min']:.3f} to {r['partial_loo_max']:.3f})" for r in rows)
    append_ledger([{
        "analysis": "3a",
        "hypothesis": "Across the SMC tumours, the myofibroblast, SPP1+ myeloid and regulatory T-cell "
                      "fractions co-vary at the patient level (open question 1: not tested in these cohorts "
                      "with these labels)",
        "prior_art_bib_key": "pelka2021hubs; qi2022fap", "verdict": verdict,
        "criterion_and_what_was_shown": interpretation_3a(rule_rows, verdict, reason),
        "effect_with_interval": eff, "n_patients": str(n),
        "consistency_in_kul3": "; ".join(f"{k}: sign {v:+d}" for k, v in ksigns.items()) or "not computable",
        "what_would_falsify_it": "a partial rho whose sign flips when any single patient is dropped, or an "
                                 "association that vanishes after adjusting for the third fraction, the two "
                                 "log cell counts, the per-compartment Unknown percentage and "
                                 "frac_epithelial",
        "main_alternative_explanations": "sample-level yield (log total and parent cells) and "
                                         "annotation-failure rate move all three fractions the same way and "
                                         "mimic the hypothesis; per-cell doublet scores do not exist for "
                                         "inherited labels (limitation); tumour purity; unmeasured stage "
                                         "and MSI status; fractions are of recovered cells, not densities",
        "required_validation_experiment": "spatial transcriptomics or multiplex IHC scoring the three "
                                          "populations per field in the same tissue, plus an independent "
                                          "cohort with harmonised annotation",
        "control_caveats": caveat + ("; a C3 failure for Myofibroblasts also caveats the myofibroblast label "
                                     "itself (R2 and the R11 FAP gate)" if "Myofibroblasts" in c3fail else ""),
        "source_tables": f"{prefix}3a_associations.tsv; {prefix}3a_per_tumour.tsv; "
                         f"{prefix}3a_kul3_sign_consistency.tsv"}], cfg, log)
    log.info("3a ledger row: %s - %s", verdict, reason)

    append_decisions(3, Path(__file__).name, [
        {"finding": "partial Spearman needs an estimator; the plan names the method, not the computation",
         "options": "rank residuals (Pearson on residual ranks) | recursive partial-correlation formula",
         "choice": "rank residuals, i.e. Pearson correlation of the residuals of the ranked variables after "
                   "least-squares regression on the ranked adjustment set",
         "reason": "standard construction, handles the five-variable adjustment set in one step "
                   "(docs/deviations-proposed-aim3.md A3-2)",
         "plan_section": "§7.6 3a"},
        {"finding": "two of the four covariates are compartment-specific",
         "options": "the pair's own compartments | all three compartments | one averaged value",
         "choice": "log(parent cells) and the Unknown percentage of BOTH compartments in the pair, plus "
                   "log(total cells) and frac_epithelial",
         "reason": "the plan names the covariates per compartment without saying which compartment enters a "
                   "pairwise adjustment (A3-3)",
         "plan_section": "§7.6 3a"},
        {"finding": "the exploratory support criterion uses a bootstrap CI",
         "options": "forbid it (as for R10/R11) | use it as the plan's 3a criterion",
         "choice": "percentile bootstrap CI of the partial rho, used only in the 3a ledger criterion",
         "reason": "plan §7.3 item 3: the 'CI never decides' flag is scoped to R10/R11 and does not forbid "
                   "this exploratory use (audit M-10)",
         "plan_section": "§7.3 item 3, §7.6 3a"},
    ])
    log.info("30_aim3a_association finished (%s mode)", mode["mode"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
