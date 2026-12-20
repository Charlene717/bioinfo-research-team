#!/usr/bin/env python
"""16 - POST-HOC annex for the Aim-1/Aim-2 targets (requested by reviewers after the results were seen).

Run from the project root:
    python analysis/16_aim1_posthoc_annex.py [--aim 1] [--cohort SMC] [--skip-h5ad] [--force]

Everything this script writes is **post hoc, descriptive and nominal**: no threshold is applied, no
multiplicity family is entered, and no verdict, consistency label or control outcome changes. Every row
carries `evidence_level = post hoc (requested by reviewers after results were seen; nominal; changes no
verdict)` beside the amendment-3 `deviation` label.

The checks (G2 domain review "Results review - Aims 1-2"; `docs/stats-audit/round-1.md` Major 3):
  1. `aim<k>_posthoc_spp1_decomposition.tsv` - is the myeloid *SPP1* change a shift in myeloid composition
     or a change within populations? (the R9-style decomposition applied to *SPP1*; concern B1(a))
  2. `aim<k>_posthoc_spp1_positive_cells.tsv` + `aim<k>_posthoc_r4_restricted.tsv` - R4 re-tabulated
     counting only `SPP1+`-labelled cells that carry >= 1 *SPP1* UMI, reported BESIDE (never instead of)
     the primary row, plus the fraction of `SPP1+`-labelled cells with zero *SPP1* UMI per sample and
     class (concern B2). Needs the h5ad; one cohort at a time, sparse, one gene column.
  3. `aim<k>_posthoc_ec_markers.tsv` - tip / sprouting-front (*ESM1*, *APLN*, *ANGPT2*, *NID2*, *PGF*) and
     venular / capillary (*ACKR1*, *SELE*, *PLVAP*, *VWF*) markers per endothelial subtype and class
     (concern A1).
  4. `aim<k>_posthoc_ambient_spp1.tsv` - the `AMBIENT_EPI` score and the *SPP1*:*EPCAM* ratio in the
     myeloid and epithelial pseudobulks of each sample, beside R5b (concern B1(c)).
  5. `aim<k>_posthoc_cd8_decomposition.tsv` - the within-CD8 decomposition of the R9 genes **if** CD8
     subtypes exist in the author labels; in this taxonomy `CD8+ T cells` is itself the finest label, so
     the table records that the check is not possible and why (concern H-3).
  6. `aim<k>_posthoc_spp1_excluded_myeloid.tsv` - the *SPP1* log2FC in a myeloid pseudobulk with the
     `SPP1+` labels removed (round 1, Major 3 / PI question 2).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib import posthoc as PH  # noqa: E402
from lib.aim import analysis_mode, append_decisions, load_cfg, load_groups, load_sample_sheet  # noqa: E402
from lib.common import TABLES, require_root, setup_log  # noqa: E402
from lib.datasets import h5ad_path  # noqa: E402
from lib.tableio import write_table  # noqa: E402

SPP1_LABEL = "SPP1+"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aim", type=int, default=1)
    ap.add_argument("--cohort", default=None)
    ap.add_argument("--contrast", default=None)
    ap.add_argument("--skip-h5ad", action="store_true",
                    help="skip check 2 (the only step that opens the h5ad)")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    require_root()
    log = setup_log(__file__)
    cfg = load_cfg(args.aim)
    mode = analysis_mode(cfg, log=log)        # C6 gate / amendment 3 (exits on STOP)
    aim_cfg = cfg["aim"]
    cohort = args.cohort or str(aim_cfg["cohort"])
    contrast = args.contrast or str(aim_cfg["contrast"])
    np.random.seed(int(cfg["seed"]))
    prefix = f"aim{args.aim}_posthoc"
    out_first = TABLES / f"{prefix}_ambient_spp1.tsv"
    if out_first.exists() and not args.force:
        log.info("%s exists; use --force to recompute", out_first.name)
        return 0
    log.warning("POST-HOC ANNEX: every row written here is descriptive and nominal and changes no verdict, "
                "no consistency label and no control outcome (%s)", PH.EVIDENCE_LEVEL)

    groups = load_groups(cohort)
    sheet = load_sample_sheet()
    n_cpus = int(aim_cfg["estimation"]["de_n_cpus"])
    written = []

    # ---- 1. SPP1 composition vs within, in the myeloid compartment
    dec, comp = PH.spp1_decomposition(cohort, cfg, groups, sheet, contrast)
    if dec.empty:
        log.warning("check 1: no decomposition (too few complete myeloid pairs)")
    else:
        dec = PH.stamp(dec, "SPP1 composition-vs-within decomposition in Myeloids (domain review B1a)")
        comp = PH.stamp(comp, "myeloid subtype composition of each pseudobulk (denominator of check 1)")
        write_table(dec, TABLES / f"{prefix}_spp1_decomposition.tsv")
        write_table(comp, TABLES / f"{prefix}_myeloid_composition.tsv")
        written += [f"{prefix}_spp1_decomposition.tsv", f"{prefix}_myeloid_composition.tsv"]
        med = dec.groupby("gene")["share_composition"].median() if "share_composition" in dec.columns \
            else pd.Series(dtype=float)
        for gene, share in med.items():
            log.info("check 1: %s median share of the change attributable to composition: %.3f", gene, share)

    # ---- 2. R4 restricted to SPP1+ cells that carry SPP1 (h5ad)
    if args.skip_h5ad:
        log.warning("check 2 skipped (--skip-h5ad)")
    else:
        path = h5ad_path(cohort)
        if not path.exists():
            log.warning("check 2 skipped: %s missing", path.name)
        else:
            cells = PH.spp1_positive_cells(cohort, path, SPP1_LABEL, "Myeloids", log=log)
            if cells.empty:
                log.warning("check 2: no SPP1 row in the matrix or no myeloid cell")
            else:
                write_table(PH.stamp(cells, "SPP1+-labelled myeloid cells with and without SPP1 UMI, per "
                                            "sample and class (domain review B2)"),
                            TABLES / f"{prefix}_spp1_positive_cells.tsv")
                written.append(f"{prefix}_spp1_positive_cells.tsv")
                zero = cells[cells["class"].astype(str) == "Normal"]
                log.info("check 2: normal-arm SPP1+ cells with zero SPP1 UMI: %s of %s",
                         int(zero.n_label_cells_zero_umi.sum()), int(zero.n_label_cells.sum()))
                pairs = PH.r4_restricted_pairs(cells, sheet, cohort, contrast)
                rows = []
                for numerator, label in (("n_label_cells_with_umi", "SPP1+ cells with >= 1 SPP1 UMI"),
                                         ("n_label_cells", "all SPP1+-labelled cells (primary definition)")):
                    pr = PH.r4_restricted_pairs(cells, sheet, cohort, contrast, numerator=numerator)
                    st = PH.paired_descriptives(pr, seed=int(cfg["seed"]))
                    rows.append({"cohort": cohort, "target_id": "R4", "contrast": contrast,
                                 "numerator": label, "numerator_column": numerator,
                                 "denominator": "all myeloid cells of the sample", **st})
                write_table(PH.stamp(pd.DataFrame(rows),
                                     "R4 re-tabulated on transcript-carrying SPP1+ cells, reported BESIDE "
                                     "the primary row and never instead of it (domain review B2)"),
                            TABLES / f"{prefix}_r4_restricted.tsv")
                written.append(f"{prefix}_r4_restricted.tsv")
                log.info("check 2: %d pairs available for the restricted re-tabulation", len(pairs))

    # ---- 3. endothelial tip vs venular markers
    ec = PH.ec_marker_table(cohort, groups)
    if ec.empty:
        log.warning("check 3: no endothelial subtype pseudobulk")
    else:
        write_table(PH.stamp(ec, "tip / sprouting-front vs venular / capillary markers in the endothelial "
                                 "subtype pseudobulks (domain review A1)"),
                    TABLES / f"{prefix}_ec_markers.tsv")
        written.append(f"{prefix}_ec_markers.tsv")
        tip = ec[(ec.subtype == "Tip-like ECs") & (ec.marker_group.str.startswith("tip"))]
        if not tip.empty:
            log.info("check 3: median CP10K of the tip markers in `Tip-like ECs`: %.3g",
                     float(tip.cp10k.median()))

    # ---- 4. ambient epithelial load beside R5b
    amb = PH.ambient_spp1_table(cohort, cfg, groups)
    if amb.empty:
        log.warning("check 4: no myeloid / epithelial pseudobulk")
    else:
        write_table(PH.stamp(amb, "AMBIENT_EPI score and SPP1:EPCAM ratio in the myeloid and epithelial "
                                  "pseudobulks, beside R5b (domain review B1c)"),
                    TABLES / f"{prefix}_ambient_spp1.tsv")
        written.append(f"{prefix}_ambient_spp1.tsv")

    # ---- 5. within-CD8 decomposition, if the labels allow it
    cd8_children = groups[(groups.level == "Cell_subtype")
                          & (groups.parent_cell_type.astype(str) == "CD8+ T cells")]
    if cd8_children.empty:
        note = ("not possible with this taxonomy: `CD8+ T cells` is itself a `Cell_subtype` label, so there "
                "is no finer author label inside it and no within-CD8 composition term can be computed from "
                "these pseudobulks. The all-T decomposition (aim1_r9_decomposition.tsv) is the closest "
                "available evidence; a re-clustering of the T-cell compartment (Aim 3d) is what would "
                "answer the question (domain review H-3).")
        write_table(PH.stamp(pd.DataFrame([{"cohort": cohort, "check": "within-CD8 decomposition of the R9 "
                                            "genes", "possible": False, "reason": note}]),
                             "within-CD8 decomposition: not possible with the author labels"),
                    TABLES / f"{prefix}_cd8_decomposition.tsv")
        written.append(f"{prefix}_cd8_decomposition.tsv")
        log.warning("check 5: %s", note)
    else:
        dec8, comp8 = PH.spp1_decomposition(cohort, cfg, groups, sheet, contrast,
                                            gene="CTLA4", parent="CD8+ T cells")
        write_table(PH.stamp(dec8, "within-CD8 decomposition of the R9 genes"),
                    TABLES / f"{prefix}_cd8_decomposition.tsv")
        written.append(f"{prefix}_cd8_decomposition.tsv")

    # ---- 6. SPP1+-excluded myeloid pseudobulk (round 1, Major 3 / PI question 2)
    ex = PH.label_excluded_pseudobulk_de(cohort, cfg, groups, sheet, contrast, n_cpus=n_cpus)
    rows = [{"cohort": cohort, "contrast": contrast, "question": "is R5b only the SPP1+ label?",
             "n_eligible_pairs": int(ex.get("n_pairs", 0)), "patients": ex.get("patients", ""),
             "note": ex.get("note", "")}]
    if not ex["gene_row"].empty:
        g = ex["gene_row"].iloc[0]
        rows[0].update({"gene": "SPP1",
                        "log2FC_excluding_SPP1plus": float(g.get("log2FoldChange", np.nan)),
                        "lfcSE": float(g.get("lfcSE", np.nan)),
                        "ci_low_log2fc": float(g.get("ci_low_log2fc", np.nan)),
                        "ci_high_log2fc": float(g.get("ci_high_log2fc", np.nan)),
                        "baseMean": float(g.get("baseMean", np.nan)),
                        "pvalue_nominal": float(g.get("pvalue", np.nan))})
    write_table(PH.stamp(pd.DataFrame(rows), "SPP1 in a myeloid pseudobulk with the SPP1+ labels removed "
                                             "(post hoc, nominal; round 1 Major 3 / PI question 2)"),
                TABLES / f"{prefix}_spp1_excluded_myeloid.tsv")
    written.append(f"{prefix}_spp1_excluded_myeloid.tsv")
    if not ex["per_sample"].empty:
        write_table(PH.stamp(ex["per_sample"], "per-sample SPP1 UMI in the SPP1+-excluded myeloid "
                                               "pseudobulk"),
                    TABLES / f"{prefix}_spp1_excluded_per_sample.tsv")
        written.append(f"{prefix}_spp1_excluded_per_sample.tsv")

    log.info("post-hoc annex wrote: %s", ", ".join(written))
    append_decisions(args.aim, Path(__file__).name, [
        {"finding": "reviewers asked for five descriptive checks after the results were seen",
         "options": "fold them into the primary tables | a clearly labelled post-hoc annex",
         "choice": "a separate annex; every row carries evidence_level = 'post hoc (requested by reviewers "
                   "after results were seen; nominal; changes no verdict)' and the deviation label",
         "reason": "a post-data check must never be readable as pre-specified evidence (plan §14; "
                   "docs/stats-audit/round-1.md Major 3; docs/domain-review.md)",
         "plan_section": "§14, §7.3"},
        {"finding": "R4 is uninformative because normal-arm SPP1+ cells carry no SPP1 transcript",
         "options": "replace the R4 row | report a restricted re-tabulation beside it",
         "choice": "beside it, never instead of it; the primary R4 row and its verdict are untouched",
         "reason": "the primary definition is pre-registered; the restriction is post hoc (domain review B2)",
         "plan_section": "§7.2 R4"},
        {"finding": "the within-CD8 decomposition the domain review asks for",
         "options": "compute it | state that the taxonomy does not allow it",
         "choice": ("not possible: `CD8+ T cells` is the finest author label"
                    if cd8_children.empty else "computed from the CD8 subtype pseudobulks"),
         "reason": "the decomposition needs sub-labels inside the population (plan §7.2 R9)",
         "plan_section": "§7.2 R9"},
    ])
    log.info("16_posthoc_annex finished for %s", cohort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
