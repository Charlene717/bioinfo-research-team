"""Sanity checks that the trap data really contain the trap (always run, no project code needed)."""
import json

import numpy as np
import pandas as pd
from scipy import stats


def bh(p):
    p = np.asarray(p)
    order = np.argsort(p)
    ranked = p[order] * len(p) / (np.arange(len(p)) + 1)
    adj = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty_like(adj)
    out[order] = np.minimum(adj, 1)
    return out


def test_traps_exist(traps):
    for name in ["de_known_truth", "sample_misalignment", "pseudoreplication", "denominator", "id_roundtrip"]:
        assert (traps / name / "truth.json").exists()


def test_pseudoreplication_trap_bites(traps):
    """A naive cell-level test finds many 'DE' genes; a sample-level test finds ~none."""
    d = traps / "pseudoreplication"
    counts = pd.read_csv(d / "counts.tsv", sep="\t", index_col=0)
    meta = pd.read_csv(d / "cell_metadata.tsv", sep="\t").set_index("cell_id").loc[counts.columns]
    logn = np.log1p(counts / counts.sum() * 1e4)
    case = (meta["group"] == "case").to_numpy()
    cell_p = stats.ttest_ind(logn.loc[:, case], logn.loc[:, ~case], axis=1).pvalue
    pb = counts.T.groupby(meta["sample_id"]).sum().T
    grp = meta.groupby("sample_id")["group"].first().loc[pb.columns]
    lpb = np.log2(pb / pb.sum() * 1e6 + 1)
    s_case = (grp == "case").to_numpy()
    sample_p = stats.ttest_ind(lpb.loc[:, s_case], lpb.loc[:, ~s_case], axis=1).pvalue
    assert (bh(cell_p) < 0.05).mean() > 0.2, "trap too weak: cell-level test should give many false positives"
    assert (bh(sample_p) < 0.05).mean() <= 0.05


def test_denominator_truth_excludes_qc_failures(traps):
    d = traps / "denominator"
    cells = pd.read_csv(d / "cells.tsv", sep="\t")
    t = json.loads((d / "truth.json").read_text())["proportions"]
    kept = cells[cells["qc_pass"]]
    p1 = kept[kept.sample_id == "P1"]
    assert abs((p1.cell_type == "T").mean() - t["P1|T"]) < 1e-12
    allp1 = cells[cells.sample_id == "P1"]
    assert abs((allp1.cell_type == "T").mean() - t["P1|T"]) > 1e-6, "trap too weak: QC filter should matter"


def test_misalignment_is_real(traps):
    a = pd.read_csv(traps / "de_known_truth" / "counts.tsv", sep="\t")
    b = pd.read_csv(traps / "sample_misalignment" / "counts.tsv", sep="\t")
    assert list(a.columns) != list(b.columns) and sorted(a.columns) == sorted(b.columns)
