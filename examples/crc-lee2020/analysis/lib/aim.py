"""Shared data access and analysis helpers for the Aim-1 (10-19) and Aim-2 (20-29) scripts.

Nothing here invents a threshold: `load_cfg()` returns the frozen `config/config.yaml` plus the
aim-specific `config/aim-<k>.yaml`, which holds ONLY implementation constants the frozen config does
not define (each one marked `TODO_missing_config_key` there and listed in `docs/deviations-proposed.md`).

Inputs used (built by analysis/01-09, never rebuilt here):
  results/tables/cell_counts_by_sample.tsv          composition numerators / denominators (explicit zeros)
  data/processed/sample_sheet.tsv                   pairs, exclusions, usable parent cells per compartment
  results/tables/pseudobulk_groups_<COHORT>.tsv      pseudobulk group metadata (n_cells, total_umi, flags)
  results/objects/pseudobulk_counts_<COHORT>.tsv.gz  genes x groups raw UMI, group id `<sample>::<level>::<pop>`
"""
from __future__ import annotations

import datetime as dt
import math
from pathlib import Path

import numpy as np
import pandas as pd

from .common import OBJECTS, PROCESSED, ROOT, TABLES, load_config
from .tableio import read_table, read_table_numeric, set_output_labels, write_table

SEP = "::"
EXPECTED_SAMPLE_SHEET = PROCESSED / "sample_sheet.tsv"
CELL_COUNTS = TABLES / "cell_counts_by_sample.tsv"


# --------------------------------------------------------------------------------------
# config
# --------------------------------------------------------------------------------------

def load_cfg(aim: int | None = None) -> dict:
    """Frozen config plus `config/aim-<k>.yaml` under the key `aim` (never overriding frozen keys)."""
    import yaml

    cfg = load_config()
    if aim is not None:
        path = ROOT / "config" / f"aim-{aim}.yaml"
        if not path.exists():
            raise SystemExit(f"ERROR: {path} not found (aim-specific implementation constants)")
        extra = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        # The aim config is mounted under cfg["aim"], so it can never overwrite a frozen key; a key of the
        # same name (e.g. `controls`) is a different namespace and is read as cfg["aim"]["controls"].
        if "aim" in extra and int(extra.get("aim", aim)) != int(aim):
            raise SystemExit(f"ERROR: {path} declares aim {extra['aim']} but was loaded for aim {aim}")
        cfg["aim"] = extra
    return cfg


def utc_date() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


# --------------------------------------------------------------------------------------
# sample sheet, pairs, inclusion
# --------------------------------------------------------------------------------------

def load_sample_sheet() -> pd.DataFrame:
    if not EXPECTED_SAMPLE_SHEET.exists():
        raise SystemExit(f"ERROR: {EXPECTED_SAMPLE_SHEET} missing; run `make data`")
    df = read_table_numeric(EXPECTED_SAMPLE_SHEET)
    for col in ("cohort", "patient", "sample", "class", "design_role"):
        if col not in df.columns:
            raise SystemExit(f"ERROR: sample sheet lacks column {col}")
        df[col] = df[col].astype(str)
    for col in [c for c in df.columns if c.startswith("passes_") or c == "config_excluded_sample"]:
        df[col] = df[col].astype(str).str.lower().isin(("true", "1", "yes"))
    return df


def compartment_key(compartment: str) -> str:
    """'Stromal cells' -> 'Stromal_cells' (the sample-sheet column suffix written by analysis/03)."""
    return str(compartment).replace(" ", "_").replace("+", "plus").replace("/", "_")


def declared_pairs(sheet: pd.DataFrame, cohort: str, contrast: str) -> list[dict]:
    """Declared tumour/border vs matched normal pairs for a cohort.

    contrast: 'tumour_vs_normal' (SMC Tumor, KUL3 core) or 'border_vs_normal' (KUL3 only).
    Returns dicts with patient, sample_case, sample_control, and both members' `passes_min200`.
    """
    s = sheet[sheet.cohort == cohort]
    case_class = "Tumor" if contrast == "tumour_vs_normal" else "Border"
    pair_col = "matched_pair_id" if contrast == "tumour_vs_normal" else "border_pair_id"
    out = []
    for patient, grp in s.groupby("patient", sort=True):
        has_pair = grp[pair_col].astype(str).replace("nan", "NA").ne("NA").any()
        case = grp[grp["class"] == case_class]
        ctrl = grp[grp["class"] == "Normal"]
        if not has_pair or case.empty or ctrl.empty:
            continue
        out.append({"patient": str(patient), "sample_case": str(case["sample"].iloc[0]),
                    "sample_control": str(ctrl["sample"].iloc[0]),
                    "passes_min200_case": bool(case["passes_min200"].iloc[0]),
                    "passes_min200_control": bool(ctrl["passes_min200"].iloc[0])})
    return out


