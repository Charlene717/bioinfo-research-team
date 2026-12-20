#!/usr/bin/env python
"""Plan amendment 2 - synthetic checks of the five weak points named by the analyst, plus C2 / C7.

SYNTHETIC ONLY: imports the project's analysis/lib functions and feeds them made-up numbers. No file
under results/tables (other than nothing), results/objects or data/ is read. Run from the project root:
    python qc/stats-audit/plan_amend2_code_checks.py > qc/stats-audit/plan_amend2_code_checks.log
"""
import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))

from lib import stats as S          # noqa: E402
from lib import verdicts as V       # noqa: E402
from lib import aim as A            # noqa: E402
from lib import controls_bio as CB  # noqa: E402

USABLE = {"converged": True, "max_abs_beta": 10, "max_se": 5}


def hdr(t):
    print("\n" + "=" * 100 + "\n" + t + "\n" + "=" * 100)


def comp_verdict(**kw):
    base = dict(label_present=True, c5_pass=True, n_used=10, usable_pairs_for_verdict=9,
                p_min_attainable=2 / 2 ** 10, p_min_screen=0.00625, c2_pass=True, c8_pass=True, predicted_sign=1,
                hl=1.0, ci_low=0.3, ci_high=1.7, q_bh=0.01, fdr=0.05, effect_weighted=0.9,
                effect_count_model=0.8, minimal_interesting_effect=0.5, below_mie_note="below MIE")
    base.update(kw)
    return V.verdict_composition(**base)


# ------------------------------------------------------------------------------------------------
hdr("(1) §7.4.1 row 5 'fails to agree' - exact zeros, NaN, MH ties, double disagreement")
cases = {
    "count = 0.0 exactly": dict(effect_count_model=0.0),
    "count = NaN (no usable model)": dict(effect_count_model=float("nan")),
    "count = -inf (MH infinite, opposite)": dict(effect_count_model=float("-inf")),
    "count = +inf (MH infinite, same)": dict(effect_count_model=float("inf")),
    "weighted = 0.0 exactly": dict(effect_weighted=0.0),
    "both disagree": dict(effect_count_model=-0.2, effect_weighted=-0.1),
    "opposite-direction interval, count agrees with HL": dict(hl=-1.0, ci_low=-1.7, ci_high=-0.3,
                                                             effect_weighted=-0.9, effect_count_model=-0.8),
    "opposite-direction interval, count disagrees": dict(hl=-1.0, ci_low=-1.7, ci_high=-0.3,
                                                         effect_weighted=-0.9, effect_count_model=0.3),
    "opposite interval inside floor, count disagrees": dict(hl=-0.2, ci_low=-0.4, ci_high=-0.1,
                                                            effect_weighted=-0.2, effect_count_model=0.1),
    "HL exactly 0, interval (-0.3, 0.3)": dict(hl=0.0, ci_low=-0.3, ci_high=0.3),
}
for name, kw in cases.items():
    print(f"  {name:52s} -> {comp_verdict(**kw)[:2]}")

# MH tie (numerator == denominator) produces log OR exactly 0
pdo = S.paired_logit_differences([
    {"patient": "a", "k_t": 3, "n_t": 50, "k_n": 0, "n_n": 50},
    {"patient": "b", "k_t": 0, "n_t": 50, "k_n": 3, "n_n": 50}])
cm = S.count_model(pdo, USABLE)
print(f"  symmetric 2-pair data -> count model {cm['count_model_used']}, estimate {cm['effect_count_model']!r}, "
      f"sign_of = {V.sign_of(cm['effect_count_model'])}")

# ------------------------------------------------------------------------------------------------
hdr("(2) n_used bookkeeping: zero-in-both vs an exact zero difference with non-zero counts")
pairs = [{"patient": f"p{i}", "k_t": 10 + i, "n_t": 200, "k_n": 4 + i % 3, "n_n": 150} for i in range(7)]
pairs += [{"patient": "zb1", "k_t": 0, "n_t": 80, "k_n": 0, "n_n": 30},     # zero in both
          {"patient": "eq", "k_t": 5, "n_t": 100, "k_n": 5, "n_n": 100},     # identical fraction, not zero
          {"patient": "p9", "k_t": 20, "n_t": 200, "k_n": 6, "n_n": 150}]
pdo = S.paired_logit_differences(pairs)
print(f"  pairs passing inclusion = {pdo.n_pairs_total}; zero-in-both = {pdo.n_pairs_zero_both}; "
      f"code n_used = {pdo.n_used} (plan literal: {pdo.n_pairs_total - pdo.n_pairs_zero_both})")
print(f"  p_min_attainable(code n_used) = {S.p_min_attainable(pdo.n_used):.5f}; "
      f"walsh level = {S.walsh_interval(pdo.diff)['ci_level_exact']:.4f}; "
      f"wilcoxon realised n = {S.wilcoxon_exact(pdo.diff, 1)['n_used']}")
