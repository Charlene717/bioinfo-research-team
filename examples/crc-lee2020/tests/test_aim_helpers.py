"""Unit tests for the Aim-1 / Aim-2 data helpers: denominators, pair building, gene-set rules and the
trap gate (synthetic data only; no project table is read).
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
from lib.composition import build_pair_table, paired_from_table  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
EXCLUDED = [str(x) for x in CFG["inclusion"]["excluded_subtypes_from_numerator_and_denominator"]]


def cell_counts_frame():
    rows = [
        # sample, class, cell_type, cell_subtype, n
        ("S1-T", "Tumor", "Myeloids", "SPP1+", 30),
        ("S1-T", "Tumor", "Myeloids", "Pro-inflammatory", 60),
        ("S1-T", "Tumor", "Myeloids", "Unknown", 10),
        ("S1-N", "Normal", "Myeloids", "SPP1+", 0),
        ("S1-N", "Normal", "Myeloids", "Pro-inflammatory", 25),
        ("S1-N", "Normal", "Myeloids", "Unknown", 5),
        ("S2-T", "Tumor", "Myeloids", "SPP1+", 0),
        ("S2-T", "Tumor", "Myeloids", "Pro-inflammatory", 300),
        ("S2-N", "Normal", "Myeloids", "SPP1+", 0),
        ("S2-N", "Normal", "Myeloids", "Pro-inflammatory", 21),
        ("S3-T", "Tumor", "Myeloids", "SPP1+", 2),
        ("S3-T", "Tumor", "Myeloids", "Pro-inflammatory", 8),          # only 10 parent cells -> excluded
        ("S3-N", "Normal", "Myeloids", "SPP1+", 1),
        ("S3-N", "Normal", "Myeloids", "Pro-inflammatory", 40),
    ]
    out = []
    for sample, cls, ct, st, n in rows:
        out.append({"cohort": "TEST", "patient": sample.split("-")[0], "sample": sample, "class": cls,
                    "cell_type": ct, "cell_subtype": st, "n_cells": n})
    return pd.DataFrame(out)


def sheet_frame():
    rows = []
    for sample, cls in [("S1-T", "Tumor"), ("S1-N", "Normal"), ("S2-T", "Tumor"), ("S2-N", "Normal"),
                        ("S3-T", "Tumor"), ("S3-N", "Normal")]:
        rows.append({"cohort": "TEST", "patient": sample.split("-")[0], "sample": sample, "class": cls,
                     "design_role": "paired_tumour" if cls == "Tumor" else "paired_normal",
                     "matched_pair_id": sample.split("-")[0], "border_pair_id": "NA",
                     "passes_min200": True})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- denominators

def test_excluded_labels_leave_the_numerator_and_the_denominator():
    cc = A.composition_counts(cell_counts_frame(), "TEST", ["SPP1+"], "Myeloids", EXCLUDED)
    s1t = cc[cc["sample"] == "S1-T"].iloc[0]
    assert s1t.k == 30
    assert s1t.n_parent_all == 100 and s1t.n_excluded_labels == 10
    assert s1t.n_parent_usable == 90 and s1t.N == 90
    assert s1t.pct_excluded_labels == pytest.approx(10.0)


def test_retain_excluded_sensitivity_uses_all_compartment_cells():
    cc = A.composition_counts(cell_counts_frame(), "TEST", ["SPP1+"], "Myeloids", EXCLUDED,
                              retain_excluded=True)
    assert cc[cc["sample"] == "S1-T"].iloc[0].N == 100


def test_pooled_numerator_labels_are_summed_at_the_cell_level():
    cc = A.composition_counts(cell_counts_frame(), "TEST", ["SPP1+", "Pro-inflammatory"], "Myeloids", EXCLUDED)
    assert cc[cc["sample"] == "S1-T"].iloc[0].k == 90


def test_numerator_cannot_exceed_the_denominator():
    bad = cell_counts_frame()
    bad.loc[len(bad)] = {"cohort": "TEST", "patient": "S4", "sample": "S4-T", "class": "Tumor",
                         "cell_type": "Myeloids", "cell_subtype": "Unknown", "n_cells": 5}
    # Unknown is both excluded and (deliberately) asked for as a numerator -> k > N must raise
    with pytest.raises(SystemExit):
        A.composition_counts(bad, "TEST", ["Unknown"], "Myeloids", EXCLUDED)


# ---------------------------------------------------------------- pair building and inclusion

def test_pair_table_applies_the_minimum_and_marks_zero_in_both():
    pt = build_pair_table(cell_counts_frame(), sheet_frame(), "TEST", "tumour_vs_normal", "R4", ["SPP1+"],
                          "Myeloids", EXCLUDED, int(CFG["inclusion"]["min_parent_cells"]), False, "primary")
    by_patient = pt.set_index("patient")
    assert bool(by_patient.loc["S1", "included"]) and not bool(by_patient.loc["S1", "zero_in_both"])
    assert bool(by_patient.loc["S1", "zero_in_one"])            # k = 0 in the normal member only
    assert bool(by_patient.loc["S2", "zero_in_both"]) and by_patient.loc["S2", "diff_logit"] == 0.0
    assert not bool(by_patient.loc["S3", "included"])           # 10 parent cells in the tumour member
    assert "parent cells" in str(by_patient.loc["S3", "exclusion_reason"])
    pd_obj = paired_from_table(pt)
    assert pd_obj.n_pairs_total == 2 and pd_obj.n_pairs_zero_both == 1 and pd_obj.n_used == 1


def test_50_cell_sensitivity_drops_more_pairs_than_the_20_cell_primary():
    args = (cell_counts_frame(), sheet_frame(), "TEST", "tumour_vs_normal", "R4", ["SPP1+"], "Myeloids",
            EXCLUDED)
    p20 = build_pair_table(*args, 20, False, "primary")
    p50 = build_pair_table(*args, 50, False, "sens_min50")
    assert int(p20.included.sum()) >= int(p50.included.sum())


# ---------------------------------------------------------------- gene-set rules

def results_frame():
    return pd.DataFrame({
        "log2FoldChange": [1.2, 0.9, 0.8, -0.1, 0.05],
        "lfcSE": [0.2, 0.2, 0.25, 0.3, 0.1],
        "stat": [6.0, 4.5, 3.2, -0.3, 0.5],
        "pvalue": [1e-6, 1e-4, 0.002, 0.7, 0.6],
        "ci_low_log2fc": [0.8, 0.5, 0.3, -0.7, -0.15],
        "ci_high_log2fc": [1.6, 1.3, 1.3, 0.5, 0.25],
        "baseMean": [100.0] * 5,
        "rank_in_full_table": [1, 2, 3, 500, 400],
    }, index=["FAP", "POSTN", "CTHRC1", "INHBA", "MMP11"])


def test_set_results_applies_within_set_bh_at_the_full_set_size():
    df = A.set_results(results_frame(), ["FAP", "POSTN", "CTHRC1", "INHBA", "MMP11"],
                       float(CFG["de"]["na_gene_p"]), float(CFG["de"]["fdr"]))
    assert len(df) == 5 and not df.is_na_gene.any()
    assert int(df.significant_up.sum()) == 3 and int(df.significant_down.sum()) == 0
    out = A.set_rule_outcome(df, n_up_required=3)
    assert out["set_rule_met"] and not out["half_set_down"]


def test_na_set_gene_enters_with_p_one_and_blocks_the_margin_clause():
    res = results_frame().drop(index=["MMP11"])
    df = A.set_results(res, ["FAP", "POSTN", "CTHRC1", "INHBA", "MMP11"], 1.0, 0.05)
    na = df[df.gene == "MMP11"].iloc[0]
    assert na.is_na_gene and na.pvalue == 1.0 and not np.isfinite(na.ci_low_log2fc)
    assert len(df) == 5                                           # k stays the full set size
    assert not A.all_intervals_inside(df, 0.585)                   # an NA gene has no interval


def test_all_intervals_inside_margin():
    small = results_frame().copy()
    small["ci_low_log2fc"] = [-0.2] * 5
    small["ci_high_log2fc"] = [0.3] * 5
    df = A.set_results(small, list(small.index), 1.0, 0.05)
    assert A.all_intervals_inside(df, 0.585)
    assert not A.all_intervals_inside(A.set_results(results_frame(), list(results_frame().index), 1.0, 0.05),
                                      0.585)


def test_set_rule_requires_one_of_the_named_genes():
    df = A.set_results(results_frame(), list(results_frame().index), 1.0, 0.05)
    assert A.set_rule_outcome(df, 3, require_one_of=["FAP"])["set_rule_met"]
    assert not A.set_rule_outcome(df, 3, require_one_of=["INHBA"])["set_rule_met"]


def test_ig_tr_families_are_dropped_from_scores_except_the_ambient_ig_set():
    kept, dropped = A.drop_ig_tr(["IGKC", "MZB1", "TRBV1", "FOXP3"])
    assert kept == ["MZB1", "FOXP3"] and set(dropped) == {"IGKC", "TRBV1"}
    kept2, dropped2 = A.drop_ig_tr(["IGKC", "MZB1"], set_name="AMBIENT_IG")
    assert kept2 == ["IGKC", "MZB1"] and dropped2 == []


def test_gene_filter_params_are_read_from_the_config_string():
    assert A.gene_filter_params(CFG) == (10, 5)


# ---------------------------------------------------------------- trap gate (amendment 2: exit status + hash)

def _status(tmp_path, statuses, exitstatus="0", sha=None):
    sha = sha if sha is not None else A.code_sha256(CFG)
    f = tmp_path / "trap_status.tsv"
    f.write_text("trap\tstatus\ttests\ttimestamp_utc\tpytest_exitstatus\tcode_sha256\n"
                 + "".join(f"{t}\t{st}\tx\t2026-01-01T00:00:00Z\t{exitstatus}\t{sha}\n" for t, st in statuses.items()))
    return {"tests": {**CFG["tests"], "trap_status_file": str(f)}}


ALL_PASSED = {t: "PASSED" for t in CFG["tests"]["required_connected_traps"]}


def test_trap_gate_accepts_a_passed_run_with_matching_hash(tmp_path):
    assert A.check_trap_gate(_status(tmp_path, ALL_PASSED))["traps_connected"]


def test_trap_gate_refuses_a_skipped_trap(tmp_path):
    with pytest.raises(SystemExit) as exc:
        A.check_trap_gate(_status(tmp_path, {**ALL_PASSED, "proportions": "SKIPPED"}))
    assert "not PASSED" in str(exc.value)


def test_trap_gate_requires_the_count_model_trap(tmp_path):
    assert "count_model" in CFG["tests"]["required_connected_traps"]
    with pytest.raises(SystemExit):
        A.check_trap_gate(_status(tmp_path, {t: s for t, s in ALL_PASSED.items() if t != "count_model"}))


def test_trap_gate_refuses_a_failed_test_run(tmp_path):
    """Audit M-6 / log §5: a PASSED file written by a run with exit status 1 must not open the gate."""
    with pytest.raises(SystemExit) as exc:
        A.check_trap_gate(_status(tmp_path, ALL_PASSED, exitstatus="1"))
    assert "did not exit 0" in str(exc.value)


def test_trap_gate_refuses_a_status_file_from_other_code(tmp_path):
    with pytest.raises(SystemExit) as exc:
        A.check_trap_gate(_status(tmp_path, ALL_PASSED, sha="0" * 64))
    assert "different code" in str(exc.value)


def test_trap_gate_refuses_a_missing_file(tmp_path):
    cfg = {"tests": {**CFG["tests"], "trap_status_file": str(tmp_path / "nope.tsv")}}
    with pytest.raises(SystemExit) as exc:
        A.check_trap_gate(cfg)
    assert "not found" in str(exc.value)
