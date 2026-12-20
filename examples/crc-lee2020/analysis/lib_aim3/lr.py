"""Aim 3c: candidate ligand-receptor co-occurrence on the frozen `LR_FROZEN` list (plan §7.6 3c).

Expression CO-OCCURRENCE, explicitly not signalling: dissociated data carry no spatial information. Pure
functions here; the I/O and the paired comparison live in `analysis/32_aim3c_lr_cooccurrence.py`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def zscore_rows(expr: pd.DataFrame) -> pd.DataFrame:
    """Per-gene z-scores across the given pseudobulks (plan §7.1 scoring rule, scope = the pseudobulks
    entering this comparison). A gene with no variance contributes 0."""
    if expr.empty:
        return expr
    mu = expr.mean(axis=1)
    sd = expr.std(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = expr.sub(mu, axis=0).div(sd.where(sd > 0), axis=0)
    return z.fillna(0.0)


def chain_score(z: pd.DataFrame, group_id: str, chains: list[str], detected: dict) -> float:
    """Receiver (or ligand) score = MINIMUM over the chains, scored only where ALL chains are detected
    (config: ligand_receptor.score = min_of_chains, require_all_chains_detected = true)."""
    vals = []
    for g in chains:
        if g not in z.index or not detected.get((g, group_id), False):
            return float("nan")
        v = float(z.loc[g, group_id]) if group_id in z.columns else float("nan")
        if not np.isfinite(v):
            return float("nan")
        vals.append(v)
    return float(min(vals)) if vals else float("nan")


def pair_score(ligand_z: float, receptor_z: float) -> float:
    """The (sender, receiver) co-occurrence score: the MINIMUM of the two z-scores (plan §7.6 3c)."""
    if not (np.isfinite(ligand_z) and np.isfinite(receptor_z)):
        return float("nan")
    return float(min(ligand_z, receptor_z))


def regress_out_depth(scores: np.ndarray, log_cells_sender: np.ndarray,
                      log_cells_receiver: np.ndarray) -> np.ndarray:
    """Residual score after least-squares removal of log(cells in sender) and log(cells in receiver)
    (config: ligand_receptor.regress_out). Returns NaN where the design is rank-deficient."""
    y = np.asarray(scores, float)
    a = np.asarray(log_cells_sender, float)
    b = np.asarray(log_cells_receiver, float)
    ok = np.isfinite(y) & np.isfinite(a) & np.isfinite(b)
    out = np.full(len(y), np.nan)
    if ok.sum() < 4:
        return out
    design = np.column_stack([np.ones(ok.sum()), a[ok], b[ok]])
    if np.linalg.matrix_rank(design) < design.shape[1]:
        return out
    beta, *_ = np.linalg.lstsq(design, y[ok], rcond=None)
    out[ok] = y[ok] - design @ beta
    return out


def permutation_null_within_sample(observed: float, per_sample_scores: dict, n_permutations: int,
                                   seed: int) -> dict:
    """Permutation null that SHUFFLES the sender/receiver population labels within sample
    (config: ligand_receptor.permutation_null), 10,000 permutations by default.

    `per_sample_scores[sample]` is the list of candidate pair scores obtainable in that sample when the
    population labels are permuted (the observed assignment is one of them). The statistic is the mean over
    samples; p = (b + 1)/(B + 1) with b = #{|null| >= |observed|}, two-sided in magnitude.
    """
    samples = [s for s, v in per_sample_scores.items() if v]
    out = {"p_permutation": float("nan"), "b": None, "B": int(n_permutations),
           "n_samples_in_null": len(samples)}
    if not np.isfinite(observed) or len(samples) < 2:
        return out
    rng = np.random.default_rng(int(seed))
    b = 0
    for _ in range(int(n_permutations)):
        draw = [float(rng.choice(per_sample_scores[s])) for s in samples]
        if abs(float(np.mean(draw))) >= abs(observed) - 1e-12:
            b += 1
    out["b"] = int(b)
    out["p_permutation"] = float((b + 1) / (int(n_permutations) + 1))
    return out


def support_3c(n_up_smc: int, n_pairs_smc: int, n_up_kul3: int, n_pairs_kul3: int, depth_adjusted_up: bool,
               permutation_p: float, rule: dict, alpha: float = 0.05) -> tuple[str, str]:
    """Plan §7.6 3c support rule: a pair whose score rises in tumour in >= smc_min_pairs_up of the SMC pairs
    and >= kul3_core_min_pairs_up of the KUL3 core pairs AND survives the depth adjustment and the
    permutation null. Anything else is inconclusive here; a pair driven by one population's abundance alone
    contradicts (that is decided by the caller from the depth-adjusted direction)."""
    need_smc = int(rule["smc_min_pairs_up"])
    need_kul = int(rule["kul3_core_min_pairs_up"])
    smc_ok = n_up_smc >= need_smc
    kul_ok = n_up_kul3 >= need_kul
    perm_ok = bool(np.isfinite(permutation_p) and permutation_p < alpha)
    if smc_ok and kul_ok and depth_adjusted_up and perm_ok:
        return "support", (f"score up in {n_up_smc}/{n_pairs_smc} SMC pairs and {n_up_kul3}/{n_pairs_kul3} "
                           f"KUL3 core pairs, direction kept after the depth adjustment, permutation "
                           f"p = {permutation_p:.4g}")
    if smc_ok and not depth_adjusted_up:
        return "contradict", ("the direction does not survive regressing out log(cells in sender) and "
                              "log(cells in receiver): compatible with pseudobulk depth or one population's "
                              "abundance alone")
    reasons = []
    if not smc_ok:
        reasons.append(f"SMC pairs up {n_up_smc}/{n_pairs_smc} < {need_smc}")
    if not kul_ok:
        reasons.append(f"KUL3 core pairs up {n_up_kul3}/{n_pairs_kul3} < {need_kul}")
    if not perm_ok:
        reasons.append(f"permutation p = {permutation_p:.4g}" if np.isfinite(permutation_p)
                       else "permutation null not reported (invalid as implemented; deviation A3-13)")
    return "inconclusive", "; ".join(reasons)


def scorability_note(n_declared: int, n_case_both: int, n_control_both: int, n_contributing: int,
                     min_cells: int) -> str:
    """Why a 3c row has the number of pairs it has (round-1 follow-up item D(ii)). Pure.

    A pair of samples contributes only when BOTH populations reach the >= `min_cells` pseudobulk minimum in
    the SAME sample (plan §7.6 3c), in both members of the pair. This sentence prints that chain of counts
    so the reader sees that an empty row is an evaluability outcome, not a measured absence.
    """
    return (f"scorable pairs: {n_contributing} of {n_declared} declared pairs; both populations reach the "
            f">= {int(min_cells)}-cell pseudobulk minimum in the same sample in {n_case_both} case samples "
            f"and {n_control_both} matched-normal samples, and a pair contributes only when both members do. "
            f"A row with no contributing pair carries no statistic: that is an evaluability outcome of the "
            f"cell numbers, not a measured absence of co-occurrence.")


NOT_EVALUABLE_PAIRED = (
    "3c as specified is not evaluable in this paired design with these cell numbers: the plan requires both "
    "populations to reach the pseudobulk minimum in the same sample and in both members of a pair, which "
    "almost no SMC pair achieves for the stromal / myeloid / Treg combinations. An unpaired tumour-only "
    "version of the co-occurrence score is NOT part of the plan's §7.6 3c specification (the plan names a "
    "paired tumour-vs-normal comparison with the §7.2 composition machinery), so it is not run here; adding "
    "it would be a new post-data analysis and would need a plan amendment. The honest statement is that the "
    "hypothesis was not evaluable, not that co-occurrence is absent.")
