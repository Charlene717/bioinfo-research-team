#!/usr/bin/env python
"""32 - Aim 3c (EXPLORATORY): candidate ligand-receptor CO-OCCURRENCE on the frozen `LR_FROZEN` list
(8 pairs; plan §7.6 3c, config: ligand_receptor).

Run from the project root:
    python analysis/32_aim3c_lr_cooccurrence.py [--cohort SMC] [--force]

**Expression co-occurrence, explicitly not signalling.** Dissociated data carry no spatial information, and
published tools' output depends heavily on the chosen resource; no database-wide screen is run. The
DC -> Treg route (CCL17/CCL22-CCR4) is not testable with this taxonomy: its absence is a gap, not a negative
result (plan §7.1, §7.6 3c).

Per patient and class, each ordered (sender, receiver) pair among `Myofibroblasts`, `SPP1+` and
`Regulatory T cells` is scored as the MINIMUM of the z-scored log-normalised pseudobulk ligand expression in
the sender and receptor expression in the receiver; obligate complexes take the minimum over their chains
and are scored only where all chains are detected. Both populations must pass the >= 20-cell pseudobulk
minimum IN THE SAME SAMPLE for that sample to contribute. The paired tumour-vs-normal comparison uses the
§7.2 composition machinery (exact signed-rank, Hodges-Lehmann, exact Walsh interval), and the same score is
also reported after regressing out log(cells in sender) and log(cells in receiver), against the contributing
cell counts, and against a permutation null that shuffles the sender/receiver population labels within
sample (10,000 permutations).

Special rules implemented: CXCL12-CXCR4 adds pooled `Stromal 1/2/3` as a sender and BOTH rows are reported;
TGFB1-(TGFBR1+TGFBR2) reports the `TGFB_RESPONSE` annex score in the receiver beside the ligand-transcript
score; IL1B-IL1R1 is read only with the myeloid C4 score and is inconclusive if `c4_flag` is TRUE in
`Myeloids`; rows involving a population that failed C3 are DESCRIPTIVE (plan §7.0 C3, §9 risk 3).

Outputs results/tables/aim3_exploratory_3c_per_pair_sample.tsv, _3c_pairs.tsv and the ledger row.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib import stats as S  # noqa: E402
from lib.aim import (analysis_mode, append_decisions, cp10k, declared_pairs, load_groups,  # noqa: E402
                     load_pseudobulk_genes, load_sample_sheet, resolve_gene_set, score_gene_set)
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.controls_bio import population_groups  # noqa: E402
from lib_aim3.common3 import (append_ledger, c3_failed_populations, c4_flagged_compartments,  # noqa: E402
                              control_caveats, load_cfg3, write_aim3_table)
from lib_aim3.lr import (NOT_EVALUABLE_PAIRED, chain_score, pair_score,  # noqa: E402
                         permutation_null_within_sample, regress_out_depth, scorability_note,
                         support_3c, zscore_rows)

PERMUTATION_P_BLANKED_NOTE = ("permutation null drew score levels while the statistic is a tumour-minus-normal "
                              "difference; not a valid p; not reported (deviation A3-13)")

PARENT_OF_POP = {"Myofibroblasts": "Stromal cells", "SPP1+": "Myeloids",
                 "Regulatory T cells": "T cells", "Stromal_1_2_3": "Stromal cells"}


def population_pseudobulks(groups: pd.DataFrame, populations: list[str], samples: set, min_cells: int):
    """{population: DataFrame indexed by sample with group_id and n_cells} for eligible pseudobulks."""
    out = {}
    for pop in populations:
        parent = PARENT_OF_POP[pop]
        if pop == "Stromal_1_2_3":
            g = groups[(groups.level == "pooled") & (groups.population == pop)]
        else:
            g = population_groups(groups, pop, parent)
        g = g[(g.n_cells >= min_cells) & (g["sample"].isin(samples))]
        if not g.empty:
            out[pop] = g.set_index("sample")[["group_id", "n_cells"]]
    return out


def expression_z(cohort: str, groups: pd.DataFrame, pb: dict, genes: list[str]):
    """Per-population z-scored log1p-CP10K of the requested genes, and raw-UMI detection flags.

    The z-scores are taken across the pseudobulks OF THAT POPULATION that enter this comparison (plan §7.1
    scope rule as completed by amendment 2): "the z-scored expression in the sender" is a property of the
    sender population's own pseudobulks.
    """
    z_by_pop, detected = {}, {}
    for pop, frame in pb.items():
        ids = [str(x) for x in frame["group_id"]]
        raw = load_pseudobulk_genes(cohort, genes, group_ids=ids)
        expr = cp10k(raw, groups, log1p=True)
        z_by_pop[pop] = zscore_rows(expr)
        for g in genes:
            for gid in ids:
                v = raw.loc[g, gid] if g in raw.index else np.nan
                detected[(g, gid)] = bool(np.isfinite(v) and float(v) >= 1)
    return z_by_pop, detected


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg3()
    mode = analysis_mode(cfg, log=log)
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["discovery_cohort"])
    val_cohort = str(aim_cfg["validation_cohort"])
    np.random.seed(int(cfg["seed"]))
    lr_cfg = cfg["ligand_receptor"]
    min_cells = int(cfg["inclusion"]["min_cells_per_pseudobulk"])
    senders = [str(x) for x in cfg["populations"]["aim3c_senders"]]
    prefix = str(aim_cfg["reporting"]["table_prefix"])

    out_path = TABLES / f"{prefix}3c_pairs.tsv"
    if out_path.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_path.name)
        return 0

    sheet = load_sample_sheet()
    per_sample_rows, pair_rows = [], []
    c3_fail = {c: c3_failed_populations(c) for c in (cohort, val_cohort)}
    c4_flags = {c: c4_flagged_compartments(c) for c in (cohort, val_cohort)}

    for coh, contrast in ((cohort, "tumour_vs_normal"), (val_cohort, "tumour_vs_normal")):
        groups = load_groups(coh)
        pairs = [p for p in declared_pairs(sheet, coh, contrast)
                 if p["passes_min200_case"] and p["passes_min200_control"]]
        samples = {p["sample_case"] for p in pairs} | {p["sample_control"] for p in pairs}
        for spec in lr_cfg["pairs"]:
            ligand = str(spec["ligand"])
            receptor = [str(x) for x in spec["receptor"]]
            sender_sets = list(senders)
            if ligand == "CXCL12":
                sender_sets = sender_sets + ["Stromal_1_2_3"]      # plan §7.6 3c: BOTH rows reported
            genes = sorted(set([ligand] + receptor + resolve_gene_set(cfg, "TGFB_RESPONSE")))
            pb = population_pseudobulks(groups, sorted(set(sender_sets + senders)), samples, min_cells)
            if not pb:
                continue
            z_by_pop, detected = expression_z(coh, groups, pb, genes)
            tgfb_scores = {}
            if ligand == "TGFB1":
                for pop, frame in pb.items():
                    ids = [str(x) for x in frame["group_id"]]
                    sc = score_gene_set(coh, ids, resolve_gene_set(cfg, "TGFB_RESPONSE"), groups,
                                        set_name="TGFB_RESPONSE")
                    tgfb_scores.update({gid: float(sc["score"].get(gid, np.nan)) for gid in ids})

            for snd in sender_sets:
                for rcv in senders:
                    if snd == rcv or snd not in pb or rcv not in pb:
                        continue
                    rows, per_sample_candidates = [], {}
                    for p in pairs:
                        rec = {"cohort": coh, "contrast": contrast, "patient": p["patient"],
                               "ligand": ligand, "receptor": "+".join(receptor), "sender": snd,
                               "receiver": rcv}
                        vals = {}
                        for role, sample in (("case", p["sample_case"]), ("control", p["sample_control"])):
                            if sample not in pb[snd].index or sample not in pb[rcv].index:
                                vals[role] = np.nan
                                continue
                            gs = str(pb[snd].loc[sample, "group_id"])
                            gr = str(pb[rcv].loc[sample, "group_id"])
                            lig_z = chain_score(z_by_pop[snd], gs, [ligand], detected)
                            rec_z = chain_score(z_by_pop[rcv], gr, receptor, detected)
                            vals[role] = pair_score(lig_z, rec_z)
                            rec.update({f"ligand_z_{role}": lig_z, f"receptor_z_{role}": rec_z,
                                        f"score_{role}": vals[role],
                                        f"n_cells_sender_{role}": int(pb[snd].loc[sample, "n_cells"]),
                                        f"n_cells_receiver_{role}": int(pb[rcv].loc[sample, "n_cells"]),
                                        f"sample_{role}": sample})
                            if ligand == "TGFB1":
                                rec[f"tgfb_response_annex_receiver_{role}"] = tgfb_scores.get(gr, np.nan)
                            # candidates for the within-sample label permutation null
                            cands = []
                            for alt_s in sender_sets:
                                for alt_r in senders:
                                    if alt_s == alt_r or alt_s not in pb or alt_r not in pb:
                                        continue
                                    if sample not in pb[alt_s].index or sample not in pb[alt_r].index:
                                        continue
                                    lz = chain_score(z_by_pop[alt_s], str(pb[alt_s].loc[sample, "group_id"]),
                                                     [ligand], detected)
                                    rz = chain_score(z_by_pop[alt_r], str(pb[alt_r].loc[sample, "group_id"]),
                                                     receptor, detected)
                                    v = pair_score(lz, rz)
                                    if np.isfinite(v):
                                        cands.append(v)
                            if cands:
                                per_sample_candidates[f"{sample}:{role}"] = cands
                        rec["score_diff_case_minus_control"] = (vals.get("case", np.nan)
                                                                - vals.get("control", np.nan))
                        rec["contributes"] = bool(np.isfinite(rec["score_diff_case_minus_control"]))
                        rows.append(rec)
                        per_sample_rows.append(rec)

                    contributing = [r for r in rows if r["contributes"]]
                    d = np.array([r["score_diff_case_minus_control"] for r in contributing], float)
                    n_up = int(np.sum(d > 0))
                    test = S.wilcoxon_exact(d, seed=int(cfg["seed"])) if len(d) else {"p": np.nan,
                                                                                      "n_used": 0,
                                                                                      "test_used": "none"}
                    ci = S.walsh_interval(d) if len(d) else {"ci_low": np.nan, "ci_high": np.nan,
                                                             "ci_level_exact": np.nan}
                    resid = regress_out_depth(
                        d,
                        np.log([max(r["n_cells_sender_case"], 1) for r in contributing] or [np.nan]),
                        np.log([max(r["n_cells_receiver_case"], 1) for r in contributing] or [np.nan]))
                    n_up_adj = int(np.nansum(resid > 0))
                    perm = permutation_null_within_sample(float(np.nanmean(d)) if len(d) else np.nan,
                                                          per_sample_candidates,
                                                          int(lr_cfg["n_permutations"]), int(cfg["seed"]))
                    descriptive = bool({snd, rcv} & c3_fail.get(coh, set()))
                    il1b_block = (ligand == "IL1B" and "Myeloids" in c4_flags.get(coh, set()))
                    pair_rows.append({
                        "cohort": coh, "analysis": "3c", "contrast": contrast, "ligand": ligand,
                        "receptor": "+".join(receptor), "sender": snd, "receiver": rcv,
                        "flag": str(spec.get("flag", "")), "n_pairs_contributing": len(contributing),
                        "n_samples_case_both_ge_min": int(sum(
                            1 for p_ in pairs if p_["sample_case"] in pb[snd].index
                            and p_["sample_case"] in pb[rcv].index)),
                        "n_samples_control_both_ge_min": int(sum(
                            1 for p_ in pairs if p_["sample_control"] in pb[snd].index
                            and p_["sample_control"] in pb[rcv].index)),
                        "scorability": scorability_note(
                            len(pairs),
                            int(sum(1 for p_ in pairs if p_["sample_case"] in pb[snd].index
                                    and p_["sample_case"] in pb[rcv].index)),
                            int(sum(1 for p_ in pairs if p_["sample_control"] in pb[snd].index
                                    and p_["sample_control"] in pb[rcv].index)),
                            len(contributing), min_cells),
                        "n_pairs_declared": len(pairs), "n_pairs_score_up_in_tumour": n_up,
                        "n_pairs_score_up_after_depth_adjustment": n_up_adj,
                        "effect_hl": S.hodges_lehmann(d) if len(d) else np.nan,
                        "ci_low": ci["ci_low"], "ci_high": ci["ci_high"],
                        "ci_level_exact": ci["ci_level_exact"], "p_exact_nominal": test["p"],
                        "n_used": test["n_used"], "test_used": test["test_used"],
                        # round 2, A1 / deviation A3-13: the null drew score LEVELS while the statistic is a
                        # tumour-minus-normal DIFFERENCE, so the p is not valid and is blanked (column kept)
                        "p_permutation_nominal": np.nan, "permutation_B": perm["B"],
                        "mean_score_diff": float(np.nanmean(d)) if len(d) else np.nan,
                        "mean_residual_after_depth_adjustment": float(np.nanmean(resid)) if len(d) else np.nan,
                        "descriptive_only_c3": descriptive,
                        "inconclusive_c4_myeloid_il1b": bool(il1b_block),
                        "interpretation_rule": "expression co-occurrence, explicitly NOT signalling "
                                               "(plan §7.6 3c)",
                        "notes": "; ".join(x for x in [
                            PERMUTATION_P_BLANKED_NOTE,
                            f"no sample has both pseudobulks with >= {min_cells} cells in the same sample "
                            f"(plan §7.6 3c), so this row carries no statistic"
                            if not contributing else "",
                            "rows involving a population that failed C3 are descriptive (plan §7.0 C3)"
                            if descriptive else "",
                            "IL1B-IL1R1 is read only with the myeloid C4 score and is inconclusive while "
                            "c4_flag is TRUE in Myeloids" if il1b_block else "",
                            "obligate complex: receiver score = minimum over chains, scored only where all "
                            "chains are detected" if len(receptor) > 1 else "",
                            "ITGB1 is near-ubiquitous: read with its detection fraction"
                            if "ITGB1" in receptor else "",
                            "TGFB1 is secreted latent and activated post-translationally: the TGFB_RESPONSE "
                            "annex score in the receiver is reported beside the ligand-transcript score"
                            if ligand == "TGFB1" else "",
                            "CXCL12 marks specific fibroblast populations rather than the contractile state: "
                            "both the Myofibroblasts and the pooled Stromal 1/2/3 sender rows are reported"
                            if ligand == "CXCL12" else ""] if x)})
                    log.info("3c %s %s->%s %s-%s: %d/%d pairs contribute, up in %d, nominal p %.4g, "
                             "permutation p not reported (A3-13)%s", coh, snd, rcv, ligand, "+".join(receptor),
                             len(contributing), len(pairs), n_up, test["p"],
                             " [descriptive: C3]" if descriptive else "")

    per_sample = pd.DataFrame(per_sample_rows)
    pairs_df = pd.DataFrame(pair_rows)
    if pairs_df.empty:
        log.error("3c produced no row: no eligible pseudobulk pair")
        return 1
    # BH within Aim 3's own analysis, reported never decisive (plan §7.3 item 3)
    pairs_df["q_BH_within_3c_exploratory"] = S.bh_fdr(pairs_df["p_exact_nominal"].tolist(),
                                                      m_fixed=len(pairs_df))
    write_aim3_table(per_sample, "3c_per_pair_sample", cfg, log)
    write_aim3_table(pairs_df, "3c_pairs", cfg, log)

    # ledger: the plan's support rule, evaluated per (ligand, receptor, sender, receiver) across cohorts
    rule = cfg["aim3"]["aim3c_support_rule"]
    bits, outcomes = [], []
    scorable = {}                     # (ligand, receptor, sender, receiver) -> contributing SMC pairs
    for key, grp in pairs_df.groupby(["ligand", "receptor", "sender", "receiver"], sort=True):
        smc_g = grp[grp.cohort == cohort]
        if not smc_g.empty:
            scorable[key] = int(smc_g.iloc[0]["n_pairs_contributing"])
        smc = grp[grp.cohort == cohort]
        kul = grp[grp.cohort == val_cohort]
        if smc.empty:
            continue
        r = smc.iloc[0]
        if bool(r["descriptive_only_c3"]) or bool(r["inconclusive_c4_myeloid_il1b"]):
            outcomes.append("inconclusive")
            bits.append(f"{key[0]}-{key[1]} {key[2]}->{key[3]}: descriptive only (control caveat)")
            continue
        v, why = support_3c(int(r["n_pairs_score_up_in_tumour"]), int(r["n_pairs_contributing"]),
                            int(kul.iloc[0]["n_pairs_score_up_in_tumour"]) if not kul.empty else 0,
                            int(kul.iloc[0]["n_pairs_contributing"]) if not kul.empty else 0,
                            bool(float(r["mean_residual_after_depth_adjustment"]) > 0),
                            float(r["p_permutation_nominal"]), rule)
        outcomes.append(v)
        bits.append(f"{key[0]}-{key[1]} {key[2]}->{key[3]}: {v} ({why})")
    verdict = ("support" if "support" in outcomes
               else "contradict" if outcomes and all(o == "contradict" for o in outcomes)
               else "inconclusive" if outcomes else "not run")
    append_ledger([{
        "analysis": "3c",
        "hypothesis": "Among myofibroblasts, SPP1+ myeloid cells and regulatory T cells, one or more of the "
                      "eight frozen ligand-receptor pairs shows higher expression CO-OCCURRENCE in tumour "
                      "than in matched normal tissue (open question 2)",
        "prior_art_bib_key": "qi2022fap; bill2023cxcl9spp1", "verdict": verdict,
        "criterion_and_what_was_shown": (
            f"Criterion (plan §7.6 3c): support needs the score up in "
            f"{int(rule['smc_min_pairs_up'])} of 10 SMC pairs AND "
            f"{int(rule['kul3_core_min_pairs_up'])} of 5 KUL3 core pairs, surviving the depth "
            f"adjustment and the permutation null (the permutation null as implemented drew score levels "
            f"while the statistic is a tumour-minus-normal difference, so its p is not valid and is not "
            f"reported - deviation A3-13; no row reaches the pair counts, so no outcome depends on it). "
            f"Scorable SMC pairs per row (a pair contributes only "
            f"where BOTH populations reach the >= {min_cells}-cell pseudobulk minimum in the same sample, "
            f"in both members): "
            + "; ".join(f"{k[0]}-{k[1]} {k[2]}->{k[3]}: {n}"
                        for k, n in list(scorable.items())[:12])
            + (f" (first 12 of {len(scorable)} rows; the per-row `scorability` column of "
               f"{prefix}3c_pairs.tsv carries all of them)" if len(scorable) > 12 else "")
            + f". Scorable KUL3 core pairs per row: at most "
              f"{int(pairs_df[pairs_df.cohort == val_cohort].n_pairs_contributing.max()) if (pairs_df.cohort == val_cohort).any() else 0}"
            + ". " + NOT_EVALUABLE_PAIRED),
        "effect_with_interval": "; ".join(bits[:12]) or "no pair could be scored",
        # round 2, A5: the scorable-pair range of the SMC rows (the KUL3 range is in the criterion text)
        "n_patients": (f"{int(pairs_df[pairs_df.cohort == cohort].n_pairs_contributing.min())}-"
                       f"{int(pairs_df[pairs_df.cohort == cohort].n_pairs_contributing.max())} scorable pairs "
                       f"per row"),
        "consistency_in_kul3": f"KUL3 core pairs required by the plan: "
                               f"{int(rule['kul3_core_min_pairs_up'])} of 5 (see the cohort column)",
        "what_would_falsify_it": "a score driven by one population's abundance alone (the direction "
                                 "disappears after regressing out log cells in sender and receiver), or a "
                                 "score present where the two populations do not co-occur",
        "main_alternative_explanations": "ambient RNA (especially SPP1 from malignant epithelium); "
                                         "pseudobulk depth (a minimum of two expression values tracks "
                                         "depth); transcript is not protein and not active ligand (TGFB1 is "
                                         "secreted latent; RARRES2 needs proteolytic activation); "
                                         "dissociation-induced IL1B; ITGB1 is near-ubiquitous; the labels "
                                         "are inherited, so population identity is annotation-circular",
        "required_validation_experiment": "spatial or imaging proximity of the two populations plus "
                                          "co-culture with SPP1 or TGF-beta blockade",
        "control_caveats": control_caveats(cohort, senders)
                           + "; dissociated data carry no spatial information: this is co-occurrence, not "
                             "signalling; the DC -> Treg route (CCL17/CCL22-CCR4) is not testable with this "
                             "taxonomy and its absence is a gap, not a negative result",
        "source_tables": f"{prefix}3c_pairs.tsv; {prefix}3c_per_pair_sample.tsv"}], cfg, log)

    append_decisions(3, Path(__file__).name, [
        {"finding": "the z-score scope for the sender and receiver expression",
         "options": "z across all pseudobulks of the contrast | z within each population's pseudobulks",
         "choice": "per population, across that population's eligible pseudobulks in the contrast",
         "reason": "the plan says 'the z-scored expression IN THE SENDER / IN THE RECEIVER'; amendment 2 "
                   "scopes z to the pseudobulks entering the comparison (A3-4)",
         "plan_section": "§7.1, §7.6 3c"},
        {"finding": "'detected' for the obligate complexes",
         "options": "non-zero CP10K | >= 1 raw UMI in that pseudobulk",
         "choice": ">= 1 raw UMI, the same definition the frozen config uses for FAP in the R11 gate",
         "reason": "config: ligand_receptor.require_all_chains_detected names no threshold (A3-5)",
         "plan_section": "§7.6 3c, §7.2 R11 gate"},
        {"finding": "the permutation null shuffles population labels within sample",
         "options": "shuffle patients | shuffle the sender/receiver population labels within sample",
         "choice": "within each sample, the (sender, receiver) assignment is drawn from the scorable "
                   "population pairs of that sample; p = (b + 1)/(B + 1) on the mean score",
         "reason": "config: ligand_receptor.permutation_null = shuffle_population_labels_within_sample",
         "plan_section": "§7.6 3c"},
        {"finding": "the implemented permutation null is on the wrong scale (stats-audit round 2, A1)",
         "options": "report the p | blank it | build a null on case-minus-control differences",
         "choice": "p_permutation_nominal is set to NA in every row with a note, removed from the ledger text "
                   "and from the aim-3.md table; the column is kept so no table changes shape; a valid null "
                   "would draw case-minus-control differences of the alternative population pairs within "
                   "patient, which would be a new post-data analysis and is not run",
         "reason": "the null drew score levels per sample:role while the statistic is the mean tumour-minus-"
                   "normal difference; no ledger outcome depends on it (every row fails the pair counts)",
         "plan_section": "§7.6 3c; docs/deviations-proposed-aim3.md A3-13"},
    ])
    log.info("32_aim3c_lr_cooccurrence finished (%s mode)", mode["mode"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
