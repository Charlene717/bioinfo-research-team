"""Tests for plan amendment 3 (POST-DATA): the C6 usability bar used only to permit a labelled deviation
analysis, the analysis-mode helper, and the labelling of every output (synthetic data only).

The pre-registered outcome must stay what the frozen rule says; nothing here may turn a frozen failure into
a pass.
"""
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from lib import aim as A  # noqa: E402
from lib import controls_bio as CB  # noqa: E402
from lib import scorecard as SC  # noqa: E402
from lib import tableio as TIO  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
CTL = CFG["controls"]
A3 = CTL["C6_amendment3"]


# ================================================================ the amendment-3 C6 rule

def test_sign_test_p_one_sided_values():
    assert CB.sign_test_p_one_sided(8, 8) == pytest.approx(1 / 256)
    assert CB.sign_test_p_one_sided(7, 8) == pytest.approx(9 / 256)          # 0.0352
    assert CB.sign_test_p_one_sided(6, 8) == pytest.approx(37 / 256)         # 0.1445
    assert CB.sign_test_p_one_sided(8, 10) == pytest.approx(float(A3["max_sign_test_p_one_sided"]), abs=1e-4)


def test_the_real_case_8_of_8_passes_amendment3_but_not_the_frozen_rule():
    frozen, rule = CB.c6_decision(8, 8, CTL)
    assert not frozen and "n_used >= 9" in rule                 # the pre-registered outcome stays a STOP
    ok, p, rule3 = CB.c6_decision_amendment3(8, 8, CTL)
    assert ok and p == pytest.approx(0.0039, abs=1e-4)
    assert "sign p <=" in rule3


def test_7_of_8_passes_with_p_0035():
    """7 down out of 8 usable pairs: n_used = 8, n_down = 7 -> ceil(0.8*8) = 7 and p = 0.0352 <= 0.0547."""
    ok, p, _ = CB.c6_decision_amendment3(8, 7, CTL)
    assert ok and p == pytest.approx(0.0352, abs=1e-4) and p <= float(A3["max_sign_test_p_one_sided"])
    assert not CB.c6_decision(8, 7, CTL)[0]


def test_6_of_8_fails_amendment3():
    """6 of 8 fails both clauses: 6 < ceil(0.8*8) = 7 and p = 0.1445 > 0.0547."""
    ok, p, _ = CB.c6_decision_amendment3(8, 6, CTL)
    assert not ok and p > float(A3["max_sign_test_p_one_sided"])


def test_n_used_7_fails_even_when_unanimous():
    ok, p, _ = CB.c6_decision_amendment3(7, 7, CTL)
    assert not ok                                              # 7 < min_n_used = 8, whatever the p
    assert p < float(A3["max_sign_test_p_one_sided"])


def test_9_usable_8_down_passes_under_both_rules_unchanged():
    assert CB.c6_decision(9, 8, CTL)[0]
    ok, _, _ = CB.c6_decision_amendment3(9, 8, CTL)
    assert ok
    # and 7 down of 9 usable fails under both (ceil(0.8*9) = 8)
    assert not CB.c6_decision(9, 7, CTL)[0] and not CB.c6_decision_amendment3(9, 7, CTL)[0]


def test_ten_pairs_use_the_frozen_rule_unchanged():
    for n_down, expected in ((8, True), (7, False), (10, True)):
        assert CB.c6_decision(10, n_down, CTL)[0] is expected
        assert CB.c6_decision_amendment3(10, n_down, CTL)[0] is expected


def test_amendment3_can_be_switched_off():
    ctl = {**CTL, "C6_amendment3": {**A3, "enabled": False}}
    ok, _, rule = CB.c6_decision_amendment3(8, 8, ctl)
    assert not ok and "disabled" in rule


# ================================================================ the analysis-mode helper

def test_decide_mode_matrix():
    assert A.decide_mode(True, False, True) == "preregistered"
    assert A.decide_mode(True, True, False) == "preregistered"      # frozen pass always wins
    assert A.decide_mode(False, True, True) == "deviation_A3"
    assert A.decide_mode(False, True, False) == "STOP"              # amendment disabled
    assert A.decide_mode(False, False, True) == "STOP"


