"""Aim 3a: patient-level three-way association across the SMC tumours (plan §7.6 3a).

Pure functions: partial Spearman by rank residuals, bootstrap CI, leave-one-patient-out range. One value
per tumour (patient) everywhere; cells are never the unit.
"""
from __future__ import annotations

import numpy as np
import scipy.stats as sstats


def _ranks(a: np.ndarray) -> np.ndarray:
    return sstats.rankdata(np.asarray(a, float))


def _varies(v: np.ndarray, rel_tol: float = 1e-10) -> bool:
    """True if a covariate actually varies across the patients (a numerically constant column adjusts for
    nothing and would make the rank design singular; A3-7)."""
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) < 2:
        return False
    scale = max(1.0, float(np.max(np.abs(v))))
    return bool(float(np.std(v)) > rel_tol * scale)


def partial_spearman(x, y, covariates: list, ddof_guard: int = 2) -> float:
    """Partial Spearman rho of x and y given the covariates.

    Implemented as the Pearson correlation of the residuals of rank(x) and rank(y) after least-squares
    regression on the ranked covariates (the standard rank-residual construction; recorded in
    docs/deviations-proposed-aim3.md A3-2 because the plan names "partial Spearman" without an estimator).
    A covariate that is CONSTANT across the patients adjusts for nothing and is dropped (otherwise it would
    make the design rank-deficient and the whole partial unavailable; A3-7). Returns NaN when there are too
    few observations for the adjustment or the design is still rank-deficient.
    """
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    covs = [np.asarray(c, float) for c in covariates]
    ok = np.isfinite(x) & np.isfinite(y)
    for c in covs:
        ok &= np.isfinite(c)
    if ok.sum() < len(covs) + ddof_guard + 2:
        return float("nan")
    rx, ry = _ranks(x[ok]), _ranks(y[ok])
    used = [c for c in covs if _varies(c[ok])]              # constant covariates adjust for nothing (A3-7)
    if len(used) == 0:
        return float(np.corrcoef(rx, ry)[0, 1])
    design = np.column_stack([np.ones(ok.sum())] + [_ranks(c[ok]) for c in used])
    if np.linalg.matrix_rank(design) < design.shape[1]:
        return float("nan")
    beta_x, *_ = np.linalg.lstsq(design, rx, rcond=None)
    beta_y, *_ = np.linalg.lstsq(design, ry, rcond=None)
    ex = rx - design @ beta_x
    ey = ry - design @ beta_y
    if np.std(ex) == 0 or np.std(ey) == 0:
        return float("nan")
    return float(np.corrcoef(ex, ey)[0, 1])


def n_informative_covariates(covariates: list, mask=None) -> int:
    """How many of the adjustment covariates actually vary across the patients (reported per 3a row)."""
    out = 0
    for c in covariates:
        v = np.asarray(c, float)
        v = v[np.isfinite(v)] if mask is None else v[mask]
        if _varies(v):
            out += 1
    return out


def bootstrap_ci(stat_fn, n: int, n_resamples: int, seed: int, alpha: float = 0.05) -> dict:
    """Percentile bootstrap interval of any patient-level statistic (resampling patients).

    Percentile, not BCa: the plan demotes BCa to a never-deciding sensitivity row for the confirmatory
    estimand, and 3a's criterion only asks whether the interval excludes 0 (plan §7.6 3a).
    """
    rng = np.random.default_rng(int(seed))
    vals = []
    for _ in range(int(n_resamples)):
        idx = rng.integers(0, n, size=n)
        v = stat_fn(idx)
        if v is not None and np.isfinite(v):
            vals.append(float(v))
    if len(vals) < 100:
        return {"ci_low": float("nan"), "ci_high": float("nan"), "n_effective_resamples": len(vals)}
    return {"ci_low": float(np.quantile(vals, alpha / 2)), "ci_high": float(np.quantile(vals, 1 - alpha / 2)),
            "n_effective_resamples": len(vals)}


