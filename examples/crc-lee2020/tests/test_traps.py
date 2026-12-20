"""Trap tests: does the project's own code get the known answer on synthetic data?

Connect your code in tests/trap_targets.toml. Unconnected traps are skipped (and
reported), never silently passed. See tools/make_trap_data.py for what each trap
contains and why it catches a class of statistical mistake.
"""
import json
import shlex
import subprocess
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
TARGETS = tomllib.loads((ROOT / "tests" / "trap_targets.toml").read_text())


def run_target(name, tmp_path, **paths):
    cmd = TARGETS.get(name, "").strip()
    if not cmd:
        pytest.skip(f"trap target '{name}' not connected in tests/trap_targets.toml")
    out = tmp_path / f"{name}_out.tsv"
    filled = cmd.format(out=shlex.quote(str(out)), **{k: shlex.quote(str(v)) for k, v in paths.items()})
    res = subprocess.run(filled, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert res.returncode == 0, f"{name} command failed:\n{res.stderr[-2000:]}"
    assert out.exists(), f"{name} command did not write {out}"
    return out


def truth(folder):
    return json.loads((folder / "truth.json").read_text())


def called(df, thr):
    return set(df.loc[df["padj"].astype(float) < thr, "gene"].astype(str))


def test_de_known_truth(traps, tmp_path):
    d = traps / "de_known_truth"
    t = truth(d)
    res = pd.read_csv(run_target("de", tmp_path, counts=d / "counts.tsv", sheet=d / "sample_sheet.tsv"), sep="\t")
    thr = t["expect"]["padj_threshold"]
    calls, true_de = called(res, thr), set(t["de_genes"])
    recall = len(calls & true_de) / len(true_de)
    fdp = len(calls - true_de) / max(len(calls), 1)
    assert recall >= t["expect"]["min_recall"], f"recall {recall:.2f} too low"
    assert fdp <= t["expect"]["max_false_discovery_proportion"], f"false discovery proportion {fdp:.2f} too high"
    hits = res[res["gene"].isin(calls & true_de)].set_index("gene")["log2FC"]
    wrong = [g for g, v in hits.items() if np.sign(v) != np.sign(t["de_genes"][g])]
    assert not wrong, f"log2FC sign flipped (contrast direction?) for {wrong[:5]}"


def test_sample_misalignment(traps, tmp_path):
    a, b = traps / "de_known_truth", traps / "sample_misalignment"
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    ra = pd.read_csv(run_target("de", tmp_path / "a", counts=a / "counts.tsv", sheet=a / "sample_sheet.tsv"),
                     sep="\t").set_index("gene")
    rb = pd.read_csv(run_target("de", tmp_path / "b", counts=b / "counts.tsv", sheet=b / "sample_sheet.tsv"),
                     sep="\t").set_index("gene")
    rb = rb.loc[ra.index]
    np.testing.assert_allclose(rb["log2FC"].astype(float), ra["log2FC"].astype(float), rtol=1e-6, atol=1e-8,
                               err_msg="results depend on column order: samples are matched by position, not ID")


def test_pseudoreplication(traps, tmp_path):
    d = traps / "pseudoreplication"
    t = truth(d)
    res = pd.read_csv(run_target("de_from_cells", tmp_path, counts=d / "counts.tsv", meta=d / "cell_metadata.tsv"),
                      sep="\t")
    frac = len(called(res, t["expect"]["padj_threshold"])) / len(res)
    assert frac <= t["expect"]["max_fraction_called"], (
        f"{frac:.0%} of genes called with no true effect: cells are being treated as replicates")


def test_denominator(traps, tmp_path):
    d = traps / "denominator"
    t = truth(d)["proportions"]
    res = pd.read_csv(run_target("proportions", tmp_path, cells=d / "cells.tsv"), sep="\t")
    got = {f"{r.sample_id}|{r.cell_type}": float(r.proportion) for r in res.itertuples()}
    missing = set(t) - set(got)
    assert not missing, f"missing proportions for {sorted(missing)[:5]}"
    for k, v in t.items():
        assert abs(got[k] - v) < 1e-9, f"{k}: got {got[k]:.4f}, expected {v:.4f} (QC-failed cells in denominator?)"


def test_id_roundtrip(traps, tmp_path):
    d = traps / "id_roundtrip"
    out = run_target("roundtrip", tmp_path, table=d / "table.tsv")
    a = pd.read_csv(d / "table.tsv", sep="\t", dtype=str, keep_default_na=False)
    b = pd.read_csv(out, sep="\t", dtype=str, keep_default_na=False)
    pd.testing.assert_frame_equal(a, b, check_dtype=False, obj="round-tripped table (IDs coerced?)")
