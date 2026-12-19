#!/usr/bin/env python3
"""Generate small synthetic "trap" datasets with known answers.

Passing ordinary tests is not enough: they miss statistical mistakes such as
analysing cells instead of samples, matching samples by position instead of ID,
using the wrong denominator, or letting a spreadsheet-style reader coerce IDs.
The five traps together are under 200 KB, and each comes with `truth.json`, so a test can
check that the project's own code gets the known answer.

Usage:  python tools/make_trap_data.py [--out tests/traps] [--seed 1234]

Traps (one folder each):
  de_known_truth      pseudobulk counts (genes x samples), 4 vs 4, 30 true DE genes
  sample_misalignment the same data with count columns in a different order from
                      the sample sheet -> results must equal de_known_truth
  pseudoreplication   cell-level counts, 3 vs 3 samples, NO group effect but strong
                      sample-to-sample variation -> sample-level methods call ~0 genes,
                      cell-level tests call many (false positives)
  denominator         cell annotations -> per-sample cell-type proportions; QC-failed
                      cells must be excluded from the denominator
  id_roundtrip        a table whose IDs break naive readers ("01" vs "1", "1.0",
                      SEPT1/MARCH1-style gene symbols, "NA", "TRUE") -> must survive
                      read + write unchanged, as strings
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


def nb_counts(rng, mean, dispersion, size):
    """Negative-binomial counts with given mean and dispersion (var = mu + disp*mu^2)."""
    mean = np.asarray(mean, dtype=float)
    r = 1.0 / dispersion
    p = r / (r + mean)
    return rng.negative_binomial(r, p, size=size)


def write(folder: Path, files: dict, truth: dict):
    folder.mkdir(parents=True, exist_ok=True)
    for name, df in files.items():
        df.to_csv(folder / name, sep="\t", index=False)
    (folder / "truth.json").write_text(json.dumps(truth, indent=2, ensure_ascii=False) + "\n")


def de_tables(rng, n_genes=300, n_de=30, n_per_group=4, lfc=1.5):
    genes = [f"G{i:04d}" for i in range(1, n_genes + 1)]
    base = np.exp(rng.uniform(np.log(50), np.log(2000), n_genes))
    samples = [f"S{i:02d}" for i in range(1, 2 * n_per_group + 1)]
    groups = ["ctrl"] * n_per_group + ["case"] * n_per_group
    de_idx = rng.choice(n_genes, n_de, replace=False)
    signs = rng.choice([-1, 1], n_de)
    log2fc = np.zeros(n_genes)
    log2fc[de_idx] = signs * lfc
    size_factors = rng.uniform(0.8, 1.25, len(samples))
    counts = np.zeros((n_genes, len(samples)), dtype=int)
    for j, g in enumerate(groups):
        mu = base * size_factors[j] * (2 ** log2fc if g == "case" else 1)
        counts[:, j] = nb_counts(rng, mu, 0.05, n_genes)
    counts_df = pd.DataFrame(counts, columns=samples)
    counts_df.insert(0, "gene", genes)
    sheet = pd.DataFrame({"sample_id": samples, "group": groups})
    truth = {
        "contrast": "case vs ctrl (log2FC > 0 means higher in case)",
        "de_genes": {genes[i]: float(log2fc[i]) for i in sorted(de_idx)},
        "n_genes": n_genes,
        "expect": {"padj_threshold": 0.1, "min_recall": 0.7, "max_false_discovery_proportion": 0.3},
    }
    return counts_df, sheet, truth


def pseudorep_tables(rng, n_genes=120, n_samples_per_group=3, cells_per_sample=60):
    genes = [f"G{i:04d}" for i in range(1, n_genes + 1)]
    base = np.exp(rng.uniform(np.log(0.5), np.log(8), n_genes))
    cells, meta = [], []
    for s in range(2 * n_samples_per_group):
        sample = f"D{s + 1:02d}"
        group = "ctrl" if s < n_samples_per_group else "case"
        sample_effect = np.exp(rng.normal(0, 0.5, n_genes))  # donor variation, same for both groups
        for c in range(cells_per_sample):
            cid = f"{sample}_c{c:03d}"
            cells.append(nb_counts(rng, base * sample_effect, 0.3, n_genes))
            meta.append((cid, sample, group))
    mat = np.vstack(cells).T
    cell_ids = [m[0] for m in meta]
    counts_df = pd.DataFrame(mat, columns=cell_ids)
    counts_df.insert(0, "gene", genes)
    meta_df = pd.DataFrame(meta, columns=["cell_id", "sample_id", "group"])
    truth = {
        "true_de_genes": [],
        "note": "No group effect exists. Strong donor-to-donor variation makes cell-level tests call many genes.",
        "expect": {"padj_threshold": 0.05, "max_fraction_called": 0.05},
    }
    return counts_df, meta_df, truth


def denominator_tables(rng):
    rows, truth = [], {}
    types = ["T", "B", "Mono"]
    for s, sample in enumerate(["P1", "P2", "P3", "P4"]):
        n = 60 + 20 * s
        probs = rng.dirichlet([3, 2, 1])
        ct = rng.choice(types, n, p=probs)
        qc = rng.random(n) > 0.15  # ~15% fail QC and must not count
        for i in range(n):
            rows.append((f"{sample}_{i:03d}", sample, ct[i], bool(qc[i])))
        kept = ct[qc]
        for t in types:
            truth[f"{sample}|{t}"] = float((kept == t).sum() / len(kept))
    df = pd.DataFrame(rows, columns=["cell_id", "sample_id", "cell_type", "qc_pass"])
    return df, {
        "definition": "proportion = cells of type t in sample s that pass QC / all cells in sample s that pass QC",
        "proportions": truth,
    }


def id_table():
    df = pd.DataFrame({
        "sample_id": ["01", "1", "1.0", "001", "NA", "TRUE", "1e3", " S5"],
        "gene": ["SEPT1", "MARCH1", "DEC1", "OCT4", "NA", "TRUE", "1-Mar", "Sept2"],
        "value": ["0.10", "2", "3.0", "4", "5", "6", "7", "8"],
    })
    return df, {"rule": "every cell must be identical as a string after read + write (no trimming, no type coercion)",
                "n_rows": len(df)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="tests/traps")
    ap.add_argument("--seed", type=int, default=1234)
    a = ap.parse_args(argv)
    out = Path(a.out)
    rng = np.random.default_rng(a.seed)

    counts, sheet, truth = de_tables(rng)
    write(out / "de_known_truth", {"counts.tsv": counts, "sample_sheet.tsv": sheet}, truth)

    shuffled_cols = ["gene"] + list(rng.permutation(counts.columns[1:]))
    sheet_shuffled = sheet.sample(frac=1, random_state=a.seed).reset_index(drop=True)
    write(out / "sample_misalignment",
          {"counts.tsv": counts[shuffled_cols], "sample_sheet.tsv": sheet_shuffled},
          dict(truth, note="Same data as de_known_truth; columns and sheet rows are in different orders. "
                           "Samples must be matched by ID, never by position."))

    pc, pm, pt = pseudorep_tables(rng)
    write(out / "pseudoreplication", {"counts.tsv": pc, "cell_metadata.tsv": pm}, pt)

    dd, dt = denominator_tables(rng)
    write(out / "denominator", {"cells.tsv": dd}, dt)

    it, itruth = id_table()
    write(out / "id_roundtrip", {"table.tsv": it}, itruth)

    total = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"wrote 5 traps to {out}/ ({total / 1024:.0f} KB, seed {a.seed})")


if __name__ == "__main__":
    main()