cm_code = S.count_model(pdo, USABLE)
# the count model with only zero-in-both dropped (plan §6 wording)
keep = ~pdo.zero_both
pdo2 = S.PairedDifferences(patients=list(np.array(pdo.patients)[keep]), diff=pdo.diff[keep] + 1e-300 * 0,
                           zero_both=pdo.zero_both[keep], zero_one=pdo.zero_one[keep], k_t=pdo.k_t[keep],
                           n_t=pdo.n_t[keep], k_n=pdo.k_n[keep], n_n=pdo.n_n[keep])
# force the 'eq' pair into the model by building the design by hand through count_model's own path:
pdo2.diff = np.where(pdo2.diff == 0, 1e-12, pdo2.diff)
cm_plan = S.count_model(pdo2, USABLE)
w_code = S.precision_weighted_estimate(pdo)["effect_weighted"]
w_plan = S.precision_weighted_estimate(pdo2)["effect_weighted"]
print(f"  count model beta: code (eq pair dropped) {cm_code['effect_count_model']:.4f} vs zero-in-both-only "
      f"drop {cm_plan['effect_count_model']:.4f}")
print(f"  weighted estimate: code {w_code:.4f} vs zero-in-both-only drop {w_plan:.4f}")
print("  -> only the non-zero-count exact tie differs; sign unaffected here (Minor).")

# required plan case: 10 inclusion-passing pairs, 2 zero-in-both -> n_used 8 -> 7.4.1-2
pairs10 = [{"patient": f"q{i}", "k_t": 5 + i, "n_t": 100, "k_n": 1 + i % 2, "n_n": 90} for i in range(8)]
pairs10 += [{"patient": "z1", "k_t": 0, "n_t": 60, "k_n": 0, "n_n": 25},
            {"patient": "z2", "k_t": 0, "n_t": 40, "k_n": 0, "n_n": 22}]
pd10 = S.paired_logit_differences(pairs10)
v = comp_verdict(n_used=pd10.n_used, p_min_attainable=S.p_min_attainable(pd10.n_used))
print(f"  10 pairs, 2 zero-in-both: n_used = {pd10.n_used} -> {v[:2]}")

# ------------------------------------------------------------------------------------------------
hdr("(3) family-p assembly: a composition target at n_used < 7 enters BH with its computed p")
others = {"R1": 0.04, "R3": 0.04, "R5b": 0.04, "R7": 0.04, "R9": 0.04, "R10": 0.04, "R11": 1.0}
for label, p_r4 in (("R4 untested (p = 1, plan §6/§7.3)", 1.0),
                    ("R4 tested at n_used = 6 (code: p_exact = 0.03125)", 2 / 2 ** 6)):
    fam = ["R1", "R3", "R4", "R5b", "R7", "R9", "R10", "R11"]
    pv = [p_r4 if t == "R4" else others[t] for t in fam]
    q = S.bh_fdr(pv, m_fixed=8)
    print(f"  {label:50s}: q(R1) = {q[0]:.4f}  -> R1 {'passes' if q[0] < 0.05 else 'fails'} q < 0.05")

# ------------------------------------------------------------------------------------------------
hdr("(4) duplicate group ids: mangle_duplicates vs pandas' own mangling, incl. adversarial labels")
for header in (["gene", "S1::Cell_subtype::Unknown", "S1::Cell_subtype::Unknown", "S1::Cell_subtype::Unknown",
                "S1::Cell_type::T cells"],
               ["gene", "S1::x::A", "S1::x::A", "S1::x::A.1"]):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "m.tsv"
        p.write_text("\t".join(header) + "\n" + "\t".join(["G"] + ["1"] * (len(header) - 1)) + "\n")
        pandas_cols = pd.read_csv(p, sep="\t", nrows=0).columns.tolist()[1:]
    ours = A.mangle_duplicates(header[1:])
    print(f"  raw {header[1:]}\n    pandas {pandas_cols}\n    ours   {ours}\n    identical: {pandas_cols == ours}"
          f"; unique: {len(set(ours)) == len(ours)}")

# ------------------------------------------------------------------------------------------------
hdr("(5) trap gate: a PASSED file with pytest_exitstatus = 1 and a fresh mtime")
if True:
    st = ROOT / "qc" / "stats-audit" / "_tmp_plan_amend2_trap_status.tsv"
    st.write_text("trap\tstatus\ttests\ttimestamp_utc\tpytest_exitstatus\n"
                  + "".join(f"{t}\tPASSED\tx\t2020-01-01T00:00:00Z\t1\n"
                            for t in ("de", "de_from_cells", "proportions", "roundtrip")))
    future = time.time() + 3600
    os.utime(st, (future, future))
    cfg = {"tests": {"required_connected_traps": ["proportions", "de", "de_from_cells"]},
           "aim": {"trap_gate": {"status_file": str(st)}}}
    try:
        g = A.check_trap_gate(cfg)
        print(f"  gate ACCEPTED a status file whose pytest run failed (exitstatus 1) and whose timestamp is "
              f"2020: {g['traps']}")
    except SystemExit as e:
        print(f"  gate refused: {e}")
    st.unlink()