def tumour_only_samples(sheet: pd.DataFrame, cohort: str) -> list[str]:
    """Patients with a tumour but no matched normal (plan §7.2 secondary unpaired arm: 13 SMC patients)."""
    s = sheet[(sheet.cohort == cohort) & (sheet["class"] == "Tumor")]
    return [str(r["sample"]) for _, r in s.iterrows()
            if str(r.get("design_role", "")) == "tumour_only"]


def normal_samples(sheet: pd.DataFrame, cohort: str) -> list[str]:
    s = sheet[(sheet.cohort == cohort) & (sheet["class"] == "Normal")]
    return [str(x) for x in s["sample"]]


# --------------------------------------------------------------------------------------
# composition counts (the ONLY source: results/tables/cell_counts_by_sample.tsv)
# --------------------------------------------------------------------------------------

def load_cell_counts() -> pd.DataFrame:
    if not CELL_COUNTS.exists():
        raise SystemExit(f"ERROR: {CELL_COUNTS} missing; run `make data`")
    df = read_table_numeric(CELL_COUNTS)
    need = {"cohort", "patient", "sample", "class", "cell_type", "cell_subtype", "n_cells"}
    missing = need - set(df.columns)
    if missing:
        raise SystemExit(f"ERROR: {CELL_COUNTS} lacks columns {sorted(missing)}")
    for c in ("cohort", "patient", "sample", "class", "cell_type", "cell_subtype"):
        df[c] = df[c].astype(str)
    df["n_cells"] = df["n_cells"].astype(int)
    return df


def composition_counts(cell_counts: pd.DataFrame, cohort: str, numerator_labels, parent_cell_type: str,
                       excluded_labels, retain_excluded: bool = False) -> pd.DataFrame:
    """Per-sample numerator k and within-compartment denominator N (plan §6, §7.2).

    k  = cells whose `Cell_subtype` is in `numerator_labels` AND whose `Cell_type` is the parent compartment
         (pooled at the CELL level when several labels are given, e.g. KUL3 SPP1+A + SPP1+B).
    N  = all cells of the parent compartment MINUS the excluded labels (`Unknown`, KUL3's generic
         `Epithelial cells`, `Unspecified Plasma`) - unless `retain_excluded` (sensitivity 4), where N is
         all compartment cells.
    Samples with no cells of the compartment appear with N = 0 (explicit zeros are in the input grid).
    """
    sub = cell_counts[(cell_counts.cohort == cohort) & (cell_counts.cell_type == parent_cell_type)].copy()
    if sub.empty:
        return pd.DataFrame(columns=["cohort", "patient", "sample", "class", "k", "n_parent_usable",
                                     "n_parent_all", "n_excluded_labels", "pct_excluded_labels", "N"])
    num = set(str(x) for x in numerator_labels)
    exc = set(str(x) for x in excluded_labels)
    sub["num_cells"] = sub.n_cells.where(sub.cell_subtype.isin(num), 0)
    sub["exc_cells"] = sub.n_cells.where(sub.cell_subtype.isin(exc), 0)
    out = (sub.groupby(["cohort", "patient", "sample", "class"], as_index=False, sort=True)
              .agg(k=("num_cells", "sum"), n_parent_all=("n_cells", "sum"),
                   n_excluded_labels=("exc_cells", "sum")))
    out["n_parent_usable"] = out.n_parent_all - out.n_excluded_labels
    out["pct_excluded_labels"] = np.where(out.n_parent_all > 0,
                                          100.0 * out.n_excluded_labels / out.n_parent_all, np.nan)
    out["N"] = out.n_parent_all if retain_excluded else out.n_parent_usable
    if (out.k > out.N).any():
        bad = out.loc[out.k > out.N, "sample"].tolist()
        raise SystemExit(f"ERROR: numerator exceeds denominator for {bad} (excluded-label rule inconsistent)")
    return out


def composition_counts_labels(cell_counts: pd.DataFrame, cohort: str, numerator_labels,
                              denominator_labels) -> pd.DataFrame:
    """Per-sample k / N where BOTH are explicit `Cell_subtype` label lists (plan §7.0 descriptive
    positive controls: tip-like EC among EC subtypes; IgG+ / (IgG+ + IgA+) plasma). No parent
    compartment is involved, so this is never used for a composition TARGET."""
    sub = cell_counts[cell_counts.cohort == cohort].copy()
    num = set(str(x) for x in numerator_labels)
    den = set(str(x) for x in denominator_labels)
    sub["num_cells"] = sub.n_cells.where(sub.cell_subtype.isin(num), 0)
    sub["den_cells"] = sub.n_cells.where(sub.cell_subtype.isin(den), 0)
    out = (sub.groupby(["cohort", "patient", "sample", "class"], as_index=False, sort=True)
              .agg(k=("num_cells", "sum"), N=("den_cells", "sum")))
    return out