def leave_one_out_range(stat_fn, n: int) -> dict:
    """Range of a statistic over the n refits that each drop one patient (plan §7.6 3a)."""
    vals = []
    for i in range(n):
        keep = np.array([j for j in range(n) if j != i])
        v = stat_fn(keep)
        if v is not None and np.isfinite(v):
            vals.append(float(v))
    if not vals:
        return {"loo_min": float("nan"), "loo_max": float("nan"), "loo_sign_stable": False, "n_refits": 0}
    lo, hi = float(min(vals)), float(max(vals))
    return {"loo_min": lo, "loo_max": hi, "loo_sign_stable": bool(lo > 0 or hi < 0), "n_refits": len(vals)}


def support_3a(rows: list[dict], kul3_signs: dict) -> tuple[str, str]:
    """The plan's exploratory support criterion for 3a (plan §7.6 3a, audit M-10).

    Exploratory in every output: no multiplicity correction can change that (plan §7.6 3a).

    Support iff, for ALL THREE pairs: the partial rho (adjusted for the third variable and the four
    covariates) is positive, its bootstrap CI excludes 0, and the leave-one-patient-out range stays on one
    side of 0 - AND the sign in the KUL3 core samples is the same. Otherwise *inconclusive*; it *contradicts*
    if a sign flips when a single patient is dropped or the association vanishes after adjustment, i.e. if
    the unadjusted rho was positive with a CI excluding 0 and the adjusted one is not.
    The outcome is a hypothesis-ledger label, never a decision about the paper.
    Returns (verdict, reason).
    """
    if not rows:
        return "inconclusive", "no pair could be evaluated"
    all_support, contradicts = True, []
    for r in rows:
        pos = float(r.get("partial_rho_adjusted", float("nan"))) > 0
        ci_ok = (np.isfinite(r.get("partial_ci_low", float("nan")))
                 and (float(r["partial_ci_low"]) > 0 or float(r["partial_ci_high"]) < 0))
        loo_ok = bool(r.get("partial_loo_sign_stable", False))
        kul_ok = kul3_signs.get(r["pair"], 0) > 0
        if not (pos and ci_ok and loo_ok and kul_ok):
            all_support = False
        unadj_pos_ci = (float(r.get("rho_unadjusted", float("nan"))) > 0
                        and np.isfinite(r.get("rho_ci_low", float("nan")))
                        and float(r["rho_ci_low"]) > 0)
        def _g(key):          # tolerate a row that carries only the decision fields
            v = r.get(key, float("nan"))
            try:
                return float(v)
            except (TypeError, ValueError):
                return float("nan")

        loo_txt = (f"leave-one-out {_g('partial_loo_min'):.2f} to {_g('partial_loo_max'):.2f}"
                   if np.isfinite(_g("partial_loo_min")) else "leave-one-out range not recorded")
        if unadj_pos_ci and not (pos and ci_ok):
            # implemented reading of "vanishes after adjustment" (deviation A3-13b): the unadjusted interval
            # excludes 0 and the adjusted one does not. Round 2 (A3): that is ATTENUATION, so the text says
            # so with the numbers; the rule itself is unchanged.
            k = r.get("n_covariates_informative")
            n = r.get("n_used")
            df_txt = (f"{int(k)} rank covariates at {int(n) - int(k) - 1} residual df"
                      if k is not None and n is not None else "the rank covariates")
            contradicts.append(
                f"{r['pair']}: partial rho {_g('partial_rho_adjusted'):.2f} (unadjusted "
                f"{_g('rho_unadjusted'):.2f}, {loo_txt}); its bootstrap interval includes 0 after adjustment "
                f"for {df_txt} - attenuated, not vanished (implemented 'vanishes' rule, deviation A3-13b)")
        if not loo_ok and pos:
            contradicts.append(
                f"{r['pair']}: the sign is not stable when one patient is dropped (partial rho "
                f"{_g('partial_rho_adjusted'):.2f}, {loo_txt}) - the plan's leave-one-out instability clause")
    if all_support:
        return "support", ("all three partial rho positive with bootstrap intervals excluding 0, a "
                           "leave-one-out range on one side of 0, and the same sign in KUL3")
    if contradicts:
        return "contradict", "; ".join(sorted(set(contradicts)))
    return "inconclusive", "the plan's three-part support criterion is not met for all three pairs"