def test_mode_info_labels_come_from_the_frozen_config():
    dev = A.mode_info(CFG, "deviation_A3")
    assert dev["deviation"] and dev["deviation_label"] == A3["deviation_label"]
    assert dev["suffix"] == A3["verdict_rule_id_suffix"]
    assert dev["verdict_preregistered"] == A3["preregistered_verdict"] == "not issued (C6 STOP)"
    assert dev["verdict_status"] == "deviation analysis (A3)"
    assert dev["scorecard_file"] == A3["scorecard_file"]
    pre = A.mode_info(CFG, "preregistered")
    assert not pre["deviation"] and pre["suffix"] == "" and pre["verdict_preregistered"] == ""


def _status(tmp_path, passes, a3=None, with_column=True):
    rows = [{"cohort": "SMC", "control": "C6", "scope": "Epithelial cells", "passes": passes}]
    if with_column:
        rows[0]["passes_amendment3"] = a3
    f = tmp_path / "controls_status_SMC.tsv"
    pd.DataFrame(rows).to_csv(f, sep="\t", index=False)
    return f


def test_read_c6_status_is_fail_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "TABLES", tmp_path)
    with pytest.raises(SystemExit):
        A.read_c6_status("SMC")                                  # no file at all
    _status(tmp_path, False, True)
    assert A.read_c6_status("SMC") == (False, True)
    _status(tmp_path, False, None, with_column=False)
    assert A.read_c6_status("SMC") == (False, False)              # old status file never opens the gate
    pd.DataFrame([{"control": "C2", "scope": "T cells", "passes": True}]).to_csv(
        tmp_path / "controls_status_SMC.tsv", sep="\t", index=False)
    with pytest.raises(SystemExit):
        A.read_c6_status("SMC")                                  # no C6 row


def test_analysis_mode_stops_and_labels(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "TABLES", tmp_path)
    _status(tmp_path, False, False)
    with pytest.raises(SystemExit) as exc:
        A.analysis_mode(CFG)
    assert exc.value.code == 3
    TIO.set_output_labels({})
    _status(tmp_path, False, True)
    info = A.analysis_mode(CFG)
    assert info["mode"] == "deviation_A3"
    assert TIO.output_labels() == {"deviation": A3["deviation_label"]}
    _status(tmp_path, True, False)
    info = A.analysis_mode(CFG)
    assert info["mode"] == "preregistered" and TIO.output_labels() == {}


# ================================================================ labelling of the outputs

def test_every_written_table_carries_the_deviation_column(tmp_path):
    TIO.set_output_labels({"deviation": A3["deviation_label"]})
    try:
        out = TIO.write_table(pd.DataFrame({"x": [1, 2]}), tmp_path / "t.tsv")
        got = TIO.read_table(out, dtype=str)
        assert list(got.columns) == ["x", "deviation"]
        assert set(got["deviation"]) == {A3["deviation_label"]}
    finally:
        TIO.set_output_labels({})
    out2 = TIO.write_table(pd.DataFrame({"x": [1]}), tmp_path / "t2.tsv")
    assert list(TIO.read_table(out2, dtype=str).columns) == ["x"]


def test_label_scorecard_suffixes_rule_ids_once_and_adds_the_columns():
    df = pd.DataFrame({"target_id": ["R1", "R3", "R12"], "verdict": ["reproduced", "not reproduced", ""],
                       "verdict_rule_id": ["7.4.1-4", "7.4.2-6", ""],
                       "consistency_rule_id": ["", "", "7.5-R12"]})
    info = A.mode_info(CFG, "deviation_A3")
    out = SC.label_scorecard(df, info)
    assert list(out.verdict_rule_id) == ["7.4.1-4-A3", "7.4.2-6-A3", ""]
    assert list(out.consistency_rule_id) == ["", "", "7.5-R12-A3"]
    assert set(out.verdict_preregistered) == {"not issued (C6 STOP)"}
    assert set(out.verdict_status) == {"deviation analysis (A3)"}
    assert set(out.deviation) == {A3["deviation_label"]}
    again = SC.label_scorecard(out, info)                         # idempotent: no double suffix
    assert list(again.verdict_rule_id) == ["7.4.1-4-A3", "7.4.2-6-A3", ""]
    assert "verdict" in out.columns and list(out.verdict) == list(df.verdict)   # the verdict itself is kept