def subtype_counts_in_parent(cell_counts: pd.DataFrame, cohort: str, sample: str, parent_cell_type: str,
                             excluded_labels) -> dict:
    """{Cell_subtype: n_cells} for one sample's parent compartment, excluded labels removed (CLR input)."""
    sub = cell_counts[(cell_counts.cohort == cohort) & (cell_counts["sample"] == sample)
                      & (cell_counts.cell_type == parent_cell_type)]
    exc = set(str(x) for x in excluded_labels)
    return {str(r.cell_subtype): int(r.n_cells) for r in sub.itertuples() if str(r.cell_subtype) not in exc}


# --------------------------------------------------------------------------------------
# pseudobulk access
# --------------------------------------------------------------------------------------

def load_groups(cohort: str) -> pd.DataFrame:
    path = TABLES / f"pseudobulk_groups_{cohort}.tsv"
    if not path.exists():
        raise SystemExit(f"ERROR: {path} missing; run `make data`")
    g = read_table_numeric(path)
    for c in ("group_id", "cohort", "sample", "patient", "class", "level", "parent_cell_type", "population"):
        g[c] = g[c].astype(str)
    for c in ("passes_min20", "passes_min50"):
        if c in g.columns:
            g[c] = g[c].astype(str).str.lower().isin(("true", "1", "yes"))
    # `<sample>::<level>::<population>` is NOT unique: a Cell_subtype label that occurs under several
    # compartments (notably `Unknown`, which exists in every compartment) produces one group per
    # compartment with the same id, and pandas mangles such duplicate matrix columns to `id`, `id.1`, ...
    # `group_id` is therefore replaced by the MATRIX COLUMN KEY (the mangled name) so that one key always
    # addresses one pseudobulk; the original stays in `group_id_raw`.
    g["group_id_raw"] = g["group_id"]
    g["group_id"] = mangle_duplicates(g["group_id"].tolist())
    _validate_group_alignment(cohort, g)
    return g


def mangle_duplicates(names) -> list[str]:
    """Reproduce pandas' duplicate-column mangling: 'A', 'A' -> 'A', 'A.1' (then 'A.2', ...)."""
    seen: dict[str, int] = {}
    out = []
    for n in [str(x) for x in names]:
        k = seen.get(n, 0)
        out.append(n if k == 0 else f"{n}.{k}")
        seen[n] = k + 1
    return out


def _validate_group_alignment(cohort: str, groups: pd.DataFrame) -> None:
    """The groups table and the matrix columns must be in the same order (analysis/04 writes both)."""
    path = OBJECTS / f"pseudobulk_counts_{cohort}.tsv.gz"
    if not path.exists():
        return
    header = pd.read_csv(path, sep="\t", nrows=0).columns.tolist()[1:]
    want = groups["group_id"].tolist()
    if header != want:
        n_shared = sum(1 for a, b in zip(header, want) if a == b)
        raise SystemExit(
            f"ERROR: {path.name} columns do not match results/tables/pseudobulk_groups_{cohort}.tsv "
            f"({len(header)} columns vs {len(want)} group rows, {n_shared} aligned). The pseudobulk matrix "
            f"and its group table must be written in the same order by analysis/04_pseudobulk.py.")


def group_id(sample: str, level: str, population: str) -> str:
    return SEP.join([str(sample), str(level), str(population)])


_MATRIX_CACHE: dict[str, pd.DataFrame] = {}
MAX_CACHE_BYTES = 800_000_000      # ~0.8 GB of int32: SMC needs ~0.19 GB, KUL3 ~0.10 GB at 8 GB RAM


def pseudobulk_cache_clear() -> None:
    _MATRIX_CACHE.clear()


def _cached_matrix(cohort: str, path: Path, header: list, gene_col: str):
    """Hold ONE cohort's pseudobulk matrix in memory (int32) so a script reads the .gz once, not ~15 times.

    Returns None when the matrix would not fit in MAX_CACHE_BYTES, in which case the caller falls back to
    the chunked reader. Only one cohort is kept (docs/compute.md: one heavy step at a time).
    """
    if cohort in _MATRIX_CACHE:
        return _MATRIX_CACHE[cohort]
    try:
        n_genes = len(all_genes(cohort))
    except SystemExit:
        return None
    data_cols = [c for c in header if c != gene_col]
    if n_genes * max(len(data_cols), 1) * 4 > MAX_CACHE_BYTES:
        return None
    df = pd.read_csv(path, sep="\t", index_col=gene_col, keep_default_na=False, na_values=[],
                     dtype={**{c: "int32" for c in data_cols}, gene_col: "str"})
    df.index = df.index.astype(str)
    _MATRIX_CACHE.clear()
    _MATRIX_CACHE[cohort] = df
    return df


