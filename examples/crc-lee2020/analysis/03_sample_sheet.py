#!/usr/bin/env python
"""03 - Sample sheet (one row per sample) and metadata-mapping document.

Run from the project root:  python analysis/03_sample_sheet.py

Reads only the obs table of results/objects/<COHORT>_counts.h5ad (backed mode; X is not loaded).
Every threshold comes from config/config.yaml (inclusion.*, cohorts.*, controls.C4_compartments).

Outputs
  data/processed/sample_sheet.tsv            committed
  data/processed/metadata-mapping.md         committed
  results/tables/sample_sheet_checks.tsv     sample sheet versus the numbers pinned in config/plan
Exit code 2 if a check against the config FAILS (the sheet is still written so it can be inspected).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lib.common import PROCESSED, TABLES, die, load_config, md_table, require_root, setup_log, slug, utcnow  # noqa: E402
from lib.datasets import COHORTS, DATASETS, h5ad_path, raw_file  # noqa: E402
from lib.matrix import ANNOTATION_COLUMNS, read_annotation  # noqa: E402

CLASS_ORDER = {"Tumor": 0, "Border": 1, "Normal": 2}


def load_obs(cohort: str, log) -> pd.DataFrame:
    import anndata as ad

    p = h5ad_path(cohort)
    if not p.exists():
        die(log, f"{p} missing; run analysis/02_build_h5ad.py first")
    a = ad.read_h5ad(p, backed="r")
    obs = a.obs.copy()
    a.file.close()
    for c in obs.columns:
        if str(obs[c].dtype) == "category":
            obs[c] = obs[c].astype(str)
    return obs


def sample_table(obs: pd.DataFrame, cfg: dict, cohort: str) -> pd.DataFrame:
    inc = cfg["inclusion"]
    excl = set(inc["excluded_subtypes_from_numerator_and_denominator"])
    comps = cfg["controls"]["C4_compartments"]
    epi_label = "Epithelial cells"
    g = obs.groupby("sample", sort=True)
    sheet = g.agg(patient=("patient", "first"), cls=("class", "first"), n_cells=("class", "size"),
                  total_umi=("total_counts", "sum"), median_umi_per_cell=("total_counts", "median"),
                  median_genes_per_cell=("n_genes", "median")).reset_index()
    sheet = sheet.rename(columns={"cls": "class"})
    sheet.insert(0, "cohort", cohort)
    sheet["n_cells_unknown_subtype"] = g["cell_subtype"].apply(lambda s: int((s == "Unknown").sum())).values
    sheet["n_cells_excluded_labels"] = g["cell_subtype"].apply(lambda s: int(s.isin(excl).sum())).values
    ct = pd.crosstab(obs["sample"], obs["cell_type"])
    for c in ct.columns:
        sheet[f"n_ct_{slug(c)}"] = sheet["sample"].map(ct[c]).astype(int)
    unk = pd.crosstab(obs.loc[obs.cell_subtype == "Unknown", "sample"], obs.loc[obs.cell_subtype == "Unknown", "cell_type"])
    exc = pd.crosstab(obs.loc[obs.cell_subtype.isin(excl), "sample"], obs.loc[obs.cell_subtype.isin(excl), "cell_type"])
    for c in ct.columns:
        n_ct = sheet["sample"].map(ct[c]).astype(float)
        n_unk = sheet["sample"].map(unk[c]).fillna(0) if c in unk.columns else pd.Series(0.0, index=sheet.index)
        n_exc = sheet["sample"].map(exc[c]).fillna(0) if c in exc.columns else pd.Series(0.0, index=sheet.index)
        sheet[f"n_unknown_{slug(c)}"] = n_unk.astype(int)
        sheet[f"pct_unknown_{slug(c)}"] = np.where(n_ct > 0, 100 * n_unk / n_ct.replace(0, np.nan), np.nan)
        sheet[f"n_excluded_labels_{slug(c)}"] = n_exc.astype(int)
        sheet[f"n_parent_usable_{slug(c)}"] = (n_ct - n_exc).astype(int)
        sheet[f"pct_excluded_labels_{slug(c)}"] = np.where(n_ct > 0, 100 * n_exc / n_ct.replace(0, np.nan), np.nan)
    sheet["frac_epithelial"] = sheet.get(f"n_ct_{slug(epi_label)}", 0) / sheet["n_cells"]
    cms = obs[obs.cell_subtype.str.startswith("CMS")].groupby("sample").size()
    sheet["n_cells_with_CMS_subtype"] = sheet["sample"].map(cms).fillna(0).astype(int)
    sheet["frac_cells_with_CMS_subtype"] = sheet["n_cells_with_CMS_subtype"] / sheet["n_cells"]
    # thresholds from config
    sheet["passes_min200"] = sheet["n_cells"] >= inc["min_cells_per_sample"]
    cfg_excl = cfg["cohorts"].get(cohort, {}).get("excluded_samples", [])
    sheet["config_excluded_sample"] = sheet["sample"].isin(cfg_excl)
    for c in comps:
        col = f"n_parent_usable_{slug(c)}"
        if col in sheet:
            sheet[f"passes_min20_{slug(c)}"] = sheet[col] >= inc["min_parent_cells"]
            sheet[f"passes_min50_{slug(c)}"] = sheet[col] >= inc["min_parent_cells_sensitivity"]
    return sheet


def add_pairing(sheet: pd.DataFrame) -> pd.DataFrame:
    sheet = sheet.copy()
    cls = sheet.groupby("patient")["class"].apply(set)
    has = lambda p, k: k in cls.get(p, set())  # noqa: E731
    sheet["matched_pair_id"] = [p if (has(p, "Tumor") and has(p, "Normal") and c in ("Tumor", "Normal")) else "NA"
                                for p, c in zip(sheet.patient, sheet["class"])]
    sheet["border_pair_id"] = [p if (has(p, "Border") and has(p, "Normal") and c in ("Border", "Normal")) else "NA"
                               for p, c in zip(sheet.patient, sheet["class"])]
    sheet["complete_triple_id"] = [p if (has(p, "Tumor") and has(p, "Border") and has(p, "Normal")) else "NA"
                                   for p in sheet.patient]
    role = []
    for p, c in zip(sheet.patient, sheet["class"]):
        if c == "Tumor":
            role.append("paired_tumour" if has(p, "Normal") else "tumour_only")
        elif c == "Normal":
            role.append("paired_normal" if has(p, "Tumor") else "normal_unpaired")
        else:
            role.append("border")
    sheet["design_role"] = role

    def elig(p, a, b):
        sub = sheet[sheet.patient == p].set_index("class")
        return bool(a in sub.index and b in sub.index and np.all(sub.loc[a, "passes_min200"]) and np.all(sub.loc[b, "passes_min200"]))
    sheet["pair_eligible_core"] = [elig(p, "Tumor", "Normal") for p in sheet.patient]
    sheet["pair_eligible_border"] = [elig(p, "Border", "Normal") for p in sheet.patient]
    sheet["triple_eligible"] = [elig(p, "Tumor", "Border") and elig(p, "Tumor", "Normal") for p in sheet.patient]
    return sheet


def checks(sheet: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    rows = []

    def add(cohort, name, expected, observed, status=None):
        if status is None:
            status = "PASS" if str(expected) == str(observed) else "FAIL"
        rows.append({"cohort": cohort, "check": name, "expected": expected, "observed": observed, "status": status})

    for c in COHORTS:
        s = sheet[sheet.cohort == c]
        cc = cfg["cohorts"][c]
        add(c, "total cells = expected_cells", cc["expected_cells"], int(s.n_cells.sum()))
        add(c, "n_patients", cc["n_patients"], int(s.patient.nunique()))
        add(c, "samples with class not in {Tumor,Normal,Border}", 0, int((~s["class"].isin(CLASS_ORDER)).sum()))
        add(c, "duplicated sample ids", 0, int(s["sample"].duplicated().sum()))
        add(c, "samples listed in config.excluded_samples that are in the sheet",
            len(cc.get("excluded_samples", [])), int(s.config_excluded_sample.sum()))
        if c == "SMC":
            tum = s[s["class"] == "Tumor"]
            add(c, "n_matched_pairs (Tumor+Normal)", cc["n_matched_pairs"], int(s[s["class"] == "Tumor"].matched_pair_id.ne("NA").sum()))
            add(c, "tumour_only_patients", cc["tumour_only_patients"], int((tum.design_role == "tumour_only").sum()))
            add(c, "SMC samples below min200", "informational", int((~s.passes_min200).sum()), "INFO")
        if c == "KUL3":
            add(c, "below-min200 samples == config.excluded_samples",
                sorted(cc["excluded_samples"]), sorted(s.loc[~s.passes_min200, "sample"]))
            add(c, "n_core_pairs (Tumor+Normal both >= min200)", cc["n_core_pairs"],
                int(s[s["class"] == "Tumor"].pair_eligible_core.sum()))
            add(c, "n_border_pairs (Border+Normal both >= min200)", cc["n_border_pairs"],
                int(s[s["class"] == "Border"].pair_eligible_border.sum()))
            add(c, "n_complete_triples", cc["n_complete_triples"], int(s[s["class"] == "Tumor"].triple_eligible.sum()))
    return pd.DataFrame(rows)


def label_vocab(obs_by_cohort: dict) -> pd.DataFrame:
    rows = []
    for c, o in obs_by_cohort.items():
        t = o.groupby(["cell_type", "cell_subtype"]).size().rename("n").reset_index()
        t.insert(0, "cohort", c)
        rows.append(t)
    return pd.concat(rows, ignore_index=True)


def write_mapping(sheet: pd.DataFrame, vocab: pd.DataFrame, cfg: dict, ann_cols: dict, chk: pd.DataFrame) -> None:
    pops = cfg["populations"]
    excl = cfg["inclusion"]["excluded_subtypes_from_numerator_and_denominator"]
    smc_labels = set(vocab[vocab.cohort == "SMC"].cell_subtype)
    kul_labels = set(vocab[vocab.cohort == "KUL3"].cell_subtype)
    only_smc = sorted(smc_labels - kul_labels)
    only_kul = sorted(kul_labels - smc_labels)
    extra = {c: [x for x in cols if x not in ANNOTATION_COLUMNS] for c, cols in ann_cols.items()}
    any_extra = any(extra.values())
    cls_vals = {c: sorted(sheet[sheet.cohort == c]["class"].unique()) for c in COHORTS}
    L = []
    L.append("# Metadata mapping and label harmonisation\n")
    L.append(f"Generated by `analysis/03_sample_sheet.py` on {utcnow()} (UTC) from the author annotation tables "
             "(`data/raw/GSE132465/*cell_annotation*`, `data/raw/GSE144735/*annotation*`). Do not edit by hand; "
             "change the script and re-run it.\n")
    L.append("## 1. Original columns and where they went\n")
    L.append("| Original column (both GEO tables) | Sample-sheet / h5ad name | Recode |\n|---|---|---|")
    L.append("| `Index` | `barcode` (h5ad obs index) | none; joined 1:1 to the matrix header (control C1) |")
    L.append("| `Patient` | `patient` | none |")
    L.append("| `Sample` | `sample` | none |")
    L.append(f"| `Class` | `class` | case-normalised only; observed values SMC {cls_vals['SMC']}, KUL3 {cls_vals['KUL3']}; "
             "`Tumor` in KUL3 is the tumour core, `Border` is the tumour border (never pooled with core) |")
    L.append("| `Cell_type` | `cell_type` | none (compartment: parent of the composition denominators) |")
    L.append("| `Cell_subtype` | `cell_subtype` | none (author label kept verbatim; harmonisation is a rule applied downstream, see 3) |")
    L.append("| (added) | `cohort` | `SMC` = GSE132465, `KUL3` = GSE144735 |")
    L.append("| (added) | `matched_pair_id` | patient id when the patient has both a Tumor and a Normal sample, else `NA` |")
    L.append("| (added) | `border_pair_id`, `complete_triple_id`, `design_role` | same logic for Border+Normal and Tumor+Border+Normal; `design_role` in {paired_tumour, tumour_only, paired_normal, normal_unpaired, border} |")
    L.append("\nMissing values are written as `NA`. Sample and patient identifiers are the study codes of the "
             "public tables; no recoding.\n")
    L.append("## 2. Clinical variables in the GEO metadata\n")
    if any_extra:
        L.append(f"Columns beyond Index/Patient/Class/Sample/Cell_type/Cell_subtype found in the annotation tables: {extra}. "
                 "Review them before use.\n")
    else:
        L.append("The processed GEO annotation tables carry **no clinical variable** beyond patient, class (tissue) and sample "
                 f"(columns found: SMC {ann_cols['SMC']}; KUL3 {ann_cols['KUL3']}). There is no tumour site, stage, MSI/MMR status, "
                 "sex, age or treatment information in these files, so none is in the sample sheet and none can be "
                 "adjusted for. GEO series-level sample characteristics (series matrix) were not retrieved in this "
                 "step; if they hold more, that would be a new, documented download.\n")
    L.append("## 3. Label harmonisation between the cohorts (as fixed in `docs/study-plan.md` 6, 7.2 and `config: populations`)\n")
    L.append(f"* Composition fractions are computed within the parent `Cell_type`: R1 `{pops['R1']['numerator']}` / `{pops['R1']['denominator_cell_type']}`; "
             f"R4 `{pops['R4']['numerator'][0]}` / `{pops['R4']['denominator_cell_type']}`; R7 `{pops['R7']['numerator']}` / `{pops['R7']['denominator_cell_type']}`.")
    L.append("* **SPP1+**: SMC has a single `SPP1+` label. KUL3 has `SPP1+A` and `SPP1+B`; for the primary R4 target they are "
             "**pooled at the cell level** (A + B cells counted together in the numerator, before the denominator is formed) "
             "and called `SPP1+`. `SPP1+A` alone and `SPP1+B` alone are pre-specified sensitivity rows. The raw labels "
             "stay untouched in `cell_subtype`; the pooled group is built in `analysis/04_pseudobulk.py` "
             "(pseudobulk level `pooled`, population `SPP1+`) and by the analysts for counts.")
    L.append(f"* **Labels excluded from numerators AND denominators** of every composition target: `{excl}`. "
             "`Unknown` exists in both cohorts; `Epithelial cells` (generic) and `Unspecified Plasma` exist in KUL3 only. "
             "Their counts per sample and compartment are sample-sheet columns (`n_unknown_<compartment>`, "
             "`n_excluded_labels_<compartment>`, `pct_excluded_labels_<compartment>`, `n_parent_usable_<compartment>`). "
             "Sensitivity analysis 4 keeps them in the denominator. Nothing is deleted from the data.")
    L.append(f"* Labels present in SMC but not in KUL3: {only_smc}.")
    L.append(f"* Labels present in KUL3 but not in SMC: {only_kul}.")
    L.append("* `Anti-inflammatory` does not exist in SMC, so R6 is *not testable* in SMC (reported as such, not as absence).")
    L.append("* Statements are phrased only against labels present in both cohorts; no pooled SMC+KUL3 model is ever fitted "
             "(cohort = country + centre + batch).\n")
    L.append("## 4. Exclusions and flags in the sample sheet\n")
    flagged = sheet.loc[~sheet.passes_min200, ["cohort", "sample", "n_cells"]]
    L.append(f"Samples below `inclusion.min_cells_per_sample` = {cfg['inclusion']['min_cells_per_sample']} cells "
             "(flagged, **kept** in the sheet, excluded from composition targets downstream):\n")
    L.append(md_table(flagged) if len(flagged) else "_none_")
    L.append("\n`passes_min20_<compartment>` / `passes_min50_<compartment>` use the number of **usable** parent cells "
             "(compartment cells minus excluded labels) against `inclusion.min_parent_cells` / "
             "`min_parent_cells_sensitivity`. If the plan intends all compartment cells (including excluded labels) "
             "the columns `n_ct_<compartment>` allow that reading.\n")
    L.append("## 5. Checks against the numbers pinned in the config\n")
    L.append(md_table(chk))
    (PROCESSED / "metadata-mapping.md").write_text("\n".join(L) + "\n")


def main() -> None:
    require_root()
    log = setup_log(__file__)
    cfg = load_config()
    obs_by, sheets, ann_cols = {}, [], {}
    for c in COHORTS:
        obs = load_obs(c, log)
        obs_by[c] = obs
        s = sample_table(obs, cfg, c)
        sheets.append(s)
        ann_cols[c] = list(read_annotation(raw_file(c, "annotation")).columns)
        log.info("[%s] %d samples, %d cells", c, len(s), int(s.n_cells.sum()))
    sheet = pd.concat(sheets, ignore_index=True)
    # per-cohort pairing (patient ids are unique across cohorts, but keep it explicit)
    sheet = pd.concat([add_pairing(sheet[sheet.cohort == c]) for c in COHORTS], ignore_index=True)
    sheet["_o"] = sheet["class"].map(CLASS_ORDER).fillna(9)
    sheet = sheet.sort_values(["cohort", "patient", "_o"]).drop(columns="_o").reset_index(drop=True)
    first = ["cohort", "patient", "sample", "class", "design_role", "matched_pair_id", "border_pair_id",
             "complete_triple_id", "n_cells", "passes_min200", "config_excluded_sample", "pair_eligible_core",
             "pair_eligible_border", "triple_eligible", "total_umi", "median_umi_per_cell", "median_genes_per_cell"]
    rest = [c for c in sheet.columns if c not in first]
    sheet = sheet[first + rest]
    PROCESSED.mkdir(parents=True, exist_ok=True)
    sheet.to_csv(PROCESSED / "sample_sheet.tsv", sep="\t", index=False, na_rep="NA")
    log.info("wrote data/processed/sample_sheet.tsv: %d rows x %d columns", *sheet.shape)

    chk = checks(sheet, cfg)
    chk.to_csv(TABLES / "sample_sheet_checks.tsv", sep="\t", index=False)
    for _, r in chk.iterrows():
        log.info("CHECK %-5s %-5s %-60s expected=%s observed=%s", r.status, r.cohort, r.check, r.expected, r.observed)
    write_mapping(sheet, label_vocab(obs_by), cfg, ann_cols, chk)
    log.info("wrote data/processed/metadata-mapping.md")
    if (chk.status == "FAIL").any():
        die(log, f"{int((chk.status == 'FAIL').sum())} check(s) against config FAILED; see results/tables/sample_sheet_checks.tsv", code=2)
    log.info("03_sample_sheet finished. Next: python analysis/04_pseudobulk.py")


if __name__ == "__main__":
    main()
