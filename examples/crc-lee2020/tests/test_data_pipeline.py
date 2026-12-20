"""Data-engineering tests. The first block runs on synthetic miniature files (no raw data needed);
the second block checks the real outputs of analysis/02-06 and is SKIPPED when they are absent."""
import gzip
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from lib.genearm import arm_from_map_location  # noqa: E402
from lib.matrix import join_report, read_annotation, read_count_matrix, read_header_barcodes  # noqa: E402


def _write_gz(path, text):
    with gzip.open(path, "wt") as fh:
        fh.write(text)


def _tiny(tmp_path, header_has_label=True):
    bc = ["S1-T_AAAC", "S1-T_CCCA", "S1-N_GGGT"]
    head = ("Index\t" if header_has_label else "") + "\t".join(bc)
    rows = ["GENE_A\t0\t3\t1", "MT-X\t1\t0\t0", "GENE_C\t0\t0\t0", "GENE_D\t5\t0\t2"]
    p = tmp_path / "m.txt.gz"
    _write_gz(p, head + "\n" + "\n".join(rows) + "\n")
    return p, bc


@pytest.mark.parametrize("label", [True, False])
def test_parser_sparse_exact(tmp_path, label):
    p, bc = _tiny(tmp_path, label)
    r = read_count_matrix(p)
    dense = np.array([[0, 3, 1], [1, 0, 0], [0, 0, 0], [5, 0, 2]]).T  # cells x genes
    assert r["barcodes"] == bc
    assert r["genes"] == ["GENE_A", "MT-X", "GENE_C", "GENE_D"]
    assert r["X"].dtype == np.int32 and r["X"].shape == (3, 4)
    assert (r["X"].toarray() == dense).all()
    assert list(r["mito_umi"]) == [1, 0, 0]


def test_parser_rejects_non_integer(tmp_path):
    p = tmp_path / "bad.txt.gz"
    _write_gz(p, "Index\tc1\tc2\nG\t0\t1.5\n")
    with pytest.raises(ValueError):
        read_count_matrix(p)


def test_parser_rejects_ragged_row(tmp_path):
    p = tmp_path / "ragged.txt.gz"
    _write_gz(p, "Index\tc1\tc2\nG\t0\t1\nH\t1\n")
    with pytest.raises(ValueError):
        read_count_matrix(p)


def test_join_report_one_to_one_and_mismatch(tmp_path):
    p, bc = _tiny(tmp_path)
    ann = pd.DataFrame({"Index": bc, "Patient": "P1", "Class": "Tumor", "Sample": "S1", "Cell_type": "T", "Cell_subtype": "x"})
    assert join_report(bc, ann)["one_to_one"]
    bad = join_report(bc, ann.iloc[:2])
    assert not bad["one_to_one"] and bad["n_matrix_not_in_annotation"] == 1 and bad["n_join_mismatches"] == 1
    dup = join_report(bc, pd.concat([ann, ann.iloc[:1]]))
    assert not dup["one_to_one"]


def test_annotation_reader_keeps_strings(tmp_path):
    p = tmp_path / "a.txt.gz"
    _write_gz(p, "Index\tPatient\tClass\tSample\tCell_type\tCell_subtype\nb1\tP1\tTumor\tS1\tT cells\tNA\n")
    a = read_annotation(p)
    assert a.loc[0, "Cell_subtype"] == "NA"  # not coerced to missing


def test_header_barcodes(tmp_path):
    p, bc = _tiny(tmp_path)
    assert read_header_barcodes(p)[0] == bc


@pytest.mark.parametrize("loc,arm", [("7p22.1", "7p"), ("16p13.3-p13.2", "16p"), ("Xq22.1-q22.3", "Xq"),
                                     ("10p11.2-q11.1", None), ("-", None), ("1q21 or 3p11", None), ("7", None),
                                     ("", None)])
def test_arm_parser(loc, arm):
    assert arm_from_map_location(loc)[0] == arm


# ---------------------------------------------------------------- outputs of the real run
SHEET = ROOT / "data" / "processed" / "sample_sheet.tsv"
C1 = ROOT / "results" / "tables" / "c1_label_join.tsv"
CC = ROOT / "results" / "tables" / "cell_counts_by_sample.tsv"


@pytest.mark.skipif(not SHEET.exists(), reason="sample sheet not built yet (run analysis/03)")
def test_sample_sheet_cohorts_and_totals():
    import yaml
    cfg = yaml.safe_load(open(ROOT / "config" / "config.yaml"))
    s = pd.read_csv(SHEET, sep="\t", keep_default_na=False, na_values=["NA"])
    assert set(s.cohort) == {"SMC", "KUL3"}
    assert s["sample"].is_unique
    assert set(s["class"]) <= {"Tumor", "Normal", "Border"}
    for c in ("SMC", "KUL3"):
        assert s.loc[s.cohort == c, "n_cells"].sum() == cfg["cohorts"][c]["expected_cells"]
        assert s.loc[s.cohort == c, "patient"].nunique() == cfg["cohorts"][c]["n_patients"]
    assert set(s.loc[~s.passes_min200, "sample"]) == set(cfg["cohorts"]["KUL3"]["excluded_samples"]) | \
        set(s.loc[(~s.passes_min200) & (s.cohort == "SMC"), "sample"])
    # every matched pair has exactly one Tumor and one Normal sample
    mp = s[s.matched_pair_id.notna()].groupby("matched_pair_id")["class"].apply(sorted)
    assert all(v == ["Normal", "Tumor"] for v in mp)


@pytest.mark.skipif(not C1.exists(), reason="C1 table not built yet (run analysis/06)")
def test_label_join_was_one_to_one():
    j = pd.read_csv(C1, sep="\t")
    assert (j.n_join_mismatches == 0).all()
    assert (j.n_cells_matrix == j.n_matched).all() and (j.n_cells_annotation == j.n_matched).all()
    assert j.c1_pass.all()


@pytest.mark.skipif(not (CC.exists() and SHEET.exists()), reason="cell-count table not built yet (run analysis/04)")
def test_cell_counts_cover_all_cells_and_zeros_are_explicit():
    cc = pd.read_csv(CC, sep="\t", keep_default_na=False)
    s = pd.read_csv(SHEET, sep="\t", keep_default_na=False, na_values=["NA"])
    tot = cc.groupby("sample").n_cells.sum()
    assert (tot.reindex(s["sample"]).values == s.n_cells.values).all()
    assert (cc.n_cells == 0).any()  # grid includes absent labels as 0, needed for k = 0 pairs