def load_pseudobulk_genes(cohort: str, genes, group_ids=None, chunk_rows: int = 4000) -> pd.DataFrame:
    """Raw-UMI pseudobulk rows for the requested genes (genes x groups).

    The cohort's matrix is read ONCE per process and kept as int32 when it fits in `MAX_CACHE_BYTES`
    (SMC ~0.19 GB, KUL3 ~0.10 GB); otherwise the file is streamed in row chunks with only the requested
    columns parsed. A dense cells x genes matrix is never materialised either way (docs/compute.md).
    Missing genes are returned as rows of NaN so a caller can report them by name.
    """
    path = OBJECTS / f"pseudobulk_counts_{cohort}.tsv.gz"
    if not path.exists():
        raise SystemExit(f"ERROR: {path} missing; run `make data`")
    want = [str(g) for g in genes]
    header = pd.read_csv(path, sep="\t", nrows=0).columns.tolist()
    gene_col = header[0]
    if group_ids is not None:
        missing_cols = [c for c in group_ids if c not in header]
        if missing_cols:
            raise SystemExit(f"ERROR: pseudobulk groups not found in {path.name}: {missing_cols[:5]}")
        usecols = [gene_col] + list(dict.fromkeys(group_ids))
    else:
        usecols = None
    cached = _cached_matrix(cohort, path, header, gene_col)
    if cached is not None:
        cols = usecols[1:] if usecols else list(cached.columns)
        sub = cached.loc[cached.index.intersection(want), cols]
        sub = sub[~sub.index.duplicated(keep="first")]
        out = sub.reindex(want).astype(float)
        out.index.name = "gene"
        return out
    frames = []
    for chunk in pd.read_csv(path, sep="\t", usecols=usecols, index_col=gene_col, chunksize=chunk_rows,
                             keep_default_na=False, na_values=[]):
        chunk.index = chunk.index.astype(str)
        hit = chunk.index.intersection(want)
        if len(hit):
            frames.append(chunk.loc[hit])
    found = pd.concat(frames) if frames else pd.DataFrame(columns=usecols[1:] if usecols else [])
    found = found[~found.index.duplicated(keep="first")]
    out = found.reindex(want).astype(float)
    out.index.name = "gene"
    return out


def cp10k(counts: pd.DataFrame, groups: pd.DataFrame, log1p: bool = True) -> pd.DataFrame:
    """CP10K (or log1p-CP10K) of a genes x groups raw-UMI frame, using each group's total UMI."""
    totals = groups.set_index("group_id")["total_umi"].astype(float)
    miss = [c for c in counts.columns if c not in totals.index]
    if miss:
        raise SystemExit(f"ERROR: no total_umi for groups {miss[:5]}")
    t = totals.reindex(counts.columns).to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        v = np.where(t > 0, counts.to_numpy(float) / t * 1e4, np.nan)
    if log1p:
        v = np.log1p(v)
    return pd.DataFrame(v, index=counts.index, columns=counts.columns)


IG_TR_PREFIXES = ("IGH", "IGK", "IGL", "TRAV", "TRBV", "TRGV", "TRDV", "TRAC", "TRBC", "TRGC", "TRDC")
IG_TR_EXEMPT_SETS = ("AMBIENT_IG",)   # the one set whose question IS immunoglobulin (plan §7.1)


def drop_ig_tr(genes, set_name: str = "") -> tuple[list[str], list[str]]:
    """Drop IG / TR V(D)J family members from a scored set (config: scoring.exclude_gene_families).

    Returns (kept, dropped). Sets listed in IG_TR_EXEMPT_SETS are returned unchanged, because the plan
    exempts questions that are about plasma cells / ambient immunoglobulin.
    """
    g = [str(x) for x in genes]
    if set_name in IG_TR_EXEMPT_SETS:
        return g, []
    kept = [x for x in g if not x.upper().startswith(IG_TR_PREFIXES)]
    return kept, [x for x in g if x not in kept]