print("  note: results/logs/trap_status.tsv is tracked in git; after a clone/checkout its mtime is the checkout "
      "time, so the mtime staleness test cannot tell a committed PASSED from a fresh run.")

# ------------------------------------------------------------------------------------------------
hdr("(6) C2 implementation: lenient 'swap with each other only' and the should-be-absent rank rule")
comps = ["B cells", "Epithelial cells", "Mast cells", "Myeloids", "Stromal cells", "T cells"]
groups = pd.DataFrame({"group_id": [f"S1::Cell_type::{c}" for c in comps], "sample": "S1",
                       "level": "Cell_type", "parent_cell_type": comps, "population": comps,
                       "total_umi": 1_000_000.0, "n_cells": 500})
# pooled CP10K = UMI/100 here. COL1A1: Myeloids 300 > Stromal 200 (should FAIL: swap with Epithelial only)
# MS4A1: B 10, T 0.3 (33-fold below top), others 0.1 -> T ranks 2nd (literal fail at 33-fold separation)
umi = {"CD3D": {"T cells": 8000}, "LYZ": {"Myeloids": 50000, "Epithelial cells": 500},
       "COL1A1": {"Myeloids": 30000, "Stromal cells": 20000},
       "EPCAM": {"Epithelial cells": 4000, "T cells": 30, "Stromal cells": 20},
       "MS4A1": {"B cells": 1000, "T cells": 30, "Myeloids": 10, "Epithelial cells": 10, "Stromal cells": 10,
                 "Mast cells": 10},
       "PTPRC": {"T cells": 3000, "B cells": 2500, "Myeloids": 2500, "Mast cells": 2000}}


def fake_loader(cohort, genes, group_ids=None, chunk_rows=4000):
    cols = list(group_ids)
    df = pd.DataFrame(0.0, index=list(genes), columns=cols)
    for g in genes:
        for c, v in umi.get(g, {}).items():
            df.loc[g, f"S1::Cell_type::{c}"] = float(v)
    return df


CB.load_pseudobulk_genes = fake_loader
aim_cfg = {"controls": {"C2": {"decisive_markers": {"T cells": ["CD3D"], "Myeloids": ["LYZ"],
                                                    "Stromal cells": ["COL1A1"], "Epithelial cells": ["EPCAM"]},
                               "rank_max": {"T cells": "strict", "Myeloids": "strict",
                                            "Stromal cells": "lenient", "Epithelial cells": "lenient"},
                               "should_be_absent": {"T cells": ["LYZ", "EPCAM", "MS4A1"],
                                                    "Myeloids": ["CD3D", "EPCAM", "MS4A1"],
                                                    "Stromal cells": ["EPCAM", "PTPRC"],
                                                    "Epithelial cells": ["PTPRC", "COL1A1"]},
                               "should_be_absent_rank_min": 3}}}
cfg = {"controls": {"C2_marker_rank_max_strict": 1, "C2_marker_rank_max_lenient": 2}}
tabs, summ = CB.c2_marker_sanity("SYN", cfg, aim_cfg, groups)
t = tabs["c2_marker_sanity"]
print(t[["compartment", "gene", "role", "marker_rank", "passes"]].to_string(index=False))
print(f"  -> Stromal COL1A1 rank 2 behind MYELOIDS passes = "
      f"{bool(t[(t.compartment == 'Stromal cells') & (t.gene == 'COL1A1')].passes.iloc[0])} "
      f"(frozen wording: may swap with Epithelial ONLY -> should fail)")
print(f"  -> T cells fail C2 because MS4A1 ranks 2nd at 33-fold below B cells: pass_by_compartment = "
      f"{summ['pass_by_compartment']}")

# ------------------------------------------------------------------------------------------------
hdr("(7) C7 arm median over ALL mapped genes vs over expressed genes (synthetic arm, 1.5x gain)")
rng = np.random.default_rng(20240101)
n = 800
ref = np.where(rng.random(n) < 0.25, rng.lognormal(1.0, 1.0, n), rng.uniform(0, 0.05, n))   # 25 % expressed
tum = ref * 1.5 * rng.lognormal(0, 0.3, n)
lr = np.log2((tum + 1) / (ref + 1))
expressed = ref >= 1.0
print(f"  arm median log2 ratio, all {n} genes: {np.median(lr):.3f} (code; 'deviating' needs >= 0.2)")
print(f"  arm median log2 ratio, {expressed.sum()} genes with reference CP10K >= 1: {np.median(lr[expressed]):.3f}")
print("  -> without an expression filter the arm median is pinned near 0 by non-expressed genes, so the "
      "plan's 'no transcriptomic evidence of aneuploidy' sentence would be produced by construction.")
