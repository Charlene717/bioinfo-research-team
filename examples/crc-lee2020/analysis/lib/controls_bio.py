"""Biological / technical controls C2-C7 of `docs/study-plan.md` §7.0, shared by scripts 10-11 (SMC)
and 20 (KUL3).

Each function returns `(tables: dict[str, DataFrame], summary: dict)`; the caller writes the tables to
`results/tables/` and the summary to a one-row-per-control table. Every pass rule is one numeric
inequality on a named column, as §7.0 requires. C4 and C7 are FLAGS and change no verdict.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import stats as S
from .aim import (cp10k, declared_pairs, load_pseudobulk_genes, resolve_gene_set, score_gene_set)

TRIPLE_POPULATIONS = [("Myofibroblasts", "Stromal cells"), ("SPP1+", "Myeloids"),
                      ("Regulatory T cells", "T cells")]


# --------------------------------------------------------------------------------------
# eligibility helpers (plan §7.1 scope rule and sibling sets, amendment 2 / D13)
# --------------------------------------------------------------------------------------

def eligible_samples(sheet: pd.DataFrame, cohort: str) -> set:
    """Samples with >= `inclusion.min_cells_per_sample` annotated cells (`passes_min200`)."""
    s = sheet[(sheet.cohort == cohort)]
    return set(s.loc[s["passes_min200"].astype(bool), "sample"].astype(str))


def eligible_pairs_for(groups: pd.DataFrame, sheet: pd.DataFrame, cohort: str, contrast: str,
                       level: str, population: str, min_cells: int) -> list[dict]:
    """Declared pairs whose two members both pass the 200-cell rule AND have a pseudobulk of the given
    (level, population) with >= `min_cells` cells. Returns pair dicts with the two group ids."""
    sel = groups[(groups.level == level) & (groups.population == population)].set_index("sample")
    out = []
    for p in declared_pairs(sheet, cohort, contrast):
        a, b = p["sample_case"], p["sample_control"]
        if not (p["passes_min200_case"] and p["passes_min200_control"]):
            continue
        if a not in sel.index or b not in sel.index:
            continue
        if int(sel.loc[a, "n_cells"]) < min_cells or int(sel.loc[b, "n_cells"]) < min_cells:
            continue
        out.append({**p, "group_case": str(sel.loc[a, "group_id"]), "group_control": str(sel.loc[b, "group_id"]),
                    "n_cells_case": int(sel.loc[a, "n_cells"]), "n_cells_control": int(sel.loc[b, "n_cells"])})
    return out


def sibling_groups(groups: pd.DataFrame, cfg: dict, population: str, parent: str, samples: set,
                   min_cells: int) -> pd.DataFrame:
    """Siblings (plan §7.1 amendment 2): the other `Cell_subtype` labels of the parent compartment,
    EXCLUDING the excluded labels (`Unknown`, generic `Epithelial cells`, `Unspecified Plasma`) and the
    population's own constituent labels (KUL3 `SPP1+A`, `SPP1+B`), with a pseudobulk of >= min_cells cells,
    in eligible samples."""
    excluded = set(str(x) for x in cfg["inclusion"]["excluded_subtypes_from_numerator_and_denominator"])
    own = {population}
    if population == "SPP1+":
        own |= set(str(x) for x in cfg["populations"]["R4"]["numerator"])
    sub = groups[(groups.level == "Cell_subtype") & (groups.parent_cell_type == parent)
                 & (~groups.population.isin(excluded | own)) & (groups.n_cells >= min_cells)
                 & (groups["sample"].isin(samples))]
    return sub


def population_groups(groups: pd.DataFrame, population: str, parent: str) -> pd.DataFrame:
    """The population's own pseudobulks: the `pooled` group where it exists (KUL3 SPP1+ = A + B at cell
    level), otherwise the `Cell_subtype` group of that parent."""
    pooled = groups[(groups.level == "pooled") & (groups.population == population)]
    if not pooled.empty:
        return pooled
    return groups[(groups.level == "Cell_subtype") & (groups.population == population)
                  & (groups.parent_cell_type == parent)]


# --------------------------------------------------------------------------------------
# C2 - compartment marker sanity (STOP for the affected compartment); plan §7.0 as amended (amendment 2)
# --------------------------------------------------------------------------------------

def c2_evaluate(cp: pd.DataFrame, ctl: dict) -> pd.DataFrame:
    """Pure C2 rule on a genes x compartments table of cohort-pooled CP10K (plan §7.0 C2, amendment 2).

    marker_rank = 1 + number of compartments with STRICTLY higher CP10K. Decisive markers: strict
    compartments need rank 1; the others rank 1, or rank 2 with the single higher compartment being the
    swap partner. Should-be-absent markers pass iff rank >= 3 OR cp10k <= fraction * top compartment.
    A decisive marker absent from the matrix fails; an all-zero should-be-absent marker passes.
    """
    markers = ctl["C2_markers"]
    strict = set(str(x) for x in ctl["C2_rank_strict_compartments"])
    partner = {str(k): str(v) for k, v in ctl["C2_lenient_swap_partner"].items()}
    rank_min = int(ctl["C2_should_be_absent_rank_min"])
    frac = float(ctl["C2_should_be_absent_max_fraction_of_top"])
    rows = []
    comps = list(cp.columns)

    def rank_of(gene, comp):
        v = cp.loc[gene]
        return int(1 + (v > v[comp]).sum())

    for comp, gene in markers["decisive"].items():
        comp, gene = str(comp), str(gene)
        if comp not in comps:
            continue
        present = gene in cp.index and bool(np.isfinite(cp.loc[gene]).all())
        if not present:
            rows.append({"compartment": comp, "gene": gene, "role": "decisive", "marker_rank": np.nan,
                         "cp10k": np.nan, "top_compartment": "", "top_cp10k": np.nan,
                         "rule": "decisive marker present in the matrix", "passes": False,
                         "passed_by_10fold_only": False, "note": "decisive marker absent -> fail"})
            continue
        v = cp.loc[gene]
        r = rank_of(gene, comp)
        higher = [c for c in comps if v[c] > v[comp]]
        if comp in strict:
            ok = r == 1
            rule = "marker_rank == 1"
        else:
            ok = r == 1 or (r == 2 and higher == [partner.get(comp, "")])
            rule = f"marker_rank == 1, or == 2 behind {partner.get(comp, '?')} only"
        rows.append({"compartment": comp, "gene": gene, "role": "decisive", "marker_rank": r,
                     "cp10k": float(v[comp]), "top_compartment": str(v.idxmax()), "top_cp10k": float(v.max()),
                     "rule": rule, "passes": bool(ok), "passed_by_10fold_only": False,
                     "note": ("top-2 (not top-1) decisive result, reported in the results text"
                              if ok and r == 2 else "")})
    for comp, genes in markers["should_be_absent"].items():
        comp = str(comp)
        if comp not in comps:
            continue
        for gene in genes:
            gene = str(gene)
            if gene not in cp.index or not np.isfinite(cp.loc[gene]).all() or float(cp.loc[gene].max()) == 0:
                rows.append({"compartment": comp, "gene": gene, "role": "should_be_absent",
                             "marker_rank": np.nan, "cp10k": 0.0, "top_compartment": "", "top_cp10k": 0.0,
                             "rule": f"marker_rank >= {rank_min} OR cp10k <= {frac} * top", "passes": True,
                             "passed_by_10fold_only": False,
                             "note": "zero UMI in every compartment (or absent from the matrix) -> pass"})
                continue
            v = cp.loc[gene]
            r = rank_of(gene, comp)
            by_rank = r >= rank_min
            by_fold = float(v[comp]) <= frac * float(v.max())
            rows.append({"compartment": comp, "gene": gene, "role": "should_be_absent", "marker_rank": r,
                         "cp10k": float(v[comp]), "top_compartment": str(v.idxmax()), "top_cp10k": float(v.max()),
                         "rule": f"marker_rank >= {rank_min} OR cp10k <= {frac} * top",
                         "passes": bool(by_rank or by_fold), "passed_by_10fold_only": bool(by_fold and not by_rank),
                         "note": ("passed by the 10-fold clause only (reported in the results text)"
                                  if by_fold and not by_rank else "")})
    return pd.DataFrame(rows)


def c2_marker_sanity(cohort: str, cfg: dict, aim_cfg: dict, groups: pd.DataFrame, log=None):
    """C2 on the cohort-pooled `Cell_type` pseudobulks (all cells of the compartment, all samples).
    Every rule constant is read from the frozen `config: controls.C2_*` (amendment 2); `aim_cfg` is unused
    and kept only for a uniform call signature."""
    ctl = cfg["controls"]
    ct = groups[(groups.level == "Cell_type")].copy()
    if ct.empty:
        raise SystemExit(f"ERROR: no Cell_type pseudobulk groups for {cohort}")
    compartments = sorted(ct.parent_cell_type.unique())
    m = ctl["C2_markers"]
    genes = sorted({str(g) for g in m["decisive"].values()} | {str(g) for v in m["should_be_absent"].values() for g in v})
    raw = load_pseudobulk_genes(cohort, genes, group_ids=list(ct.group_id))
    pooled = pd.DataFrame({c: raw[list(ct.loc[ct.parent_cell_type == c, "group_id"])].sum(axis=1, min_count=1)
                           for c in compartments})
    totals = ct.groupby("parent_cell_type")["total_umi"].sum().reindex(compartments).astype(float)
    cp = pooled.astype(float) / totals.to_numpy(float)[None, :] * 1e4
    table = c2_evaluate(cp, ctl)
    table.insert(0, "cohort", cohort)

    # per-sample ranks: descriptive only (config controls.C2_per_sample_ranks)
    n_ok = []
    for r in table.itertuples():
        if r.gene not in raw.index or not np.isfinite(r.marker_rank):
            n_ok.append(np.nan)
            continue
        k = 0
        for _sample, grp in ct.groupby("sample"):
            v = raw.loc[r.gene, list(grp.group_id)].astype(float) / grp.set_index("group_id")["total_umi"].reindex(
                list(grp.group_id)).to_numpy(float) * 1e4
            v.index = list(grp.parent_cell_type)
            if r.compartment not in v.index:
                continue
            rk = 1 + int((v > v[r.compartment]).sum())
            k += int(rk == 1) if r.role == "decisive" else int(rk >= int(ctl["C2_should_be_absent_rank_min"]))
        n_ok.append(k)
    table["n_samples_rank_rule_met_descriptive"] = n_ok

    summary = []
    for comp in compartments:
        sub = table[table.compartment == comp]
        if sub.empty:
            summary.append({"cohort": cohort, "compartment": comp, "n_rules": 0, "n_failed": 0,
                            "c2_pass": True, "note": "no C2 rule for this compartment (plan §7.0 C2)"})
            continue
        n_fail = int((~sub.passes.astype(bool)).sum())
        notes = "; ".join(x for x in sub.note.astype(str) if x)
        summary.append({"cohort": cohort, "compartment": comp, "n_rules": int(len(sub)), "n_failed": n_fail,
                        "c2_pass": n_fail == 0, "note": notes})
    summ = pd.DataFrame(summary)
    if log:
        for r in summ.itertuples():
            log.info("C2 %s %s: %d rules, %d failed, pass=%s", cohort, r.compartment, r.n_rules, r.n_failed,
                     r.c2_pass)
    return ({"c2_marker_sanity": table, "c2_summary": summ},
            {"pass_by_compartment": {r.compartment: bool(r.c2_pass) for r in summ.itertuples()}})


# --------------------------------------------------------------------------------------
# C3 - ambient / purity annex (blocks expression claims about the population; never composition)
# --------------------------------------------------------------------------------------

def c3_ambient_annex(cohort: str, cfg: dict, aim_cfg: dict, groups: pd.DataFrame, sheet: pd.DataFrame,
                     log=None):
    """Plan §7.0 C3 with the amendment-2 sibling set and z-scope (§7.1): siblings exclude the excluded
    labels and the population's own labels and need >= 20 cells in that sample; z is taken over every
    eligible population and sibling pseudobulk in samples with >= 200 cells; a sample is evaluable iff the
    population pseudobulk has >= 20 cells and at least one sibling qualifies."""
    ctl = cfg["controls"]
    min_cells = int(ctl["C3_min_cells_evaluable"])
    samples = eligible_samples(sheet, cohort)
    rows = []
    for population, parent in TRIPLE_POPULATIONS:
        pop_all = population_groups(groups, population, parent)
        pop = pop_all[(pop_all.n_cells >= min_cells) & (pop_all["sample"].isin(samples))]
        sib = sibling_groups(groups, cfg, population, parent, samples, min_cells)
        if pop_all.empty:
            rows.append({"cohort": cohort, "population": population, "parent_cell_type": parent,
                         "sample": "", "evaluable": False, "note": "population absent in this cohort"})
            continue
        support_spec = ctl["C3_support_sets"].get(population)
        support_genes = resolve_gene_set(cfg, support_spec)
        ids = list(pop.group_id) + list(sib.group_id)
        if ids:
            amb = score_gene_set(cohort, ids, resolve_gene_set(cfg, "AMBIENT_EPI"), groups, set_name="AMBIENT_EPI")
            sup = score_gene_set(cohort, ids, support_genes, groups,
                                 set_name=support_spec if isinstance(support_spec, str) else "")
        meta = groups.set_index("group_id")
        for _, prow in pop_all.iterrows():
            gid, sample, n_cells = prow["group_id"], str(prow["sample"]), int(prow["n_cells"])
            sib_ids = list(sib.loc[sib["sample"] == sample, "group_id"])
            evaluable = bool(gid in set(pop.group_id) and len(sib_ids) > 0)
            if not evaluable:
                rows.append({"cohort": cohort, "population": population, "parent_cell_type": parent,
                             "sample": sample, "n_cells": n_cells, "evaluable": False, "n_siblings": len(sib_ids),
                             "sample_fails_c3": False,
                             "note": f"not evaluable (population < {min_cells} cells, sample < 200 cells, or "
                                     f"no sibling with >= {min_cells} cells)"})
                continue
            sib_amb = [float(amb["score"].get(g, np.nan)) for g in sib_ids]
            sib_sup = [float(sup["score"].get(g, np.nan)) for g in sib_ids]
            sib_amb = [v for v in sib_amb if np.isfinite(v)]
            sib_sup = [v for v in sib_sup if np.isfinite(v)]
            pop_amb = float(amb["score"].get(gid, np.nan))
            pop_sup = float(sup["score"].get(gid, np.nan))
            half1 = bool(sib_amb and np.isfinite(pop_amb) and pop_amb > max(sib_amb))
            half2 = bool(sib_sup and np.isfinite(pop_sup) and pop_sup < float(np.median(sib_sup)))
            rows.append({"cohort": cohort, "population": population, "parent_cell_type": parent,
                         "sample": sample, "n_cells": n_cells, "evaluable": True,
                         "ambient_epi": pop_amb, "ambient_epi_max_sibling": max(sib_amb) if sib_amb else np.nan,
                         "support_gene_mean": pop_sup,
                         "support_gene_median_sibling": float(np.median(sib_sup)) if sib_sup else np.nan,
                         "support_genes": ",".join(support_genes), "n_siblings": len(sib_ids),
                         "siblings": ",".join(str(meta.loc[g, "population"]) for g in sib_ids),
                         "half1_ambient_exceeds_max": half1, "half2_support_below_median": half2,
                         "sample_fails_c3": bool(half1 and half2), "note": ""})
    table = pd.DataFrame(rows)
    summary, pass_by_pop = [], {}
    for population, parent in TRIPLE_POPULATIONS:
        sub = table[(table.population == population)]
        ev = sub[sub.evaluable.astype(bool)] if not sub.empty else sub
        n_fail = int(ev.sample_fails_c3.astype(bool).sum()) if not ev.empty else 0
        c3_pass = bool(n_fail == 0)
        pass_by_pop[population] = c3_pass
        summary.append({"cohort": cohort, "population": population, "parent_cell_type": parent,
                        "n_evaluable_samples": int(len(ev)), "n_failing_samples": n_fail,
                        "aggregation": str(ctl["C3_aggregation"]), "c3_pass": c3_pass,
                        "population_present": bool(not sub.empty and (sub["sample"].astype(str) != "").any())})
    summ = pd.DataFrame(summary)
    if log:
        for r in summ.itertuples():
            log.info("C3 %s %s: %d evaluable samples, %d failing, pass=%s", cohort, r.population,
                     r.n_evaluable_samples, r.n_failing_samples, r.c3_pass)
    return {"c3_ambient_annex": table, "c3_summary": summ}, {"pass_by_population": pass_by_pop}


# --------------------------------------------------------------------------------------
# C4 - dissociation-stress differential: a NON-GATING flag within four compartments
# --------------------------------------------------------------------------------------

def c4_stress_flag(cohort: str, cfg: dict, aim_cfg: dict, groups: pd.DataFrame, sheet: pd.DataFrame,
                   contrast: str, log=None):
    """z-scores over the case and control pseudobulks of the ELIGIBLE pairs only (amendment 2, M-5)."""
    ctl = cfg["controls"]
    min_cells = int(cfg["inclusion"]["min_cells_per_pseudobulk"])
    stress_genes = resolve_gene_set(cfg, "DISSOC_STRESS")
    comps = list(ctl["C4_compartments"]) + ["ALL"]
    per_pair_rows, summary_rows = [], []
    for comp in comps:
        level, pop = ("all", "ALL") if comp == "ALL" else ("Cell_type", comp)
        pairs = eligible_pairs_for(groups, sheet, cohort, contrast, level, pop, min_cells)
        if not pairs:
            summary_rows.append({"cohort": cohort, "compartment": comp, "contrast": contrast, "n_pairs": 0,
                                 "n_used": 0, "c4_flag": False, "note": "no eligible pair"})
            continue
        ids = [p["group_case"] for p in pairs] + [p["group_control"] for p in pairs]
        sc = score_gene_set(cohort, ids, stress_genes, groups, set_name="DISSOC_STRESS")
        expr = sc["expr"]
        diffs, gene_lfc = [], []
        for p in pairs:
            ga, gb = p["group_case"], p["group_control"]
            d = float(sc["score"].get(ga, np.nan)) - float(sc["score"].get(gb, np.nan))
            if not np.isfinite(d):
                continue
            diffs.append(d)
            with np.errstate(divide="ignore", invalid="ignore"):
                lfc = np.log2((np.expm1(expr[ga].to_numpy(float)) + 1.0) / (np.expm1(expr[gb].to_numpy(float)) + 1.0))
            gene_lfc.append(lfc)
            per_pair_rows.append({"cohort": cohort, "compartment": comp, "contrast": contrast,
                                  "patient": p["patient"], "score_case": float(sc["score"].get(ga, np.nan)),
                                  "score_control": float(sc["score"].get(gb, np.nan)), "diff": d,
                                  "n_cells_case": p["n_cells_case"], "n_cells_control": p["n_cells_control"]})
        d = np.asarray(diffs, float)
        n_used = int(np.sum(d != 0))
        hl = S.hodges_lehmann(d) if len(d) else np.nan
        ci = S.walsh_interval(d) if len(d) else {"ci_low": np.nan, "ci_high": np.nan, "ci_level_exact": np.nan}
        n_major = int(max((d > 0).sum(), (d < 0).sum())) if len(d) else 0
        need = math.ceil(float(ctl["C4_flag_majority_fraction"]) * n_used) if n_used else 0
        flag = bool((np.isfinite(hl) and abs(hl) >= float(ctl["C4_flag_hl_abs"])) or (n_used > 0 and n_major >= need))
        mean_lfc = float(np.nanmean(np.nanmean(np.vstack(gene_lfc), axis=0))) if gene_lfc else np.nan
        summary_rows.append({"cohort": cohort, "compartment": comp, "contrast": contrast,
                             "n_pairs": int(len(d)), "n_used": n_used, "hl_estimate": hl,
                             "ci_low": ci["ci_low"], "ci_high": ci["ci_high"],
                             "ci_level_exact": ci["ci_level_exact"], "n_majority_sign": n_major,
                             "majority_needed": need, "mean_per_gene_log2fc": mean_lfc,
                             "rule": f"abs(hl) >= {ctl['C4_flag_hl_abs']} OR n_majority_sign >= ceil("
                                     f"{ctl['C4_flag_majority_fraction']} * n_used)",
                             "c4_flag": flag, "gating": bool(ctl["C4_gating"]),
                             "note": "non-gating flag; no equivalence is claimed (plan §10 limitation 11); "
                                     "z over the eligible pairs' pseudobulks only (amendment 2)"})
    summ = pd.DataFrame(summary_rows)
    if log:
        for r in summ.itertuples():
            log.info("C4 %s %s: n_used=%s hl=%.3g flag=%s", cohort, r.compartment, getattr(r, "n_used", "NA"),
                     getattr(r, "hl_estimate", float("nan")), r.c4_flag)
    return ({"c4_stress_per_pair": pd.DataFrame(per_pair_rows), "c4_summary": summ},
            {"flag_by_compartment": {r.compartment: bool(r.c4_flag) for r in summ.itertuples()}})


def c4_sample_scores(cohort: str, cfg: dict, groups: pd.DataFrame, compartment: str,
                     samples: list[str]) -> pd.Series:
    """Per-sample DISSOC_STRESS score of one compartment, centred, for the stress-adjusted DE model.

    The z-scores are computed across exactly the samples entering that DE model (plan §7.1 scoring rule),
    which is why this is recomputed here rather than read from the C4 table.
    """
    sel = groups[(groups.level == "Cell_type") & (groups.parent_cell_type == compartment)
                 & (groups["sample"].isin(samples))]
    if sel.empty:
        return pd.Series(dtype=float)
    sc = score_gene_set(cohort, list(sel.group_id), resolve_gene_set(cfg, "DISSOC_STRESS"), groups,
                        set_name="DISSOC_STRESS")
    meta = sel.set_index("group_id")
    out = pd.Series({meta.loc[g, "sample"]: float(sc["score"].get(g, np.nan)) for g in sel.group_id})
    return out - out.mean()


# --------------------------------------------------------------------------------------
# C5 - patient coverage
# --------------------------------------------------------------------------------------

def c5_patient_coverage(cohort: str, cfg: dict, cell_counts: pd.DataFrame, log=None):
    min_patients = int(cfg["controls"]["C5_min_patients_per_class"])
    rows = []
    pops = {"Myofibroblasts": ["Myofibroblasts"], "SPP1+": list(cfg["populations"]["R4"]["numerator"]),
            "Regulatory T cells": ["Regulatory T cells"],
            "Anti-inflammatory": ["Anti-inflammatory"], "Pro-inflammatory": ["Pro-inflammatory"],
            "CD8+ T cells": ["CD8+ T cells"]}
    cc = cell_counts[cell_counts.cohort == cohort]
    for pop, labels in pops.items():
        sub = cc[cc.cell_subtype.isin([str(x) for x in labels])]
        present = sub[sub.n_cells > 0]
        for cls in sorted(cc["class"].unique()):
            n_pat = int(present[present["class"] == cls]["patient"].nunique())
            rows.append({"cohort": cohort, "population": pop, "class": cls, "n_patients_with_population": n_pat,
                         "rule": f"n_patients_with_population >= {min_patients}",
                         "passes": bool(n_pat >= min_patients)})
    table = pd.DataFrame(rows)
    summ = (table.groupby(["cohort", "population"], as_index=False)
                 .agg(n_classes=("class", "count"), n_failing_classes=("passes", lambda s: int((~s).sum()))))
    summ["c5_pass"] = summ.n_failing_classes == 0
    if log:
        for r in summ.itertuples():
            log.info("C5 %s %s: failing classes %d, pass=%s", cohort, r.population, r.n_failing_classes,
                     r.c5_pass)
    return ({"c5_patient_coverage": table, "c5_summary": summ},
            {"pass_by_population": {r.population: bool(r.c5_pass) for r in summ.itertuples()}})


# --------------------------------------------------------------------------------------
# C6 - positive control: loss of terminal colonocyte differentiation (STOP all biology)
# --------------------------------------------------------------------------------------

def c6_decision(n_used: int, n_down: int, ctl: dict) -> tuple[bool, str]:
    """Plan §7.0 C6 rule as a pure function."""
    if n_used >= 10:
        need = int(ctl["C6_min_pairs_down"])
        return bool(n_down >= need), f"n_pairs_down >= {need} of 10"
    need = math.ceil(float(ctl["C6_fraction_rule"]) * n_used)
    ok = bool(n_used >= int(ctl["C6_min_n_used"]) and n_down >= need)
    return ok, (f"n_used < 10 -> n_pairs_down >= ceil({ctl['C6_fraction_rule']} * n_used) = {need} "
                f"and n_used >= {ctl['C6_min_n_used']}")


def sign_test_p_one_sided(n_down: int, n_used: int) -> float:
    """Exact one-sided sign-test p, P(X >= n_down | n_used, 0.5)."""
    import scipy.stats as sstats

    if n_used <= 0:
        return float("nan")
    return float(sstats.binom.sf(int(n_down) - 1, int(n_used), 0.5))


def c6_decision_amendment3(n_used: int, n_down: int, ctl: dict) -> tuple[bool, float, str]:
    """Plan §7.0 C6 AMENDMENT 3 (post-data; `config: controls.C6_amendment3`) as a pure function.

    Used ONLY to decide whether the labelled deviation analysis may run; the pre-registered outcome is
    `c6_decision` and is never replaced. With >= 10 usable pairs the frozen rule applies unchanged. With
    fewer: pass iff n_used >= min_n_used AND n_pairs_down >= ceil(fraction * n_used) AND the exact one-sided
    sign-test p <= max_sign_test_p_one_sided. Returns (pass, p_one_sided, rule text).
    """
    a3 = ctl["C6_amendment3"]
    p = sign_test_p_one_sided(n_down, n_used)
    if not bool(a3["enabled"]):
        return False, p, "amendment 3 disabled"
    if n_used >= 10:
        ok, rule = c6_decision(n_used, n_down, ctl)
        return ok, p, f"n_used >= 10: frozen rule unchanged ({rule})"
    need = math.ceil(float(ctl["C6_fraction_rule"]) * n_used)
    bound = float(a3["max_sign_test_p_one_sided"])
    ok = bool(n_used >= int(a3["min_n_used"]) and n_down >= need and np.isfinite(p) and p <= bound)
    return ok, p, (f"amendment 3: n_used >= {a3['min_n_used']} and n_pairs_down >= ceil("
                   f"{ctl['C6_fraction_rule']} * n_used) = {need} and one-sided sign p <= {bound}")


def c6_colonocyte(cohort: str, cfg: dict, aim_cfg: dict, groups: pd.DataFrame, sheet: pd.DataFrame,
                  contrast: str, log=None):
    """z over the case and control epithelial pseudobulks of the ELIGIBLE pairs only (amendment 2, M-5)."""
    ctl = cfg["controls"]
    comp = str(aim_cfg["controls"]["C6"]["compartment"])
    min_cells = int(cfg["inclusion"]["min_cells_per_pseudobulk"])
    genes = resolve_gene_set(cfg, "COLONOCYTE_TERMINAL")
    pairs = eligible_pairs_for(groups, sheet, cohort, contrast, "Cell_type", comp, min_cells)
    n_declared = len(declared_pairs(sheet, cohort, contrast))
    rows = []
    if pairs:
        ids = [p["group_case"] for p in pairs] + [p["group_control"] for p in pairs]
        sc = score_gene_set(cohort, ids, genes, groups, set_name="COLONOCYTE_TERMINAL")
        for p in pairs:
            sa = float(sc["score"].get(p["group_case"], np.nan))
            sb = float(sc["score"].get(p["group_control"], np.nan))
            rows.append({"cohort": cohort, "patient": p["patient"], "sample_case": p["sample_case"],
                         "sample_control": p["sample_control"], "score_case": sa, "score_control": sb,
                         "diff": sa - sb, "down_in_tumour": bool(np.isfinite(sa - sb) and (sa - sb) < 0),
                         "n_cells_case": p["n_cells_case"], "n_cells_control": p["n_cells_control"],
                         "eligible": True})
    table = pd.DataFrame(rows)
    n_used = int(len(table))
    n_down = int(table.down_in_tumour.sum()) if n_used else 0
    ok, rule = c6_decision(n_used, n_down, ctl)
    ok3, p3, rule3 = c6_decision_amendment3(n_used, n_down, ctl)
    summ = pd.DataFrame([{"cohort": cohort, "compartment": comp, "n_pairs_declared": n_declared,
                          "n_used": n_used, "n_pairs_down": n_down, "rule": rule, "c6_pass": bool(ok),
                          "sign_test_p_one_sided": p3, "rule_amendment3": rule3,
                          "c6_pass_amendment3": bool(ok3),
                          "c6_pass_note": "c6_pass = frozen pre-registered rule (the study's outcome); "
                                          "c6_pass_amendment3 = post-data rule that only permits a labelled "
                                          "deviation analysis",
                          "genes": ",".join(genes),
                          "note": "STOP all biology on failure (plan §7.0 C6, §9 risk 1); z over the eligible "
                                  "pairs' epithelial pseudobulks only (amendment 2)"}])
    if log:
        log.info("C6 %s: n_used=%d n_pairs_down=%d rule=%s pass=%s", cohort, n_used, n_down, rule, ok)
        log.info("C6 %s amendment 3 (post-data): one-sided sign p = %.5g; %s -> pass=%s", cohort, p3, rule3, ok3)
    return {"c6_colonocyte": table, "c6_summary": summ}, {"c6_pass": bool(ok), "c6_pass_amendment3": bool(ok3),
                                                          "sign_test_p_one_sided": p3, "n_used": n_used,
                                                          "n_pairs_down": n_down}


# --------------------------------------------------------------------------------------
# C7 - pseudobulk chromosome-arm expression deviation (descriptive, NON-GATING); amendment 2 rule
# --------------------------------------------------------------------------------------

def c7_arm_calls(cp_sample: pd.Series, ref: pd.Series, arm_of: dict, min_ref_cp10k: float,
                 min_genes: int, thr: float) -> pd.DataFrame:
    """Arm calls for ONE pseudobulk (pure). Genes with reference CP10K >= min_ref_cp10k only;
    lr = log2((cp + 1)/(ref + 1)) centred by its median over the retained genes; an arm with >= min_genes
    retained genes deviates iff |median lr| >= thr."""
    keep = [g for g in cp_sample.index if g in arm_of and g in ref.index and np.isfinite(ref[g])
            and float(ref[g]) >= min_ref_cp10k and np.isfinite(cp_sample[g])]
    if not keep:
        return pd.DataFrame(columns=["arm", "n_genes", "median_centred_log2_ratio", "deviating"])
    lr = np.log2((cp_sample[keep].astype(float) + 1.0) / (ref[keep].astype(float) + 1.0))
    lr = lr - float(np.median(lr))
    arms = pd.Series([arm_of[g] for g in keep], index=keep)
    rows = []
    for arm, idx in arms.groupby(arms).groups.items():
        vals = lr.loc[list(idx)].to_numpy(float)
        if len(vals) < min_genes:
            continue
        med = float(np.median(vals))
        rows.append({"arm": arm, "n_genes": int(len(vals)), "median_centred_log2_ratio": med,
                     "deviating": bool(abs(med) >= thr)})
    return pd.DataFrame(rows)


def c7_sample_pattern(n_dev_epi, n_dev_others: list) -> tuple[bool, bool]:
    """(evaluable, pattern): evaluable iff the epithelial and >= 1 other pseudobulk are evaluable; pattern
    iff n_dev(Epithelial) > max over the evaluable others (plan §7.0 C7, amendment 2)."""
    others = [x for x in n_dev_others if x is not None]
    if n_dev_epi is None or not others:
        return False, False
    return True, bool(n_dev_epi > max(others))


def c7_arm_deviation(cohort: str, cfg: dict, aim_cfg: dict, groups: pd.DataFrame, sheet: pd.DataFrame,
                     gene_to_arm: pd.DataFrame, log=None):
    from .aim import drop_ig_tr

    ctl = cfg["controls"]
    comps = [str(c) for c in ctl["C7_compartments"]]
    min_cells = int(ctl["C7_min_cells_per_pseudobulk"])
    min_genes = int(ctl["C7_min_genes_per_arm"])
    thr = float(ctl["C7_arm_deviation_abs_log2"])
    min_ref = float(ctl["C7_min_reference_cp10k"])
    epi = str(aim_cfg["controls"]["C6"]["compartment"])
    samples = eligible_samples(sheet, cohort)
    sel = groups[(groups.level == "Cell_type") & (groups.parent_cell_type.isin(comps))
                 & (groups.n_cells >= min_cells) & (groups["sample"].isin(samples))]
    g2a = gene_to_arm.copy()
    g2a["chromosome"] = g2a["chromosome"].astype(str)
    if str(ctl["C7_chromosomes"]) == "autosomes_only":
        g2a = g2a[g2a["chromosome"].isin([str(i) for i in range(1, 23)])]
    g2a = g2a[g2a["arm"].astype(str).str.len() > 0]
    kept, _ = drop_ig_tr(list(g2a["symbol"].astype(str)))
    g2a = g2a[g2a["symbol"].astype(str).isin(set(kept))]
    arm_of = dict(zip(g2a["symbol"].astype(str), g2a["arm"].astype(str)))
    if sel.empty or not arm_of:
        empty = pd.DataFrame([{"cohort": cohort, "c7_available": False,
                               "note": "no eligible pseudobulk or no autosomal gene->arm mapping"}])
        return {"c7_arm_deviation": pd.DataFrame(), "c7_summary": empty}, {"c7_available": False}
    raw = load_pseudobulk_genes(cohort, sorted(arm_of), group_ids=list(sel.group_id))
    expr = cp10k(raw, groups, log1p=False)
    meta = sel.set_index("group_id")
    refs = {}
    for c in comps:
        ids = [g for g in sel.group_id if meta.loc[g, "parent_cell_type"] == c and meta.loc[g, "class"] == "Normal"]
        if ids:
            refs[c] = expr[ids].mean(axis=1)
    rows, n_dev = [], {}
    for gid in sel.group_id:
        comp, cls, sample = meta.loc[gid, "parent_cell_type"], meta.loc[gid, "class"], meta.loc[gid, "sample"]
        for ref_name, ref, annex in (("same_compartment_pooled_normal", refs.get(comp), False),
                                     ("pooled_normal_mucosa_epithelial", refs.get(epi), comp != epi)):
            if ref is None or (ref_name == "pooled_normal_mucosa_epithelial" and comp == epi):
                continue
            calls = c7_arm_calls(expr[gid], ref, arm_of, min_ref, min_genes, thr)
            for r in calls.itertuples():
                rows.append({"cohort": cohort, "sample": sample, "class": cls, "compartment": comp,
                             "reference": ref_name, "descriptive_annex": annex, "arm": r.arm,
                             "n_genes": r.n_genes, "median_centred_log2_ratio": r.median_centred_log2_ratio,
                             "deviating": r.deviating, "threshold_abs_log2": thr})
            if not annex:
                n_dev[(sample, comp)] = int(calls["deviating"].sum()) if not calls.empty else None
    table = pd.DataFrame(rows)
    # per tumour sample: Epithelial vs the max over its evaluable Myeloid / T / Stromal pseudobulks
    others = [c for c in comps if c != epi]
    samp_rows = []
    tumours = sorted({meta.loc[g, "sample"] for g in sel.group_id if meta.loc[g, "class"] == "Tumor"})
    for s in tumours:
        e = n_dev.get((s, epi))
        o = [n_dev.get((s, c)) for c in others]
        evaluable, pattern = c7_sample_pattern(e, o)
        samp_rows.append({"cohort": cohort, "sample": s, "n_dev_epithelial": e,
                          **{f"n_dev_{c.replace(' ', '_')}": n_dev.get((s, c)) for c in others},
                          "evaluable": evaluable, "pattern_as_expected": pattern})
    sp = pd.DataFrame(samp_rows)
    n_eval = int(sp.evaluable.sum()) if not sp.empty else 0
    n_pat = int(sp.pattern_as_expected.sum()) if not sp.empty else 0
    summ = pd.DataFrame([{"cohort": cohort, "reference": "same_compartment_pooled_normal",
                          "n_evaluable_tumour_samples": n_eval, "n_samples_pattern": n_pat,
                          "rule": str(ctl["C7_cohort_rule"]),
                          "c7_pattern_as_expected": bool(n_eval > 0 and 2 * n_pat > n_eval),
                          "c7_available": bool(n_eval > 0), "gating": bool(ctl["C7_gating"]),
                          "note": ("" if n_eval > 0 else "no evaluable tumour sample")}])
    if log:
        log.info("C7 %s: %d of %d evaluable tumour samples show the expected pattern -> %s", cohort, n_pat,
                 n_eval, bool(summ.c7_pattern_as_expected.iloc[0]))
    return ({"c7_arm_deviation": table, "c7_per_sample": sp, "c7_summary": summ},
            {"c7_available": bool(n_eval > 0),
             "note": "" if n_eval > 0 else (f"no tumour sample has an epithelial and another pseudobulk with an "
                                            f"arm of >= {min_genes} expressed autosomal genes")})