def test_label_scorecard_in_preregistered_mode_changes_no_rule_id():
    df = pd.DataFrame({"verdict_rule_id": ["7.4.1-4"], "consistency_rule_id": ["7.5-consistent"]})
    out = SC.label_scorecard(df, A.mode_info(CFG, "preregistered"))
    assert list(out.verdict_rule_id) == ["7.4.1-4"] and list(out.consistency_rule_id) == ["7.5-consistent"]
    assert set(out.verdict_preregistered) == {""} and set(out.verdict_status) == {"pre-registered"}


def test_control_state_never_infers_c6_from_the_table():
    rows = [("C2", c, True) for c in SC.TARGET_COMPARTMENTS]
    rows += [("C3", p, True) for p in SC.TARGET_POPULATIONS]
    rows += [("C5", p, True) for p in SC.C5_POPULATIONS]
    rows += [("C6", "Epithelial cells", False)]                   # frozen rule FAILED in the table
    st = pd.DataFrame(rows, columns=["control", "scope", "passes"])
    st["flag"] = False
    c8 = pd.DataFrame([{"c8_pass": True}])
    with pytest.raises(SystemExit):
        SC.ControlState(st, c8, "SMC", require_c6=True)            # must be told by the mode logic
    assert SC.ControlState(st, c8, "SMC", require_c6=True, c6_pass=True).c6_pass    # deviation mode
    assert not SC.ControlState(st, c8, "SMC", require_c6=True, c6_pass=False).c6_pass


def test_the_deviation_scorecard_file_is_a_separate_deliverable():
    assert A3["scorecard_file"] != "results/tables/reproduction_scorecard.tsv"
    assert A3["scorecard_file"].endswith("deviation_A3_scorecard.tsv")


def test_the_preregistered_deliverable_carries_no_deviation_verdict():
    """Round 1, Major 1(d): the plan's named deliverable must hold only the pre-registered outcome."""
    info = {"deviation": True, "verdict_preregistered": "not issued (C6 STOP)",
            "verdict_status": "deviation analysis (A3)", "suffix": "-A3",
            "scorecard_file": A3["scorecard_file"]}
    sc = pd.DataFrame([{"target_id": "R1", "verdict": "reproduced", "verdict_rule_id": "7.4.1-4-A3",
                        "consistency_label": "directionally consistent", "consistency_rule_id": "7.5-2",
                        "smc_verdict": "reproduced", "notes": "", "consistency_notes": ""}])
    pre = SC.preregistered_scorecard(sc, info)
    for col in ("verdict", "consistency_label", "smc_verdict"):
        assert set(pre[col]) == {"not issued (C6 STOP)"}
    assert set(pre["verdict_rule_id"]) == {""} and set(pre["consistency_rule_id"]) == {""}
    assert not pre.apply(lambda r: r.astype(str).str.contains("reproduced").any(), axis=1).any()
    dev = SC.rename_deviation_verdicts(sc, info)
    assert "verdict_deviation_A3" in dev.columns and "verdict" not in dev.columns
    assert "consistency_label_deviation_A3" in dev.columns and "smc_verdict_deviation_A3" in dev.columns
    # and the reader helper maps them back
    back = SC.canonical_verdict_columns(dev)
    assert list(back["verdict"]) == ["reproduced"] and list(back["smc_verdict"]) == ["reproduced"]


def test_nothing_is_renamed_or_blanked_in_preregistered_mode():
    info = {"deviation": False, "verdict_preregistered": "", "verdict_status": "pre-registered", "suffix": ""}
    sc = pd.DataFrame([{"target_id": "R1", "verdict": "reproduced", "verdict_rule_id": "7.4.1-4"}])
    assert list(SC.rename_deviation_verdicts(sc, info).columns) == list(sc.columns)
    assert list(SC.preregistered_scorecard(sc, info)["verdict"]) == ["reproduced"]