def score_gene_set(cohort: str, group_ids: list[str], genes: list[str], groups: pd.DataFrame,
                   set_name: str = "") -> dict:
    """Gene-set score per pseudobulk group: mean of per-gene z-scores ACROSS THE GIVEN GROUPS.

    `config: scoring.gene_set_score = mean_of_per_gene_z_scores` on log1p-CP10K pseudobulk, with the
    per-gene values always reported alongside (plan §7.1). The caller chooses `group_ids` so that the
    z-scores are computed across exactly the samples being compared, within compartment.
    Returns {"score": Series indexed by group_id, "expr": genes x groups log1p-CP10K DataFrame,
             "z": genes x groups z-scores, "genes_found": [...], "genes_missing": [...],
             "genes_dropped_ig_tr": [...]}.
    """
    from . import stats as S

    kept, dropped = drop_ig_tr(genes, set_name)
    raw = load_pseudobulk_genes(cohort, kept, group_ids=list(dict.fromkeys(group_ids)))
    missing = [g for g in kept if raw.loc[g].isna().all()]
    expr = cp10k(raw, groups, log1p=True)
    present = [g for g in kept if g not in missing]
    sub = expr.loc[present] if present else expr.iloc[0:0]
    if sub.empty:
        score = pd.Series(np.nan, index=expr.columns, name="score")
        z = sub
    else:
        vals = S.gene_set_score(sub.to_numpy(float).T)        # samples x genes -> one score per group
        score = pd.Series(vals, index=sub.columns, name="score")
        mu = np.nanmean(sub.to_numpy(float), axis=1, keepdims=True)
        sd = np.nanstd(sub.to_numpy(float), axis=1, ddof=1, keepdims=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            zz = np.where(sd > 0, (sub.to_numpy(float) - mu) / sd, 0.0)
        z = pd.DataFrame(zz, index=sub.index, columns=sub.columns)
    return {"score": score, "expr": expr, "z": z, "genes_found": present, "genes_missing": missing,
            "genes_dropped_ig_tr": dropped}


def resolve_gene_set(cfg: dict, name_or_list) -> list[str]:
    """A gene-set NAME from `config: gene_sets`, or an explicit list, -> list of HGNC symbols."""
    if isinstance(name_or_list, str):
        sets = cfg["gene_sets"]
        if name_or_list not in sets:
            raise SystemExit(f"ERROR: gene set {name_or_list!r} not in config: gene_sets")
        return [str(g) for g in sets[name_or_list]]
    return [str(g) for g in name_or_list]


# --------------------------------------------------------------------------------------
# differential expression (PyDESeq2) - plan §7.2
# --------------------------------------------------------------------------------------

_GENES_CACHE: dict[str, list[str]] = {}


def all_genes(cohort: str) -> list[str]:
    """Row names of the cohort's pseudobulk matrix (results/objects/genes_<COHORT>.tsv)."""
    if cohort not in _GENES_CACHE:
        path = OBJECTS / f"genes_{cohort}.tsv"
        if not path.exists():
            raise SystemExit(f"ERROR: {path} missing; run `make data`")
        _GENES_CACHE[cohort] = [str(x) for x in read_table(path, dtype=str)["row_name"]]
    return _GENES_CACHE[cohort]


def gene_filter_params(cfg: dict) -> tuple[int, int]:
    """(min_count, min_samples) parsed from `config: de.gene_filter` ("counts >= 10 in >= 5 samples")."""
    import re

    m = re.search(r"counts\s*>=\s*(\d+)\s*in\s*>=\s*(\d+)", str(cfg["de"]["gene_filter"]))
    if not m:
        raise SystemExit(f"ERROR: cannot parse config de.gene_filter {cfg['de']['gene_filter']!r}")
    return int(m.group(1)), int(m.group(2))


def filter_low_count(counts: pd.DataFrame, min_count: int, min_samples: int) -> pd.DataFrame:
    """`counts >= 10 in >= 5 samples` (config: de.gene_filter), applied to a genes x samples frame."""
    keep = (counts >= float(min_count)).sum(axis=1) >= int(min_samples)
    return counts.loc[keep]


def run_deseq2(counts: pd.DataFrame, metadata: pd.DataFrame, design: str, contrast: list,
               de_cfg: dict, n_cpus: int = 1, quiet: bool = True) -> dict:
    """PyDESeq2 exactly as the plan specifies (plan §7.2, config: de).

    counts: genes x samples RAW UMI (already low-count filtered); metadata indexed by the same samples.
    Size factors and dispersions are estimated on the FULL filtered matrix given here; BH within a gene
    set is applied by the caller afterwards. `refit_cooks=False`, `cooks_filter=False`,
    `independent_filter=False`, unshrunken log2FC.
    Returns {"results": DataFrame indexed by gene, "na_genes": [...], "n_samples": int, "design": str}.
    """
    from pydeseq2.dds import DeseqDataSet
    from pydeseq2.ds import DeseqStats

    if counts.shape[1] != metadata.shape[0]:
        raise SystemExit(f"ERROR: {counts.shape[1]} count columns vs {metadata.shape[0]} metadata rows")
    if list(counts.columns) != list(metadata.index):
        raise SystemExit("ERROR: counts columns and metadata index differ (samples must be matched by ID)")
    cnt = counts.T.astype(int)                     # pydeseq2 wants samples x genes
    dds = DeseqDataSet(counts=cnt, metadata=metadata, design=design,
                       refit_cooks=bool(de_cfg.get("refit_cooks", False)), n_cpus=n_cpus, quiet=quiet)
    dds.deseq2()
    ds = DeseqStats(dds, contrast=list(contrast), cooks_filter=bool(de_cfg.get("cooks_filter", False)),
                    independent_filter=bool(de_cfg.get("independent_filter", False)), quiet=quiet,
                    n_cpus=n_cpus)
    ds.summary()
    res = ds.results_df.copy()
    res.index = res.index.astype(str)
    res["ci_low_log2fc"] = res["log2FoldChange"] - 1.959963985 * res["lfcSE"]
    res["ci_high_log2fc"] = res["log2FoldChange"] + 1.959963985 * res["lfcSE"]
    res["rank_in_full_table"] = res["pvalue"].rank(method="min", na_option="bottom").astype("Int64")
    na_genes = sorted(res.index[res["pvalue"].isna()].tolist())
    return {"results": res, "na_genes": na_genes, "n_samples": int(counts.shape[1]), "design": design}


def set_results(res: pd.DataFrame, gene_set: list[str], na_gene_p: float, fdr: float) -> pd.DataFrame:
    """Per-gene rows for a frozen gene set, with within-set BH over the FULL set size k (round-3 C9).

    A gene absent from `res` or with an NA p enters with p = na_gene_p (1.0): neither up nor down, no
    interval, so the +/-margin clause cannot hold for it.
    """
    from . import stats as S

    rows = []
    for g in gene_set:
        if g in res.index and np.isfinite(res.loc[g, "pvalue"]):
            r = res.loc[g]
            rows.append({"gene": g, "log2FC": float(r["log2FoldChange"]), "lfcSE": float(r["lfcSE"]),
                         "stat": float(r["stat"]), "pvalue": float(r["pvalue"]),
                         "ci_low_log2fc": float(r["ci_low_log2fc"]), "ci_high_log2fc": float(r["ci_high_log2fc"]),
                         "baseMean": float(r["baseMean"]),
                         "rank_in_full_table": (int(r["rank_in_full_table"])
                                                if pd.notna(r["rank_in_full_table"]) else None),
                         "is_na_gene": False})
        else:
            rows.append({"gene": g, "log2FC": np.nan, "lfcSE": np.nan, "stat": np.nan,
                         "pvalue": float(na_gene_p), "ci_low_log2fc": np.nan, "ci_high_log2fc": np.nan,
                         "baseMean": np.nan, "rank_in_full_table": None, "is_na_gene": True})
    df = pd.DataFrame(rows)
    df["q_within_set"] = S.bh_fdr(df["pvalue"].tolist(), m_fixed=len(gene_set))
    df["significant_up"] = (df.q_within_set < fdr) & (df.log2FC > 0) & (~df.is_na_gene)
    df["significant_down"] = (df.q_within_set < fdr) & (df.log2FC < 0) & (~df.is_na_gene)
    return df


def set_rule_outcome(df: pd.DataFrame, n_up_required: int, require_one_of: list | None = None) -> dict:
    """Evaluate a frozen gene-set rule (plan §7.2 / config: de.gene_set_rule_*)."""
    n_up = int(df.significant_up.sum())
    n_down = int(df.significant_down.sum())
    ok = n_up >= int(n_up_required) and n_down == 0
    one_of_ok = True
    if require_one_of:
        one_of_ok = bool(df.loc[df.gene.isin(require_one_of), "significant_up"].any())
        ok = n_up >= int(n_up_required) and one_of_ok
    k = len(df)
    half_down = n_down >= math.ceil(k / 2)
    with np.errstate(invalid="ignore"):
        inside = df.apply(lambda r: (np.isfinite(r.ci_low_log2fc) and np.isfinite(r.ci_high_log2fc)), axis=1)
    return {"n_up": n_up, "n_down": n_down, "set_rule_met": bool(ok), "one_of_required_up": bool(one_of_ok),
            "half_set_down": bool(half_down), "n_genes_with_interval": int(inside.sum())}


def all_intervals_inside(df: pd.DataFrame, margin: float) -> bool:
    """True iff EVERY set gene has a finite 95 % Wald interval inside (-margin, +margin) (plan §7.4.2 row 6).

    An NA gene has no interval, so the clause cannot hold if any gene is NA.
    """
    if df.empty or df.is_na_gene.any():
        return False
    lo = df.ci_low_log2fc.to_numpy(float)
    hi = df.ci_high_log2fc.to_numpy(float)
    if not (np.isfinite(lo).all() and np.isfinite(hi).all()):
        return False
    return bool(np.all(lo > -float(margin)) and np.all(hi < float(margin)))


# --------------------------------------------------------------------------------------
# decision log (one row per analytic choice; rendered into results/summary/aim-<k>.md)
# --------------------------------------------------------------------------------------

DECISION_COLUMNS = ["date", "script", "finding", "options", "choice", "reason", "plan_section"]


def decision_log_path(aim: int) -> Path:
    return TABLES / f"aim{aim}_decision_log.tsv"


def append_decisions(aim: int, script: str, rows: list[dict]) -> Path:
    """Append decision-log rows (idempotent per script: rows of this script are replaced)."""
    path = decision_log_path(aim)
    new = pd.DataFrame([{**{c: "" for c in DECISION_COLUMNS}, **r, "script": script, "date": utc_date()}
                        for r in rows])[DECISION_COLUMNS]
    if path.exists():
        old = read_table(path, dtype=str)
        old = old[old["script"] != script] if "script" in old.columns else old
        new = pd.concat([old, new], ignore_index=True)
    return write_table(new, path)


# --------------------------------------------------------------------------------------
# trap gate (plan §11 task 10 / §9 risk 9): no verdict may be written unless the traps PASSED
# --------------------------------------------------------------------------------------

def trap_status_path(cfg: dict) -> Path:
    """`config: tests.trap_status_file` (frozen by amendment 2; untracked, written by tests/conftest.py)."""
    return ROOT / str(cfg["tests"]["trap_status_file"])


def code_sha256(cfg: dict, root: Path | None = None) -> str:
    """SHA-256 over the files named by `config: tests.trap_gate_hashed_files` (sorted relative paths and
    contents). Written by the test run and recomputed by the gate: a status file from other code fails."""
    import glob
    import hashlib

    base = Path(root) if root is not None else ROOT
    files = set()
    for pattern in cfg["tests"]["trap_gate_hashed_files"]:
        for f in glob.glob(str(base / pattern)):
            if Path(f).is_file():
                files.add(Path(f).resolve())
    h = hashlib.sha256()
    for f in sorted(files, key=lambda x: str(x.relative_to(base.resolve()))):
        h.update(str(f.relative_to(base.resolve())).encode("utf-8"))
        h.update(b"\0")
        h.update(f.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def check_trap_gate(cfg: dict, log=None, root: Path | None = None) -> dict:
    """The trap gate of plan §11 task 10 as completed by amendment 2 (`config: tests.trap_gate_requires`):
    every trap of `tests.required_connected_traps` is PASSED, the test run's `pytest_exitstatus == 0`, and
    the file's `code_sha256` equals the hash of the current code (`tests.trap_gate_hashed_files`).
    Raises SystemExit (non-zero) otherwise - it never warns and continues.
    """
    required = [str(t) for t in cfg["tests"]["required_connected_traps"]]
    path = trap_status_path(cfg)
    if not path.exists():
        raise SystemExit(f"TRAP GATE: {path} not found. Run `make test` first; no verdict may be written "
                         f"while the traps for {required} are unconnected (plan §11 task 10).")
    st = read_table(path, dtype=str)
    need = {"trap", "status", "pytest_exitstatus", "code_sha256"}
    if not need.issubset(st.columns):
        raise SystemExit(f"TRAP GATE: {path} lacks columns {sorted(need - set(st.columns))}; re-run `make test`")
    status = {str(r.trap): str(r.status).upper() for r in st.itertuples()}
    bad = [t for t in required if status.get(t) != "PASSED"]
    if bad:
        raise SystemExit(f"TRAP GATE: traps {bad} are not PASSED (status: "
                         f"{ {t: status.get(t, 'MISSING') for t in bad} }). Plan §11 task 10: a verdict "
                         f"produced while its trap is unconnected or failing is not reportable.")
    exits = set(st["pytest_exitstatus"].astype(str).str.strip())
    if exits != {"0"}:
        raise SystemExit(f"TRAP GATE: the test run that wrote {path.name} did not exit 0 (pytest_exitstatus "
                         f"{sorted(exits)}); every test must pass (amendment 2).")
    hashes = set(st["code_sha256"].astype(str).str.strip())
    now = code_sha256(cfg, root=root)
    if hashes != {now}:
        raise SystemExit(f"TRAP GATE: {path.name} was written for different code (hash {sorted(hashes)[0][:12]}... "
                         f"vs current {now[:12]}...); re-run `make test`.")
    if log:
        log.info("trap gate: %s -> required traps PASSED (%s), exit 0, code hash %s", path.name,
                 ", ".join(required), now[:12])
    return {"traps_connected": True, "trap_status_file": str(cfg["tests"]["trap_status_file"]),
            "traps": ";".join(f"{t}={status[t]}" for t in required), "code_sha256": now}



# --------------------------------------------------------------------------------------
# analysis mode after control C6 (plan §7.0 C6 amendment 3, post-data)
# --------------------------------------------------------------------------------------

DISCOVERY_COHORT = "SMC"     # C6 is defined on the 10 SMC tumour-normal pairs (plan §7.0 C6)
MODE_PREREGISTERED = "preregistered"
MODE_DEVIATION = "deviation_A3"
MODE_STOP = "STOP"


def decide_mode(frozen_pass: bool, amendment3_pass: bool, amendment3_enabled: bool) -> str:
    """Pure: 'preregistered' if the frozen C6 rule passes; 'deviation_A3' if it fails but the post-data
    amendment-3 rule passes and is enabled; otherwise 'STOP'. The frozen failure is never turned into a pass."""
    if bool(frozen_pass):
        return MODE_PREREGISTERED
    if bool(amendment3_enabled) and bool(amendment3_pass):
        return MODE_DEVIATION
    return MODE_STOP


def mode_info(cfg: dict, mode: str) -> dict:
    a3 = cfg["controls"]["C6_amendment3"]
    dev = mode == MODE_DEVIATION
    return {"mode": mode, "deviation": dev,
            "deviation_label": str(a3["deviation_label"]) if dev else "",
            "suffix": str(a3["verdict_rule_id_suffix"]) if dev else "",
            "verdict_preregistered": str(a3["preregistered_verdict"]) if dev else "",
            "verdict_status": "deviation analysis (A3)" if dev else "pre-registered",
            "scorecard_file": str(a3["scorecard_file"])}


def read_c6_status(cohort: str = DISCOVERY_COHORT) -> tuple[bool, bool]:
    """(frozen pass, amendment-3 pass) from results/tables/controls_status_<cohort>.tsv - fail closed."""
    path = TABLES / f"controls_status_{cohort}.tsv"
    if not path.exists():
        raise SystemExit(f"C6 MODE: {path} missing; run analysis/10 first (no target may run before C6)")
    st = read_table_numeric(path)
    c6 = st[st["control"].astype(str) == "C6"]
    if c6.empty or "passes" not in c6.columns:
        raise SystemExit(f"C6 MODE: no C6 row in {path.name}; re-run analysis/10")
    truthy = ("true", "1", "yes")
    frozen = bool(c6["passes"].astype(str).str.lower().isin(truthy).all())
    if "passes_amendment3" in c6.columns:
        a3 = bool(c6["passes_amendment3"].astype(str).str.lower().isin(truthy).all())
    else:
        a3 = False                                   # an old status file can never open the deviation mode
    return frozen, a3


def analysis_mode(cfg: dict, log=None, cohort: str = DISCOVERY_COHORT) -> dict:
    """Decide and ANNOUNCE the analysis mode; call at the top of every script 11-29.

    STOP -> SystemExit(3). Deviation mode -> every results table this process writes gets the column
    `deviation` = `config: controls.C6_amendment3.deviation_label`.
    """
    frozen, a3 = read_c6_status(cohort)
    mode = decide_mode(frozen, a3, bool(cfg["controls"]["C6_amendment3"]["enabled"]))
    info = mode_info(cfg, mode)
    if mode == MODE_STOP:
        msg = ("C6 MODE: STOP - the frozen C6 rule failed and the amendment-3 rule does not permit a deviation "
               "analysis; no target may be computed (plan §7.0 C6, §9 risk 1)")
        if log:
            log.error(msg)
        raise SystemExit(3)
    set_output_labels({"deviation": info["deviation_label"]} if info["deviation"] else {})
    if log:
        if info["deviation"]:
            log.warning("ANALYSIS MODE: %s - pre-registered result = %s; everything below is a POST-DATA "
                        "deviation analysis (%s), rule ids suffixed %s", mode, info["verdict_preregistered"],
                        info["deviation_label"], info["suffix"])
        else:
            log.info("ANALYSIS MODE: %s (frozen C6 passed)", mode)
    return info
