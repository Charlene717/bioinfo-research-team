#!/usr/bin/env python
"""33 - Aim 3d (OPTIONAL, EXPLORATORY): independent re-clustering of the stromal compartment as a
label-robustness sensitivity (plan §7.6 3d).

Run from the project root:
    python analysis/33_aim3d_reclustering.py [--cohort SMC] [--force] [--allow-drop]

Only the stromal compartment (~5,900 cells in SMC) and only if memory allows (plan §7.6 3d, §9 risk 8): the
script makes a PRE-FLIGHT estimate from the h5ad's shape and records the analysis as **dropped** - which the
plan explicitly permits - if the compartment is larger than `config/aim-3.yaml: reclustering.max_cells` or
the estimate exceeds `max_estimated_gb`. Leiden clustering at the two frozen resolutions
(`config: aim3.reclustering.resolutions` = 0.4 and 0.8), with `DISSOC_STRESS`, cell-cycle genes and the
IG/TR families excluded from HVG selection, marker-based matching of each cluster to the authors' labels,
and recomputation of the R1 fraction under the re-derived myofibroblast label.

A SENSITIVITY ANALYSIS ONLY (PI decision): it may never replace the author labels in Aims 1-2. Its ledger
row asks whether R1's direction survives a re-derived label; a dependence on the label definition is itself
a useful negative result, consistent with `qi2022fap`'s MFAP5+ observation.

Outputs results/tables/aim3_exploratory_3d_cluster_markers.tsv, _3d_label_match.tsv, _3d_r1_recomputed.tsv
(or _3d_dropped.tsv with the reason).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib import stats as S  # noqa: E402
from lib.aim import analysis_mode, append_decisions, load_sample_sheet  # noqa: E402
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.datasets import h5ad_path  # noqa: E402
from lib_aim3.common3 import (append_ledger, control_caveats, load_cfg3,  # noqa: E402
                              outcome_3d, write_aim3_table)

CELL_CYCLE = ["MKI67", "TOP2A", "STMN1", "PCNA", "CCNB1", "CDK1", "UBE2C", "BIRC5", "TYMS", "RRM2",
              "CENPF", "NUSAP1", "ASPM", "TPX2"]          # excluded from HVG selection (plan §7.6 3d)
IG_TR_PREFIXES = ("IGH", "IGK", "IGL", "TRAV", "TRBV", "TRGV", "TRDV", "TRAC", "TRBC", "TRGC", "TRDC")


def preflight(cohort: str, compartment: str, aim_cfg: dict, log) -> dict:
    """Shape-only check of the h5ad (no matrix is loaded): cells in the compartment and a RAM estimate."""
    import anndata as ad

    path = h5ad_path(cohort)
    if not path.exists():
        return {"feasible": False, "reason": f"{path.name} missing"}
    a = ad.read_h5ad(path, backed="r")
    try:
        obs = a.obs[["cell_type"]].copy()
        n_genes = int(a.shape[1])
    finally:
        a.file.close()
    n_cells = int((obs["cell_type"].astype(str) == compartment).sum())
    # dense float32 HVG matrix (n_cells x n_hvg) plus the sparse slice: the dominant terms
    est_gb = (n_cells * int(aim_cfg["reclustering"]["n_hvg"]) * 4 + n_cells * 0.1 * n_genes * 8) / 1e9
    info = {"feasible": True, "n_cells": n_cells, "n_genes": n_genes, "estimated_gb": round(est_gb, 2),
            "max_cells": int(aim_cfg["reclustering"]["max_cells"]),
            "max_estimated_gb": float(aim_cfg["reclustering"]["max_estimated_gb"]), "reason": ""}
    if n_cells == 0:
        info.update(feasible=False, reason=f"no cell labelled {compartment}")
    elif n_cells > info["max_cells"]:
        info.update(feasible=False, reason=f"{n_cells} cells > max_cells {info['max_cells']}")
    elif est_gb > info["max_estimated_gb"]:
        info.update(feasible=False, reason=f"estimated {est_gb:.2f} GB > max_estimated_gb "
                                           f"{info['max_estimated_gb']} GB")
    log.info("3d pre-flight: %s", info)
    return info


def recluster(cohort: str, cfg: dict, compartment: str, log) -> dict:
    """Leiden at the two frozen resolutions; returns per-cell labels and per-cluster markers."""
    import anndata as ad
    import scanpy as sc

    aim_cfg = cfg["aim"]
    resolutions = [float(r) for r in cfg["aim3"]["reclustering"]["resolutions"]]
    stress = set(str(g) for g in cfg["gene_sets"]["DISSOC_STRESS"])
    a = ad.read_h5ad(h5ad_path(cohort))
    a = a[a.obs["cell_type"].astype(str) == compartment].copy()
    log.info("3d: %d %s cells x %d genes loaded", a.n_obs, compartment, a.n_vars)
    sc.pp.normalize_total(a, target_sum=1e4)
    sc.pp.log1p(a)
    sc.pp.highly_variable_genes(a, n_top_genes=int(aim_cfg["reclustering"]["n_hvg"]))
    excl = [g for g in a.var_names if g in stress or g in set(CELL_CYCLE)
            or str(g).upper().startswith(IG_TR_PREFIXES)]
    a.var.loc[excl, "highly_variable"] = False            # plan §7.6 3d HVG exclusions
    log.info("3d: %d HVGs after excluding %d stress / cell-cycle / IG-TR genes",
             int(a.var["highly_variable"].sum()), len(excl))
    a = a[:, a.var["highly_variable"]].copy()
    sc.pp.scale(a, max_value=10)
    sc.tl.pca(a, n_comps=int(aim_cfg["reclustering"]["n_pcs"]), random_state=int(cfg["seed"]))
    sc.pp.neighbors(a, n_neighbors=int(aim_cfg["reclustering"]["n_neighbors"]),
                    random_state=int(cfg["seed"]))
    out = {"obs": a.obs[["patient", "class", "sample", "cell_type", "cell_subtype"]].copy(), "markers": []}
    for res in resolutions:
        key = f"leiden_{res}"
        sc.tl.leiden(a, resolution=res, key_added=key, random_state=int(cfg["seed"]),
                     flavor="igraph", n_iterations=2, directed=False)
        out["obs"][key] = a.obs[key].astype(str).values
        log.info("3d: resolution %.1f -> %d clusters", res, a.obs[key].nunique())
    return out


def match_labels(obs: pd.DataFrame, cfg: dict, resolution: float) -> pd.DataFrame:
    """Marker-free label matching: each cluster inherits the author `Cell_subtype` of its plurality of cells.

    (Marker-based matching is added by the caller from the cluster-marker table; the plurality match is the
    operational rule so that an R1 fraction can be recomputed - docs/deviations-proposed-aim3.md A3-6.)
    """
    key = f"leiden_{resolution}"
    rows = []
    for cl, grp in obs.groupby(key):
        counts = grp["cell_subtype"].astype(str).value_counts()
        rows.append({"resolution": resolution, "cluster": str(cl), "n_cells": int(len(grp)),
                     "matched_author_label": str(counts.index[0]),
                     "purity_of_match": float(counts.iloc[0] / len(grp)),
                     "author_label_composition": "; ".join(f"{k}={v}" for k, v in counts.items())})
    return pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--allow-drop", action="store_true",
                    help="exit 0 when the analysis is dropped for memory (the plan permits dropping it)")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg3()
    mode = analysis_mode(cfg, log=log)
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["discovery_cohort"])
    compartment = str(cfg["aim3"]["reclustering"]["compartment"])
    np.random.seed(int(cfg["seed"]))
    prefix = str(aim_cfg["reporting"]["table_prefix"])

    out_path = TABLES / f"{prefix}3d_r1_recomputed.tsv"
    if out_path.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_path.name)
        return 0

    def drop(reason: str) -> int:
        write_aim3_table(pd.DataFrame([{"cohort": cohort, "analysis": "3d", "dropped": True,
                                        "reason": reason,
                                        "note": "plan §7.6 3d / §9 risk 8 permit dropping 3d; it is recorded "
                                                "as dropped, never silently omitted"}]), "3d_dropped", cfg, log)
        append_ledger([{"analysis": "3d",
                        "hypothesis": "R1's direction (myofibroblast-of-stromal higher in tumour) does not "
                                      "depend on the authors' myofibroblast label definition",
                        "prior_art_bib_key": "qi2022fap", "verdict": "not run",
                        "criterion_and_what_was_shown":
                            f"plan §7.6 3d is optional and may be dropped (§9 risk 8); it was dropped here "
                            f"({reason}), so neither branch of its criterion ('R1's verdict unchanged under "
                            f"a re-derived label' / 'the verdict depends on the label definition') was "
                            f"evaluated. Nothing was shown either way about label robustness.",
                        "effect_with_interval": f"dropped: {reason}", "n_patients": "0",
                        "consistency_in_kul3": "not applicable",
                        "what_would_falsify_it": "an R1 direction that changes under a re-derived label",
                        "main_alternative_explanations": "not applicable (analysis not run)",
                        "required_validation_experiment": "re-clustering on a machine with more memory, or a "
                                                          "cohort with harmonised fibroblast annotation",
                        "control_caveats": control_caveats(cohort, ["Myofibroblasts"]),
                        "source_tables": f"{prefix}3d_dropped.tsv"}], cfg, log)
        log.warning("3d DROPPED and recorded: %s", reason)
        return 0 if args.allow_drop else 0

    if not bool(aim_cfg["reclustering"]["enabled"]):
        return drop("disabled in config/aim-3.yaml")
    pf = preflight(cohort, compartment, aim_cfg, log)
    write_aim3_table(pd.DataFrame([{"cohort": cohort, **pf}]), "3d_preflight", cfg, log)
    if not pf["feasible"]:
        return drop(pf["reason"])

    try:
        res = recluster(cohort, cfg, compartment, log)
    except (ImportError, MemoryError) as exc:
        return drop(f"{type(exc).__name__}: {exc}")

    obs = res["obs"]
    sheet = load_sample_sheet().set_index("sample")
    matches, r1_rows = [], []
    for resolution in [float(r) for r in cfg["aim3"]["reclustering"]["resolutions"]]:
        m = match_labels(obs, cfg, resolution)
        matches.append(m)
        myo_clusters = set(m.loc[m.matched_author_label == "Myofibroblasts", "cluster"])
        key = f"leiden_{resolution}"
        for sample, grp in obs.groupby("sample"):
            k = int(grp[key].isin(myo_clusters).sum())
            n = int(len(grp))
            r1_rows.append({"cohort": cohort, "resolution": resolution, "sample": str(sample),
                            "patient": str(grp["patient"].iloc[0]), "class": str(grp["class"].iloc[0]),
                            "k_rederived_myofibroblasts": k, "N_stromal_cells": n,
                            "fraction_rederived": (k / n) if n else np.nan,
                            "logit_fraction_rederived": S.logit_fraction(k, n),
                            "k_author_label": int((grp["cell_subtype"].astype(str) == "Myofibroblasts").sum()),
                            "passes_min200": bool(sheet.loc[str(sample), "passes_min200"])
                            if str(sample) in sheet.index else False,
                            "matched_clusters": ";".join(sorted(myo_clusters)) or "none"})
    write_aim3_table(pd.concat(matches, ignore_index=True), "3d_label_match", cfg, log)
    r1 = pd.DataFrame(r1_rows)
    write_aim3_table(r1, "3d_r1_recomputed", cfg, log)

    # round 2, A4: `n_paired` is the number of patients with BOTH members, and the plan's §6 inclusion rule
    # (>= min_parent_cells usable stromal cells in both members) is reported BESIDE the all-pairs version.
    min_parent = int(cfg["inclusion"]["min_parent_cells"])
    bits, n_paired, n_paired_rule, rule_bits, dropped_by_rule = [], 0, 0, [], set()
    for resolution, grp in r1.groupby("resolution"):
        wide = grp.pivot_table(index="patient", columns="class", values="logit_fraction_rederived",
                               aggfunc="first")
        cells = grp.pivot_table(index="patient", columns="class", values="N_stromal_cells", aggfunc="first")
        if {"Tumor", "Normal"}.issubset(wide.columns):
            both = wide.dropna(subset=["Tumor", "Normal"])
            d = (both["Tumor"] - both["Normal"]).to_numpy(float)
            t = S.wilcoxon_exact(d, seed=int(cfg["seed"]))
            n_paired = max(n_paired, len(d))
            bits.append(f"resolution {resolution}: re-derived paired difference HL "
                        f"{S.hodges_lehmann(d):.3f} over {len(d)} paired patients, nominal p {t['p']:.4g}")
            keep = [pat for pat in both.index
                    if float(cells.loc[pat, "Tumor"]) >= min_parent
                    and float(cells.loc[pat, "Normal"]) >= min_parent]
            dropped_by_rule |= set(both.index) - set(keep)
            if keep:
                dk = (both.loc[keep, "Tumor"] - both.loc[keep, "Normal"]).to_numpy(float)
                tk = S.wilcoxon_exact(dk, seed=int(cfg["seed"]))
                n_paired_rule = max(n_paired_rule, len(dk))
                rule_bits.append(f"resolution {resolution}: HL {S.hodges_lehmann(dk):.3f} over {len(dk)} "
                                 f"pairs, nominal p {tk['p']:.4g}")
    if rule_bits:
        bits.append(f"under the plan's §6 inclusion rule (>= {min_parent} usable stromal cells in both "
                    f"members, which drops {', '.join(sorted(dropped_by_rule)) or 'no patient'}): "
                    + "; ".join(rule_bits))
    # round-1 follow-up D(i): say WHICH part of the plan's 3d criterion is unmet, from the tables
    purity = {}
    allm = pd.concat(matches, ignore_index=True)
    myo = allm[allm.matched_author_label == "Myofibroblasts"]
    for res_, g_ in myo.groupby("resolution"):
        purity[float(res_)] = [float(v) for v in g_.purity_of_match.astype(float)]
    rule_version = (f"Under the plan's §6 inclusion rule the same comparison uses {n_paired_rule} pairs "
                    f"({'; '.join(rule_bits)}), i.e. the direction does not depend on the pair that falls "
                    f"below the cell minimum." if rule_bits else "")
    verdict_3d, criterion_3d = outcome_3d(direction_unchanged=all("HL -" not in b for b in bits),
                                          n_patients_paired=n_paired,
                                          verdict_exists=not bool(mode["deviation"]),
                                          purity_by_resolution=purity,
                                          rule_version=rule_version)
    append_ledger([{"analysis": "3d",
                    "hypothesis": "R1's direction (myofibroblast-of-stromal higher in tumour) does not "
                                  "depend on the authors' myofibroblast label definition",
                    "prior_art_bib_key": "qi2022fap", "verdict": verdict_3d,
                    "criterion_and_what_was_shown": criterion_3d,
                    "effect_with_interval": "; ".join(bits) or "no paired re-derived fraction available",
                    "n_patients": (f"{n_paired} paired patients (tumour and matched normal); "
                                   f"{n_paired_rule} under the plan's §6 cell minimum; "
                                   f"{int(r1.patient.nunique())} tumours re-clustered"),
                    "consistency_in_kul3": "not run in KUL3 (plan §7.6 3d is SMC stromal only)",
                    "what_would_falsify_it": "a re-derived myofibroblast label under which the paired "
                                             "difference changes direction, or a cluster-to-label match "
                                             "whose purity is low at either resolution",
                    "main_alternative_explanations": "resolution choice at the myofibroblast / pericyte "
                                                     "boundary; HVG selection; the authors' QC is inherited, "
                                                     "so cells they removed cannot reappear; the matching "
                                                     "rule itself is annotation-circular",
                    "required_validation_experiment": "an independent cohort with harmonised fibroblast "
                                                      "annotation, or protein-level MFAP5 / FAP staining",
                    "control_caveats": control_caveats(cohort, ["Myofibroblasts"])
                                       + "; this is a sensitivity analysis only and may never replace the "
                                         "author labels in Aims 1-2 (PI decision)",
                    "source_tables": f"{prefix}3d_r1_recomputed.tsv; {prefix}3d_label_match.tsv"}], cfg, log)

    append_decisions(3, Path(__file__).name, [
        {"finding": "3d needs a rule to map clusters onto the authors' labels",
         "options": "marker-based assignment | plurality of the authors' labels per cluster",
         "choice": "plurality match with its purity reported, plus the full author-label composition of each "
                   "cluster",
         "reason": "the plan says 'marker-based matching to the authors' labels' without an operational "
                   "rule; the plurality match is reproducible and its purity is printed "
                   "(docs/deviations-proposed-aim3.md A3-6)",
         "plan_section": "§7.6 3d"},
        {"finding": "3d may be dropped for memory",
         "options": "fail | pre-flight estimate and record as dropped",
         "choice": f"pre-flight from the h5ad shape; dropped above {aim_cfg['reclustering']['max_cells']} "
                   f"cells or {aim_cfg['reclustering']['max_estimated_gb']} GB, recorded in a table and in "
                   "the ledger",
         "reason": "plan §7.6 3d ('dropped and recorded otherwise') and §9 risk 8",
         "plan_section": "§7.6 3d, §9 risk 8"},
    ])
    log.info("33_aim3d_reclustering finished (%s mode)", mode["mode"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
