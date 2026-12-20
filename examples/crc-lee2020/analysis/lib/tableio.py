"""Table I/O helpers used by every Aim-1 / Aim-2 script (and by the `roundtrip` trap).

Why a helper at all: pandas 3.0 reads the string "NA" in a TSV back as a missing value and gives
string columns the new string dtype. Cell-type labels ("NA" is not one here, but `matched_pair_id`
is literally the string "NA"), sample ids such as "01" and gene symbols such as "MARCH1" must never
be coerced. Every read in this project therefore goes through `read_table`, which disables pandas'
default NA list, and every write through `write_table`, which writes "NA" for true missing values.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

NA_TOKEN = "NA"


def read_table(path, dtype=None, usecols=None, nrows=None) -> pd.DataFrame:
    """Read a TSV without any NA coercion. `dtype=str` gives a pure-string frame."""
    return pd.read_csv(path, sep="\t", dtype=dtype, usecols=usecols, nrows=nrows,
                       keep_default_na=False, na_values=[])


def read_table_numeric(path, na_token: str = NA_TOKEN, usecols=None) -> pd.DataFrame:
    """Read a TSV treating ONLY the explicit `NA` token as missing (labels keep their text)."""
    return pd.read_csv(path, sep="\t", usecols=usecols, keep_default_na=False, na_values=[na_token])


# Columns stamped onto EVERY results table written while set (amendment 3: `deviation` = the label of the
# post-data deviation analysis). Set once per process by `aim.analysis_mode`; empty in pre-registered mode.
_OUTPUT_LABELS: dict[str, str] = {}


def set_output_labels(labels: dict) -> None:
    _OUTPUT_LABELS.clear()
    _OUTPUT_LABELS.update({str(k): str(v) for k, v in (labels or {}).items()})


def output_labels() -> dict:
    return dict(_OUTPUT_LABELS)


def apply_output_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Return `df` with every active output label as a column (overwriting a stale value of the same name)."""
    if not _OUTPUT_LABELS:
        return df
    out = df.copy()
    for col, val in _OUTPUT_LABELS.items():
        out[col] = val
    return out


def write_table(df: pd.DataFrame, path, float_format: str = "%.10g") -> Path:
    """Write a TSV atomically, with `NA` for missing values and no index. Active output labels
    (amendment 3 `deviation`) are stamped onto every table."""
    df = apply_output_labels(df)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    df.to_csv(tmp, sep="\t", index=False, na_rep=NA_TOKEN, float_format=float_format)
    tmp.replace(path)
    return path


def roundtrip(in_path, out_path) -> Path:
    """Read a table and write it back unchanged (strings stay strings). Used by the `roundtrip` trap."""
    df = read_table(in_path, dtype=str)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, sep="\t", index=False)
    return out_path
