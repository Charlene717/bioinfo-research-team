"""Regression test for control C8 (pair identity), plan amendment 1.

The first version of this control used ">= 1 UMI detected" and flagged 7 of 22 real pairs because of
1-39 stray UMIs among millions. These four synthetic cases pin the amended rule down.
"""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
from lib.controls import pair_status, sex_call  # noqa: E402

CTL = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))["controls"]


def test_stray_umi_is_concordant():
    # female patient; the tumour sample carries one stray Y UMI among 20 million (CP10K 0.0005)
    a, b = sex_call(3.44, 0.0005, CTL), sex_call(1.66, 0.0, CTL)
    assert (a, b) == ("F", "F") and pair_status(a, b) == (False, False)


def test_opposite_sex_swap_is_discordant():
    a, b = sex_call(1.9, 0.0, CTL), sex_call(0.004, 4.5, CTL)
    assert (a, b) == ("F", "M") and pair_status(a, b) == (True, False)


def test_loss_of_y_tumour_is_unverifiable_not_discordant():
    # male patient whose tumour has lost Y: neither signal reaches its floor
    a, b = sex_call(0.001, 0.01, CTL), sex_call(0.002, 3.6, CTL)
    assert (a, b) == ("NC", "M") and pair_status(a, b) == (False, True)


def test_both_high_is_no_call():
    assert sex_call(2.0, 2.0, CTL) == "NC"


def test_weak_but_dominant_y_is_male():
    # tumour-only sample with partial loss of Y (0.09 CP10K) and no XIST
    assert sex_call(0.0, 0.09, CTL) == "M"
