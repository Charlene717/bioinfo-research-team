"""Numerical baseline lock: results must not change after a refactor unless re-locked on purpose.

Lock with `make baseline` (tools/lock_baseline.py) before refactoring. Skipped if no baseline exists.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "tests" / "baseline"
RTOL, ATOL = 1e-6, 1e-12

manifest = json.loads((BASE / "manifest.json").read_text()) if (BASE / "manifest.json").exists() else {"files": {}}


@pytest.mark.parametrize("name", sorted(manifest["files"]) or [pytest.param(None, marks=pytest.mark.skip(
    reason="no baseline locked (make baseline)"))])
def test_matches_baseline(name):
    src = ROOT / manifest["files"][name]["source"]
    assert src.exists(), f"{src} missing: the pipeline no longer produces it"
    old = pd.read_csv(BASE / "tables" / name, sep="\t")
    new = pd.read_csv(src, sep="\t")
    assert list(new.columns) == list(old.columns), "columns changed"
    assert len(new) == len(old), f"row count changed {len(old)} -> {len(new)}"
    key = old.columns[0]
    old, new = old.sort_values(key).reset_index(drop=True), new.sort_values(key).reset_index(drop=True)
    for col in old.columns:
        if pd.api.types.is_numeric_dtype(old[col]):
            np.testing.assert_allclose(new[col].to_numpy(float), old[col].to_numpy(float), rtol=RTOL, atol=ATOL,
                                       equal_nan=True, err_msg=f"{name}:{col} changed")
        else:
            assert new[col].astype(str).tolist() == old[col].astype(str).tolist(), f"{name}:{col} changed"