def interpretation_3a(rows: list[dict], verdict: str, reason: str) -> str:
    """What the 3a label does and does not show (round-1 follow-up item D(iv)). Pure.

    The plan's wording is literal: *would contradict:* "a sign that flips when any single patient is
    dropped, or an association that vanishes after adjustment". A `contradict` row therefore records that
    the plan's INSTABILITY criterion fired - it is not evidence that the populations do not co-vary. With
    bootstrap intervals this wide, nothing about the absence of an association is shown either way.
    """
    if not rows:
        return "no pair could be evaluated, so neither branch of the plan's criterion applies"
    widths = [(float(r.get("partial_ci_high", float("nan"))) - float(r.get("partial_ci_low", float("nan"))))
              for r in rows]
    widths = [w for w in widths if np.isfinite(w)]
    wide = f"{min(widths):.2f} to {max(widths):.2f}" if widths else "not computable"
    pos = [r["pair"] for r in rows if float(r.get("partial_rho_adjusted", float("nan"))) > 0]
    unstable = [r["pair"] for r in rows if not bool(r.get("partial_loo_sign_stable", False))]
    base = (f"Criterion (plan §7.6 3a): support needs a positive partial rho for ALL THREE pairs, each "
            f"bootstrap interval excluding 0, a leave-one-out range on one side of 0 and the same sign in "
            f"KUL3; contradiction is defined as a sign that flips when any single patient is dropped or an "
            f"association that vanishes after adjustment. Which part fired: {reason}. ")
    shown = (f"What was shown: the partial rho is positive for {len(pos)} of {len(rows)} pairs "
             f"({', '.join(pos) if pos else 'none'}), and the leave-one-out sign is unstable for "
             f"{len(unstable)} of {len(rows)} ({', '.join(unstable) if unstable else 'none'}). ")
    incl0 = [r["pair"] for r in rows
             if np.isfinite(float(r.get("partial_ci_low", float("nan"))))
             and float(r["partial_ci_low"]) <= 0 <= float(r["partial_ci_high"])]
    incl_txt = ("include 0 for every pair" if len(incl0) == len(rows)
                else f"include 0 for {len(incl0)} of {len(rows)} pairs")
    ks = sorted({int(r["n_covariates_informative"]) for r in rows if r.get("n_covariates_informative") is not None})
    ns = sorted({int(r["n_used"]) for r in rows if r.get("n_used") is not None})
    if ks and ns:
        dfs = sorted({n - k - 1 for n in ns for k in ks})
        k_txt = f"{ks[0]}-{ks[-1]}" if len(ks) > 1 else f"{ks[0]}"
        d_txt = f"{dfs[0]}-{dfs[-1]}" if len(dfs) > 1 else f"{dfs[0]}"
        cov_txt = (f"with {ns[0]} usable tumours and {k_txt} covariate columns ({d_txt} residual df)")
    else:
        cov_txt = "with this number of tumours and covariate columns"
    notshown = (f"What was NOT shown: that the three fractions do not co-vary. The bootstrap intervals span "
                f"{wide} in rho units and {incl_txt}, so this row is uninformative about the "
                f"absence of an association; {cov_txt} the partial "
                f"correlation cannot separate a moderate association from none. The label '{verdict}' is the "
                f"plan's instability wording, not a statement that the hypothesis is false.")
    return base + shown + notshown + RHO_SCALE_NOTE


# round 2, A6: why R10 and 3a give two rho values for the same pair on the same tumours
RHO_SCALE_NOTE = (" Note on scale: R10 (Aim 1) computes Spearman rho on the within-compartment FRACTIONS k/N, as "
                  "the plan names them, while 3a uses the continuity-corrected logits logit((k + 0.5)/(N + 1)); "
                  "because N differs between tumours the corrected logit is not a monotone function of k/N "
                  "across samples, so the two rho values for the myofibroblast-Treg pair differ slightly "
                  "(the R10 verdict uses fractions and is unaffected).")
