"""Regression tests for the code defects of `docs/stats-audit/plan-amendment-2.md` §4 (M-1 ... M-9,
m-1 ... m-11). Synthetic data only; several fixtures are taken from `qc/stats-audit/plan_amend2_code_checks.py`.
One test (or more) per defect; the test name starts with the defect id.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from lib import aim as A  # noqa: E402
from lib import controls_bio as CB  # noqa: E402
from lib import run_correlation as RC  # noqa: E402
from lib import run_expression as RE  # noqa: E402
from lib import scorecard as SC  # noqa: E402
from lib import stats as S  # noqa: E402
from lib import verdicts as V  # noqa: E402
from lib.annotation import population_design_metadata, presence_flags, score_scope_ids  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
USABLE = CFG["stats"]["count_model"]["usable_if"]
COMPS = ["B cells", "Epithelial cells", "Mast cells", "Myeloids", "Stromal cells", "T cells"]


# ================================================================ M-1  C2 rule (log §6 fixture)

def _c2_fixture(monkeypatch, umi):
    groups = pd.DataFrame({"group_id": [f"S1::Cell_type::{c}" for c in COMPS], "sample": "S1",
                           "level": "Cell_type", "parent_cell_type": COMPS, "population": COMPS,
                           "total_umi": 1_000_000.0, "n_cells": 500})

    def fake_loader(cohort, genes, group_ids=None, chunk_rows=4000):
        df = pd.DataFrame(0.0, index=list(genes), columns=list(group_ids))
        for g in genes:
            for c, v in umi.get(g, {}).items():
                df.loc[g, f"S1::Cell_type::{c}"] = float(v)
        return df

    monkeypatch.setattr(CB, "load_pseudobulk_genes", fake_loader)
    tabs, summ = CB.c2_marker_sanity("SYN", CFG, {}, groups)
    return tabs["c2_marker_sanity"], summ["pass_by_compartment"]


LOG6_UMI = {"CD3D": {"T cells": 8000}, "LYZ": {"Myeloids": 50000, "Epithelial cells": 500},
            "COL1A1": {"Myeloids": 30000, "Stromal cells": 20000},
            "EPCAM": {"Epithelial cells": 4000, "T cells": 30, "Stromal cells": 20},
            "MS4A1": {"B cells": 1000, "T cells": 30, "Myeloids": 10, "Epithelial cells": 10,
                      "Stromal cells": 10, "Mast cells": 10},
            "PTPRC": {"T cells": 3000, "B cells": 2500, "Myeloids": 2500, "Mast cells": 2000}}


def test_M1_lenient_swap_only_behind_the_partner(monkeypatch):
    t, passed = _c2_fixture(monkeypatch, LOG6_UMI)
    row = t[(t.compartment == "Stromal cells") & (t.gene == "COL1A1")].iloc[0]
    assert row.marker_rank == 2 and not row.passes          # behind Myeloids, not behind Epithelial
    assert passed["Stromal cells"] is False


def test_M1_should_be_absent_passes_by_the_10fold_clause(monkeypatch):
    t, passed = _c2_fixture(monkeypatch, LOG6_UMI)
    row = t[(t.compartment == "T cells") & (t.gene == "MS4A1")].iloc[0]
    assert row.marker_rank == 2 and row.passes and row.passed_by_10fold_only   # 33-fold below B cells
    assert passed["T cells"] is True


def test_M1_zero_ties_pass_and_rank_is_one_plus_strictly_higher(monkeypatch):
    t, _ = _c2_fixture(monkeypatch, LOG6_UMI)
    row = t[(t.compartment == "Myeloids") & (t.gene == "CD3D")].iloc[0]
    assert row.marker_rank == 2 and row.passes               # zero in Myeloids and four others
    row = t[(t.compartment == "Epithelial cells") & (t.gene == "EPCAM")].iloc[0]
    assert row.marker_rank == 1 and row.passes


def test_M1_swap_with_the_partner_passes_and_missing_decisive_fails():
    cp = pd.DataFrame(0.0, index=["COL1A1", "EPCAM", "CD3D", "LYZ"], columns=COMPS)
    cp.loc["COL1A1", ["Epithelial cells", "Stromal cells"]] = [5.0, 4.0]   # Stromal rank 2 behind Epithelial
    cp.loc["EPCAM", "Epithelial cells"] = 3.0
    cp.loc["CD3D", "T cells"] = 2.0
    cp = cp.drop(index="LYZ")                                               # decisive LYZ absent
    t = CB.c2_evaluate(cp, CFG["controls"])
    assert bool(t[(t.compartment == "Stromal cells") & (t.role == "decisive")].passes.iloc[0])
    assert not bool(t[(t.compartment == "Myeloids") & (t.role == "decisive")].passes.iloc[0])
    # a strict compartment at rank 2 fails even behind a "partner"
    cp2 = cp.copy()
    cp2.loc["CD3D", "B cells"] = 3.0
    t2 = CB.c2_evaluate(cp2, CFG["controls"])
    assert not bool(t2[(t2.compartment == "T cells") & (t2.role == "decisive")].passes.iloc[0])


# ================================================================ M-2  family p below the reporting floor

def test_M2_n_used_below_7_enters_bh_with_p_one():
    p, tested = SC.family_p_composition(2 / 2 ** 6, 6, True, CFG)
    assert p == 1.0 and not tested
    p, tested = SC.family_p_composition(0.0156, 7, True, CFG)
    assert p == pytest.approx(0.0156) and tested
    assert SC.family_p_composition(0.01, 10, False, CFG) == (1.0, False)


def test_M2_log3_case_r1_q_stays_above_005():
    fam = ["R1", "R3", "R4", "R5b", "R7", "R9", "R10", "R11"]
    others = {"R1": 0.04, "R3": 0.04, "R5b": 0.04, "R7": 0.04, "R9": 0.04, "R10": 0.04, "R11": 1.0}
    p_r4, _ = SC.family_p_composition(2 / 2 ** 6, 6, True, CFG)
    q = S.bh_fdr([p_r4 if t == "R4" else others[t] for t in fam], m_fixed=8)
    assert q[0] == pytest.approx(0.0533, abs=1e-4) and q[0] >= 0.05


# ================================================================ M-3  fail-closed controls

def _status_frame(drop=None):
    rows = [("C2", c, True) for c in SC.TARGET_COMPARTMENTS]
    rows += [("C3", p, True) for p in SC.TARGET_POPULATIONS]
    rows += [("C5", p, True) for p in SC.C5_POPULATIONS]
    rows += [("C6", "Epithelial cells", True), ("C4", "T cells", False)]
    df = pd.DataFrame(rows, columns=["control", "scope", "passes"])
    df["flag"] = False
    if drop:
        df = df[~((df.control == drop[0]) & (df.scope == drop[1]))]
    return df


C8_OK = pd.DataFrame([{"c8_pass": True}])


def test_M3_complete_status_is_accepted_and_c5_not_applicable_list():
    # c6_pass comes from the analysis-mode logic (amendment 3); the table is never read for it
    st = SC.ControlState(_status_frame(), C8_OK, "SMC", require_c6=True, c6_pass=True)
    assert st.passes("C2", "T cells") and st.c8_pass and st.c6_pass
    assert st.c5_for_target("R3", "Stromal cells") and st.c5_for_target("R5b", "Myeloids")


@pytest.mark.parametrize("drop", [("C2", "Myeloids"), ("C3", "SPP1+"), ("C5", "CD8+ T cells"),
                                  ("C6", "Epithelial cells")])
def test_M3_missing_required_control_row_exits(drop):
    with pytest.raises(SystemExit):
        SC.ControlState(_status_frame(drop), C8_OK, "SMC", require_c6=True, c6_pass=True)


def test_M3_missing_c8_exits_and_c6_optional_in_kul3():
    with pytest.raises(SystemExit):
        SC.ControlState(_status_frame(), None, "SMC", require_c6=True, c6_pass=True)
    with pytest.raises(SystemExit):
        SC.ControlState(_status_frame(), pd.DataFrame([{"x": 1}]), "SMC", require_c6=True, c6_pass=True)
    st = SC.ControlState(_status_frame(("C6", "Epithelial cells")), C8_OK, "KUL3", require_c6=False)
    assert st.c6_pass
    with pytest.raises(SystemExit):
        st.passes("C2", "B cells")                      # an unknown scope is never a silent pass


# ================================================================ M-4  sibling set (D13)

def _subtype_groups():
    rows = []
    for sample in ("S1", "S2"):
        for pop, n in (("SPP1+", 40), ("SPP1+A", 30), ("Pro-inflammatory", 50), ("cDC", 12), ("Unknown", 80)):
            rows.append({"group_id": f"{sample}::Cell_subtype::{pop}", "sample": sample, "level": "Cell_subtype",
                         "parent_cell_type": "Myeloids", "population": pop, "n_cells": n, "total_umi": 1e5})
    return pd.DataFrame(rows)


def test_M4_siblings_drop_excluded_own_small_and_ineligible():
    g = _subtype_groups()
    sib = CB.sibling_groups(g, CFG, "SPP1+", "Myeloids", {"S1"}, 20)
    assert set(sib.population) == {"Pro-inflammatory"}     # no Unknown, no SPP1+A, no 12-cell cDC
    assert set(sib["sample"]) == {"S1"}                     # S2 is not an eligible (>= 200 cells) sample


# ================================================================ M-5  z-scope = the compared pseudobulks

def test_M5_eligible_pairs_and_within_sample_scope():
    sheet = pd.DataFrame([
        {"cohort": "T", "patient": "P1", "sample": "P1-T", "class": "Tumor", "matched_pair_id": "P1",
         "border_pair_id": "NA", "passes_min200": True},
        {"cohort": "T", "patient": "P1", "sample": "P1-N", "class": "Normal", "matched_pair_id": "P1",
         "border_pair_id": "NA", "passes_min200": True},
        {"cohort": "T", "patient": "P2", "sample": "P2-T", "class": "Tumor", "matched_pair_id": "P2",
         "border_pair_id": "NA", "passes_min200": True},
        {"cohort": "T", "patient": "P2", "sample": "P2-N", "class": "Normal", "matched_pair_id": "P2",
         "border_pair_id": "NA", "passes_min200": True},
        {"cohort": "T", "patient": "P3", "sample": "P3-T", "class": "Tumor", "matched_pair_id": "NA",
         "border_pair_id": "NA", "passes_min200": True}])
    g = pd.DataFrame([{"group_id": f"{s}::Cell_type::Epithelial cells", "sample": s, "level": "Cell_type",
                       "population": "Epithelial cells", "parent_cell_type": "Epithelial cells", "n_cells": n}
                      for s, n in (("P1-T", 100), ("P1-N", 50), ("P2-T", 100), ("P2-N", 10), ("P3-T", 300))])
    pairs = CB.eligible_pairs_for(g, sheet, "T", "tumour_vs_normal", "Cell_type", "Epithelial cells", 20)
    assert [p["patient"] for p in pairs] == ["P1"]          # P2-N has 10 cells; P3 is tumour-only
    pop = pd.DataFrame({"group_id": ["a1", "a2", "a3"], "n_cells": [30, 5, 30]}, index=["S1", "S2", "S9"])
    cmp_ = pd.DataFrame({"group_id": ["b1", "b2", "b3"], "n_cells": [40, 40, 40]}, index=["S1", "S2", "S9"])
    assert score_scope_ids(pop, cmp_, ["S1", "S2"], 20) == ["a1", "b1", "b2"]   # S9 not evaluated, a2 < 20


# ================================================================ M-6  trap gate - see tests/test_aim_helpers.py
# (exit status 1 refused, hash mismatch refused, count_model required); here: conftest maps the trap

def test_M6_conftest_maps_the_count_model_trap():
    import conftest

    mapped = {t for t, trap in conftest.TRAP_BY_TEST.items() if trap == "count_model"}
    assert mapped == {"test_count_model_falls_back_to_mantel_haenszel_when_all_normals_are_zero",
                      "test_count_model_drops_zero_in_both_pairs"}
    assert conftest.STATUS_FILE == ROOT / CFG["tests"]["trap_status_file"]


def test_M6_hash_changes_with_the_code(tmp_path):
    (tmp_path / "analysis" / "lib").mkdir(parents=True)
    (tmp_path / "config").mkdir()
    (tmp_path / "analysis" / "lib" / "x.py").write_text("a = 1\n")
    (tmp_path / "config" / "config.yaml").write_text("k: 1\n")
    h1 = A.code_sha256(CFG, root=tmp_path)
    (tmp_path / "analysis" / "lib" / "x.py").write_text("a = 2\n")
    assert A.code_sha256(CFG, root=tmp_path) != h1


# ================================================================ M-7  C7 rule

def test_M7_expression_filter_detects_an_arm_gain():
    """log §7 fixture: a 1.5x gain is invisible over all genes and visible over genes >= 1 CP10K."""
    rng = np.random.default_rng(20240101)
    n = 800
    ref = np.where(rng.random(n) < 0.25, rng.lognormal(1.0, 1.0, n), rng.uniform(0, 0.05, n))
    tum = ref * 1.5 * rng.lognormal(0, 0.3, n)
    genes = [f"G{i}" for i in range(n)] + [f"H{i}" for i in range(400)]
    ref_all = np.concatenate([ref, np.full(400, 5.0)])              # a neutral arm keeps the centre honest
    tum_all = np.concatenate([tum, np.full(400, 5.0)])
    arm_of = {g: ("1p" if g.startswith("G") else "2q") for g in genes}
    calls = CB.c7_arm_calls(pd.Series(tum_all, index=genes), pd.Series(ref_all, index=genes), arm_of,
                            float(CFG["controls"]["C7_min_reference_cp10k"]),
                            int(CFG["controls"]["C7_min_genes_per_arm"]),
                            float(CFG["controls"]["C7_arm_deviation_abs_log2"])).set_index("arm")
    assert calls.loc["1p", "n_genes"] < n                           # unexpressed genes removed
    assert bool(calls.loc["1p", "deviating"])
    assert not bool(calls.loc["2q", "deviating"])


def test_M7_sample_pattern_and_cohort_majority():
    assert CB.c7_sample_pattern(3, [0, 1, None]) == (True, True)
    assert CB.c7_sample_pattern(1, [1, 0]) == (True, False)          # not strictly greater
    assert CB.c7_sample_pattern(None, [0]) == (False, False)
    assert CB.c7_sample_pattern(2, [None, None]) == (False, False)


def test_M7_sex_chromosomes_and_small_pseudobulks_are_excluded(monkeypatch):
    comps = ["Epithelial cells", "T cells"]
    groups = pd.DataFrame([{"group_id": f"{s}::Cell_type::{c}", "sample": s, "class": cls, "level": "Cell_type",
                            "parent_cell_type": c, "population": c, "n_cells": n, "total_umi": 1e6}
                           for s, cls in (("P-T", "Tumor"), ("P-N", "Normal"))
                           for c, n in zip(comps, (100, 100))]
                          + [{"group_id": "Q-T::Cell_type::T cells", "sample": "Q-T", "class": "Tumor",
                              "level": "Cell_type", "parent_cell_type": "T cells", "population": "T cells",
                              "n_cells": 5, "total_umi": 1e6}])
    sheet = pd.DataFrame([{"cohort": "T", "sample": s, "passes_min200": True} for s in ("P-T", "P-N", "Q-T")])
    genes = [f"A{i}" for i in range(30)] + [f"X{i}" for i in range(30)]
    g2a = pd.DataFrame({"symbol": genes, "chromosome": ["1"] * 30 + ["X"] * 30,
                        "arm": ["1p"] * 30 + ["Xp"] * 30})

    def fake(cohort, genes_, group_ids=None, chunk_rows=4000):
        df = pd.DataFrame(500.0, index=list(genes_), columns=list(group_ids))
        return df

    monkeypatch.setattr(CB, "load_pseudobulk_genes", fake)
    tabs, _ = CB.c7_arm_deviation("T", CFG, {"controls": {"C6": {"compartment": "Epithelial cells"}}},
                                  groups, sheet, g2a)
    t = tabs["c7_arm_deviation"]
    assert set(t.arm) == {"1p"}                                     # no X arm
    assert "Q-T" not in set(t["sample"])                            # 5-cell pseudobulk excluded


# ================================================================ M-8  R11 gate eligibility

def test_M8_both_pseudobulks_need_20_cells_in_a_200_cell_tumour():
    both, excl = RC.r11_gate_eligibility({"A": 500, "B": 500, "C": 150, "D": 500},
                                         {"A": 25, "B": 2, "C": 50, "D": 30},
                                         {"A": 40, "B": 40, "C": 50},
                                         CFG["stats"]["R11_gate"])
    assert both == ["A"]
    assert set(excl) == {"B", "C", "D"}


# ================================================================ M-9  R5b down = SPP1 raw p

def test_M9_r5b_down_uses_the_raw_wald_p():
    assert CFG["de"]["R5b_set"] == ["SPP1"]
    out = RE.r5b_outcome(-0.6, 0.03, 0.05)
    assert out["half_set_down"] and out["n_down"] == 1              # BH over 4 genes could have hidden it
    assert not RE.r5b_outcome(-0.6, 0.07, 0.05)["half_set_down"]
    assert RE.r5b_outcome(0.4, 0.01, 0.05)["n_up"] == 1


# ================================================================ m-1  "reverses sign" = mean adjusted log2FC

def _set_frame(lfcs, ps):
    return pd.DataFrame({"gene": [f"g{i}" for i in range(len(lfcs))], "log2FC": lfcs, "pvalue": ps,
                         "q_within_set": S.bh_fdr(ps, m_fixed=len(ps)),
                         "ci_low_log2fc": np.array(lfcs) - 0.3, "ci_high_log2fc": np.array(lfcs) + 0.3,
                         "is_na_gene": False,
                         "significant_up": [(q < 0.05 and l > 0) for q, l in zip(S.bh_fdr(ps, m_fixed=len(ps)), lfcs)],
                         "significant_down": [(q < 0.05 and l < 0) for q, l in zip(S.bh_fdr(ps, m_fixed=len(ps)), lfcs)]})


def test_m1_set_rule_met_but_mean_adjusted_lfc_negative_is_reversed():
    g = _set_frame([0.3, 0.25, 0.2, -2.0, -1.5], [1e-5, 1e-4, 1e-3, 0.5, 0.4])
    assert A.set_rule_outcome(g, 3)["set_rule_met"]                # the old sum-of-signs rule would pass
    assert not RE.stress_rule_met_r3_r9(g, 3)
    g2 = _set_frame([0.9, 0.8, 0.7, 0.1, -0.1], [1e-5, 1e-4, 1e-3, 0.5, 0.4])
    assert RE.stress_rule_met_r3_r9(g2, 3)
    assert not RE.stress_rule_met_r3_r9(pd.DataFrame(), 3)


# ================================================================ m-2  empty stress score -> not fitted

def test_m2_empty_or_missing_stress_score_is_not_fitted():
    assert not RE.stress_model_inputs_ok(pd.Series(dtype=float))
    assert not RE.stress_model_inputs_ok(pd.Series([0.1, np.nan]))
    assert not RE.stress_model_inputs_ok(None)
    assert RE.stress_model_inputs_ok(pd.Series([0.1, -0.1]))


# ================================================================ m-3  KUL3 needs all pairs

def test_m3_kul3_label_requires_all_pairs():
    assert not SC.kul3_thresholds_met(4, "primary", CFG) and SC.kul3_thresholds_met(5, "primary", CFG)
    assert not SC.kul3_thresholds_met(5, "secondary", CFG) and SC.kul3_thresholds_met(6, "secondary", CFG)
    assert not SC.kul3_thresholds_met(2, "primary", CFG)          # the old `>= 2` bar


# ================================================================ m-4  R12 = k of 3

def test_m4_r12_is_k_of_3_without_a_label():
    k, text = SC.r12_summary({"R1": "directionally consistent", "R4": "not testable", "R7": "inconclusive"})
    assert k == 1 and "1 of 3" in text and "R4: not testable" in text


# ================================================================ m-5  zero tolerance

def test_m5_floating_point_residue_has_no_sign():
    assert float(CFG["stats"]["zero_tolerance_abs"]) == V.ZERO_TOLERANCE
    assert V.sign_of(-2.2e-16) == 0 and V.sign_of(1e-9) == 0 and V.sign_of(2e-8) == 1
    pdo = S.paired_logit_differences([{"patient": "a", "k_t": 3, "n_t": 50, "k_n": 0, "n_n": 50},
                                      {"patient": "b", "k_t": 0, "n_t": 50, "k_n": 3, "n_n": 50}])
    cm = S.count_model(pdo, USABLE)
    assert V.sign_of(cm["effect_count_model"]) == 0


# ================================================================ m-6  zero-in-both only

def test_m6_nonzero_count_tie_stays_in_the_count_model_and_weighted_estimate():
    pairs = [{"patient": f"p{i}", "k_t": 10 + i, "n_t": 200, "k_n": 4 + i % 3, "n_n": 150} for i in range(7)]
    pairs += [{"patient": "zb", "k_t": 0, "n_t": 80, "k_n": 0, "n_n": 30},
              {"patient": "eq", "k_t": 5, "n_t": 100, "k_n": 5, "n_n": 100}]
    pdo = S.paired_logit_differences(pairs)
    assert pdo.n_used == 7 and pdo.n_pairs_zero_both == 1 and pdo.n_pairs_zero_diff_nonzero_counts == 1
    cm = S.count_model(pdo, USABLE)
    assert cm["n_pairs_count_model"] == 8                         # 'eq' kept, 'zb' dropped
    assert S.precision_weighted_estimate(pdo)["n_used_weighted"] == 8


# ================================================================ m-7  ~ sample + population

def test_m7_population_design_uses_the_sample_block():
    assert CFG["de"]["designs"]["paired_population"].replace(" ", "") == "~sample+population"
    rows = [{"group_id": f"{s}:{p}", "patient": "P1", "sample": s, "population": p}
            for s in ("P1-T", "P1-N") for p in ("population", "comparator")]
    md = population_design_metadata(rows, [r["group_id"] for r in rows], CFG["de"]["designs"]["paired_population"])
    assert list(md.columns) == ["sample", "population"]
    assert md["sample"].nunique() == 2


# ================================================================ m-8  non-finite correlation p

def test_m8_nonfinite_permutation_p_enters_bh_as_one():
    assert SC.family_p_correlation(float("nan"), False, CFG) == 1.0
    assert SC.family_p_correlation(0.01, True, CFG) == 1.0
    assert SC.family_p_correlation(0.01, False, CFG) == pytest.approx(0.01)


# ================================================================ m-9  presence derived from groups

def test_m9_presence_flags_are_derived():
    g = pd.DataFrame([
        {"group_id": "S1::Cell_subtype::Myofibroblasts", "level": "Cell_subtype", "population": "Myofibroblasts",
         "parent_cell_type": "Stromal cells", "sample": "S1"},
        {"group_id": "S1::Cell_subtype::Regulatory T cells", "level": "Cell_subtype",
         "population": "Regulatory T cells", "parent_cell_type": "T cells", "sample": "S1"},
        {"group_id": "S1::pooled::T_cells_minus_Tregs", "level": "pooled", "population": "T_cells_minus_Tregs",
         "parent_cell_type": "T cells", "sample": "S1"},
        {"group_id": "S1::Cell_subtype::Unknown", "level": "Cell_subtype", "population": "Unknown",
         "parent_cell_type": "Myeloids", "sample": "S1"}])
    assert presence_flags(g, CFG, "R2") == {"label_present": True, "comparator_present": False}
    assert presence_flags(g, CFG, "R8") == {"label_present": True, "comparator_present": True}
    assert presence_flags(g, CFG, "R5a") == {"label_present": False, "comparator_present": False}  # Unknown ≠ sibling


# ================================================================ m-10  ties reported beside the level

def test_m10_ties_are_reported_and_the_level_marked_nominal():
    ci = S.walsh_interval(np.array([0.5, 0.5, -0.3, 1.0, 2.0, 0.7, 0.9, 1.1, 1.3, 1.5]))
    assert ci["ties_in_abs_diff"] and "nominal" in ci["ci_level_note"]
    ci2 = S.walsh_interval(np.arange(1.0, 11.0))
    assert not ci2["ties_in_abs_diff"] and ci2["ci_level_note"] == ""


# ================================================================ m-11  no duplicated frozen keys in the aim configs

@pytest.mark.parametrize("aim", [1, 2])
def test_m11_aim_configs_carry_no_frozen_rule_keys(aim):
    extra = yaml.safe_load((ROOT / "config" / f"aim-{aim}.yaml").read_text(encoding="utf-8"))
    flat = yaml.safe_dump(extra)
    for forbidden in ("decisive_markers", "should_be_absent", "arm_deviation_abs_log2", "min_genes_per_arm",
                      "trap_gate", "status_file", "confidence_from_targets_doc", "unpaired_ci_target_level",
                      "z_scope", "rank_max"):
        assert forbidden not in flat, f"aim-{aim}.yaml still duplicates {forbidden}"
    assert "C2" not in extra.get("controls", {})
    assert set(extra.get("controls", {}).get("C7", {})) <= {"enabled"}
