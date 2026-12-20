"""The scorecard contract: the exact column list of `docs/study-plan.md` §10 plus the Aim-2 columns,
and small helpers shared by scripts 18 (SMC verdicts) and 28 (KUL3 consistency labels).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

# plan §10 "Tables" - the headline table's columns, in order
SCORECARD_COLUMNS = [
    "target_id", "cohort", "contrast", "population", "parent_compartment", "n_pairs_total", "n_pairs_used",
    "n_pairs_zero_both", "n_pairs_zero_one", "n_concordant_pairs", "effect_measure", "effect", "ci_low",
    "ci_high", "ci_level_exact", "loo_min", "loo_max", "effect_weighted", "effect_count_model",
    "ci_low_count", "ci_high_count", "count_model_used", "p_family", "p_family_source", "p_exact",
    "p_min_attainable", "bh_threshold_rank1", "q_BH", "family", "n_complete_pairs", "set_rule_met",
    "stress_adjusted_set_rule_met", "c4_flag", "r11_gate_passed", "unknown_pct_tumour", "unknown_pct_normal",
    "annotation_completeness_flag", "parent_cells_min", "parent_cells_median", "logit_se_max",
    "confidence_from_targets_doc", "verdict", "verdict_rule_id", "gating_controls_passed", "traps_connected",
    "notes",
]

# Aim-2 adds the consistency columns (plan §7.5); KUL3 rows carry no q and no verdict vocabulary
AIM2_EXTRA_COLUMNS = ["consistency_label", "consistency_rule_id", "smc_effect", "smc_ci_low", "smc_ci_high",
                      "smc_verdict", "consistency_notes"]


def empty_row(**kwargs) -> dict:
    row = {c: np.nan for c in SCORECARD_COLUMNS}
    row.update({"notes": "", "gating_controls_passed": "", "verdict": "", "verdict_rule_id": ""})
    row.update(kwargs)
    return row


def finalise(rows: list[dict], extra_columns: list[str] | None = None) -> pd.DataFrame:
    cols = SCORECARD_COLUMNS + list(extra_columns or [])
    df = pd.DataFrame(rows)
    for c in cols:
        if c not in df.columns:
            df[c] = np.nan
    extra = [c for c in df.columns if c not in cols]
    return df[cols + extra]


def controls_string(status: pd.DataFrame, scopes: list[str], extra: dict | None = None) -> str:
    """Compact `C2=pass;C5=pass;...` string for the named scopes, for the scorecard column."""
    bits = []
    for r in status.itertuples():
        if str(r.scope) in scopes or str(r.scope) == "ALL":
            passes = str(r.passes).lower() in ("true", "1")
            flag = str(getattr(r, "flag", "")).lower() in ("true", "1")
            bits.append(f"{r.control}[{r.scope}]=" + ("flag" if flag else ("pass" if passes else "FAIL")))
    for k, v in (extra or {}).items():
        bits.append(f"{k}=" + ("pass" if v else "FAIL"))
    return ";".join(bits)


# --------------------------------------------------------------------------------------
# fail-closed control status (amendment 2, M-3)
# --------------------------------------------------------------------------------------

TARGET_COMPARTMENTS = ["Stromal cells", "Myeloids", "T cells"]
TARGET_POPULATIONS = ["Myofibroblasts", "SPP1+", "Regulatory T cells"]
C5_POPULATIONS = ["Myofibroblasts", "SPP1+", "Regulatory T cells", "CD8+ T cells"]
C5_NOT_APPLICABLE = {"R3": "all Stromal cells (compartment-level target)",
                     "R5b": "all Myeloids (compartment-level target)"}


def _bool(v) -> bool:
    return str(v).strip().lower() in ("true", "1", "yes")


class ControlState:
    """Gating-control results with FAIL-CLOSED lookups: a required control row or file that is missing
    makes the scorecard exit non-zero before any verdict (amendment 2, M-3)."""

    def __init__(self, status: pd.DataFrame, c8: pd.DataFrame | None, cohort: str, require_c6: bool,
                 c6_pass: bool | None = None):
        if status is None or status.empty or not {"control", "scope", "passes"}.issubset(status.columns):
            raise SystemExit(f"CONTROLS: control status table for {cohort} missing or malformed")
        self.status = status
        self.cohort = cohort
        self._idx = {(str(r.control), str(r.scope)): r for r in status.itertuples()}
        missing = [("C2", c) for c in TARGET_COMPARTMENTS if ("C2", c) not in self._idx]
        missing += [("C3", p) for p in TARGET_POPULATIONS if ("C3", p) not in self._idx]
        missing += [("C5", p) for p in C5_POPULATIONS if ("C5", p) not in self._idx]
        if require_c6 and not any(k[0] == "C6" for k in self._idx):
            missing.append(("C6", "any"))
        if missing:
            raise SystemExit(f"CONTROLS: required control rows missing for {cohort}: {missing}; "
                             "re-run the controls script - no verdict is written on a missing control")
        if c8 is None or c8.empty or "c8_pass" not in c8.columns:
            raise SystemExit("CONTROLS: results/tables/c8_summary.tsv (column c8_pass) missing; C8 is required")
        self.c8_pass = _bool(c8["c8_pass"].iloc[0])
        # C6 is decided ONLY by the mode logic of `aim.analysis_mode` (amendment 3): either the frozen rule
        # passed (pre-registered mode) or the post-data rule permits a labelled deviation analysis. A frozen
        # failure is never read from the table as a pass.
        if require_c6:
            if c6_pass is None:
                raise SystemExit("CONTROLS: C6 state must be supplied by the analysis-mode logic "
                                 "(aim.analysis_mode); it is never inferred from the status table")
            self.c6_pass = bool(c6_pass)
        else:
            self.c6_pass = True

    def passes(self, control: str, scope: str) -> bool:
        key = (control, scope)
        if key not in self._idx:
            raise SystemExit(f"CONTROLS: control {control} has no row for {scope!r} in {self.cohort}")
        return _bool(self._idx[key].passes)

    def flag(self, control: str, scope: str) -> bool:
        r = self._idx.get((control, scope))
        return bool(r is not None and _bool(getattr(r, "flag", False)))

    def c5_for_target(self, target_id: str, population: str) -> bool:
        if target_id in C5_NOT_APPLICABLE:
            return True
        return self.passes("C5", population)


# --------------------------------------------------------------------------------------
# family p (plan §7.3) - pure, unit-tested
# --------------------------------------------------------------------------------------

def family_p_composition(p_exact, n_used: int, testable: bool, cfg: dict) -> tuple[float, bool]:
    """(family p, tested). Plan §6: n_used < `inclusion.usable_pairs_reported_min_smc` (7) is reported
    WITHOUT a test, so it enters BH with p = 1 like every untested target (§7.3; amendment 2, M-2); a
    non-finite p also enters with p = 1."""
    untested = float(cfg["stats"]["families"]["untested_p"])
    floor = int(cfg["inclusion"]["usable_pairs_reported_min_smc"])
    try:
        p = float(p_exact)
    except (TypeError, ValueError):
        p = float("nan")
    if not testable or int(n_used) < floor or not np.isfinite(p):
        return untested, False
    return p, True


def family_p_correlation(p_perm, gate_failed: bool, cfg: dict) -> float:
    """R11 gate failure or a non-finite permutation p (n < 4) -> p = 1 (§7.3; amendment 2, m-8)."""
    untested = float(cfg["stats"]["families"]["untested_p"])
    try:
        p = float(p_perm)
    except (TypeError, ValueError):
        return untested
    if gate_failed or not np.isfinite(p):
        return untested
    return p


def r12_summary(labels: dict) -> tuple[int, str]:
    """R12 (plan §7.5, amendment 2 D18 / m-4): k of 3 of R1/R4/R7 whose primary-contrast label is
    'directionally consistent', with the three labels listed. No label of its own."""
    k = sum(1 for t in ("R1", "R4", "R7") if labels.get(t) == "directionally consistent")
    listed = "; ".join(f"{t}: {labels.get(t, 'absent')}" for t in ("R1", "R4", "R7"))
    return k, f"{k} of 3 directionally consistent (primary contrast) - {listed}"


def kul3_thresholds_met(n_pairs: int, contrast_role: str, cfg: dict) -> bool:
    """KUL3 consistency label requires ALL eligible pairs: 5 core / 6 border
    (`config: reporting.kul3_consistency_requires_all_pairs`; amendment 2 D10 / m-3)."""
    need = cfg["reporting"]["kul3_consistency_requires_all_pairs"]
    key = "core" if contrast_role == "primary" else "border"
    return int(n_pairs) >= int(need[key])


# --------------------------------------------------------------------------------------
# amendment-3 labelling of the scorecards (post-data deviation analysis)
# --------------------------------------------------------------------------------------

RULE_ID_COLUMNS = ["verdict_rule_id", "consistency_rule_id"]
DEVIATION_COLUMNS = ["deviation", "verdict_preregistered", "verdict_status"]


def label_scorecard(df: pd.DataFrame, info: dict) -> pd.DataFrame:
    """Stamp a scorecard with the analysis-mode labels (plan §7.0 C6 amendment 3).

    In deviation mode: every non-empty `verdict_rule_id` / `consistency_rule_id` gets the configured suffix
    (once), and the columns `deviation`, `verdict_preregistered` ("not issued (C6 STOP)") and
    `verdict_status` ("deviation analysis (A3)") are added beside the deviation verdict / label. In
    pre-registered mode only `verdict_status` is set, and nothing is suffixed.
    """
    out = df.copy()
    suffix = str(info.get("suffix", ""))
    if suffix:
        for col in RULE_ID_COLUMNS:
            if col in out.columns:
                out[col] = [v if (not isinstance(v, str) or v.strip() == "" or v.endswith(suffix))
                            else v + suffix for v in out[col]]
    out["deviation"] = str(info.get("deviation_label", ""))
    out["verdict_preregistered"] = str(info.get("verdict_preregistered", ""))
    out["verdict_status"] = str(info.get("verdict_status", ""))
    return out


# --------------------------------------------------------------------------------------
# audit round 1, Major 1: the deviation verdicts never sit under an unqualified column name,
# and the plan's pre-registered deliverable holds only the pre-registered outcome.
# --------------------------------------------------------------------------------------

# base name -> name used in the deviation-analysis outputs
VERDICT_COLUMN_RENAMES = {"verdict": "verdict_deviation_A3",
                          "consistency_label": "consistency_label_deviation_A3",
                          "smc_verdict": "smc_verdict_deviation_A3"}


def rename_deviation_verdicts(df: pd.DataFrame, info: dict) -> pd.DataFrame:
    """Rename the verdict / consistency columns of a deviation-analysis scorecard (round 1, Major 1(b)).

    `scorecard_SMC.tsv`, `scorecard_KUL3.tsv` and `deviation_A3_scorecard.tsv` carry deviation verdicts;
    under the unqualified names `verdict` / `consistency_label` / `smc_verdict` a reader or a tool takes
    them for the pre-registered outcome. In pre-registered mode nothing is renamed.
    """
    if not bool(info.get("deviation", False)):
        return df.copy()
    ren = {k: v for k, v in VERDICT_COLUMN_RENAMES.items() if k in df.columns}
    return df.rename(columns=ren)


def preregistered_scorecard(df: pd.DataFrame, info: dict) -> pd.DataFrame:
    """The plan's named deliverable (`reproduction_scorecard.tsv`) in deviation mode (round 1, Major 1(a)).

    Every verdict / consistency / SMC-verdict cell holds ONLY the pre-registered outcome
    ("not issued (C6 STOP)") and every rule id is blanked: no rule fired pre-registration. The deviation
    verdicts live in `deviation_A3_scorecard.tsv` and the per-cohort scorecards, under
    `*_deviation_A3` names. In pre-registered mode the frame is returned unchanged.
    """
    if not bool(info.get("deviation", False)):
        return df.copy()
    out = df.copy()
    pre = str(info.get("verdict_preregistered", "not issued (C6 STOP)"))
    for col in list(VERDICT_COLUMN_RENAMES) + list(VERDICT_COLUMN_RENAMES.values()):
        if col in out.columns:
            out[col] = pre
    for col in RULE_ID_COLUMNS:
        if col in out.columns:
            out[col] = ""
    pointer = ("pre-registered deliverable: no verdict was issued; the post-data deviation verdicts are in "
               + str(Path(str(info.get("scorecard_file", "results/tables/deviation_A3_scorecard.tsv"))).name)
               + " under the columns verdict_deviation_A3 / consistency_label_deviation_A3")
    for col in ("notes", "consistency_notes"):
        if col in out.columns:
            out[col] = [pointer if (not isinstance(v, str) or not v.strip()) else f"{v}; {pointer}"
                        for v in out[col]]
    return out


def canonical_verdict_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Map `*_deviation_A3` verdict columns of a scorecard file back to their base names, for the scripts
    that read a scorecard they did not write (28 reads the SMC scorecard; 19 and 29 render the summaries).
    """
    ren = {v: k for k, v in VERDICT_COLUMN_RENAMES.items() if v in df.columns and k not in df.columns}
    return df.rename(columns=ren) if ren else df
