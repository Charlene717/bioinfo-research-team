#!/usr/bin/env python
"""07 - Gene symbol -> chromosome arm table from NCBI gene_info (optional control C7 input).

Run from the project root:  python analysis/07_gene_arm.py

Reads data/reference/Homo_sapiens.gene_info.gz (fetched by 01_download.py). If the file is absent
(download failed) this step records the status and exits 0: control C7 is then dropped and listed as a
limitation (plan 7.0; config reference.gene_to_arm.required = false).

Outputs
  data/processed/gene_to_arm.tsv                 symbol, gene_id, chromosome, map_location, arm
  results/tables/gene_to_arm_summary.tsv         counts of kept / dropped (by reason) and match to each matrix
  results/logs/gene_to_arm_status.txt            AVAILABLE / DROPPED
Rules: empty, ambiguous, multi-arm map_location dropped; symbols that occur in more than one gene_info row
(after the other filters) are dropped as ambiguous; mitochondrial and unplaced entries have no arm.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from lib.common import LOGS, OBJECTS, PROCESSED, TABLES, load_config, require_root, setup_log, utcnow  # noqa: E402
from lib.datasets import COHORTS, gene_info_path  # noqa: E402
from lib.genearm import arm_from_map_location  # noqa: E402


def main() -> None:
    require_root()
    log = setup_log(__file__)
    cfg = load_config()
    status = LOGS / "gene_to_arm_status.txt"
    src = gene_info_path()
    if not src.exists():
        msg = (f"DROPPED {utcnow()}: {src} not available; control C7 is dropped and recorded as a limitation "
               f"(config reference.gene_to_arm.required = {cfg['reference']['gene_to_arm']['required']}).\n")
        status.write_text(msg)
        log.warning(msg.strip())
        return
    gi = pd.read_csv(src, sep="\t", dtype=str, keep_default_na=False, compression="gzip")
    gi.columns = [c.lstrip("#") for c in gi.columns]
    need = ["GeneID", "Symbol", "chromosome", cfg["reference"]["gene_to_arm"]["field"]]
    miss = [c for c in need if c not in gi.columns]
    if miss:
        status.write_text(f"DROPPED {utcnow()}: gene_info lacks columns {miss}\n")
        log.error("gene_info lacks columns %s (found %s); C7 dropped", miss, list(gi.columns))
        return
    loc_col = cfg["reference"]["gene_to_arm"]["field"]
    res = gi[loc_col].map(arm_from_map_location)
    gi["arm"] = [r[0] for r in res]
    gi["reason"] = [r[1] for r in res]
    reasons = gi["reason"].value_counts().to_dict()
    kept = gi[gi.arm.notna()].copy()
    dup = kept.Symbol.duplicated(keep=False)
    n_dup = int(dup.sum())
    kept = kept[~dup]
    out = kept[["Symbol", "GeneID", "chromosome", loc_col, "arm"]].rename(
        columns={"Symbol": "symbol", "GeneID": "gene_id", loc_col: "map_location"})
    out.to_csv(PROCESSED / "gene_to_arm.tsv", sep="\t", index=False)
    rows = [{"item": "gene_info rows", "n": len(gi)}] + \
           [{"item": f"dropped: {k}", "n": v} for k, v in reasons.items() if k != "ok"] + \
           [{"item": "dropped: duplicated symbol among single-arm rows", "n": n_dup},
            {"item": "kept: unique symbol with one arm", "n": len(out)}]
    for c in COHORTS:
        gf = OBJECTS / f"genes_{c}.tsv"
        if gf.exists():
            g = pd.read_csv(gf, sep="\t", dtype=str, keep_default_na=False)
            sym = set(g["original_symbol"])
            rows.append({"item": f"{c}: matrix gene symbols", "n": len(sym)})
            rows.append({"item": f"{c}: matrix symbols with an arm", "n": len(sym & set(out.symbol))})
    pd.DataFrame(rows).to_csv(TABLES / "gene_to_arm_summary.tsv", sep="\t", index=False)
    status.write_text(f"AVAILABLE {utcnow()}: {len(out)} symbols with one arm from {src.name}\n")
    log.info("gene_to_arm: kept %d symbols; summary written", len(out))
    log.info("07_gene_arm finished. Next: python analysis/08_env_record.py")


if __name__ == "__main__":
    main()
