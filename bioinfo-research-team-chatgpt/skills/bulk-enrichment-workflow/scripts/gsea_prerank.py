#!/usr/bin/env python3
"""gsea_prerank.py — 預排序 GSEA（M2）。每個 DE 表 × 每個 gmt 各跑一次，FDR 在每個資料庫內計算。

DE 表需要欄位：symbol、stat（有符號 Wald 統計量）。同一符號保留 |stat| 最大者。
用法：
  python3 gsea_prerank.py --de DE_16h.csv DE_5d.csv --gmt-dir 00_基因集合 --out GSEA \
      [--gmt mm_Hallmark_MSigDB2026.1.Mm.gmt ...] [--seed 20261118] [--perm 1000] [--min 15] [--max 500] \
      [--threads 4] [--drop-genes '^(Rpl|Rps|mt-)'] [--force]
輸出：GSEA/<比較>__<資料庫>.csv（已存在就跳過，可中斷後續跑）、GSEA/GSEA_全部.csv、GSEA/GSEA_摘要.csv
比較名稱＝DE 檔名去掉副檔名（與 DE_ 前綴）；資料庫名稱＝gmt 檔名第一段底線後到 _MSigDB 之前（例：mm_GO_BP_MSigDB… → GO_BP）。
"""
import argparse, glob, os, re, time
import pandas as pd
import gseapy as gp

ap = argparse.ArgumentParser()
ap.add_argument("--de", nargs="+", required=True)
ap.add_argument("--gmt-dir", required=True)
ap.add_argument("--gmt", nargs="*", help="只跑這些 gmt（檔名）；預設資料夾內全部")
ap.add_argument("--out", required=True)
ap.add_argument("--seed", type=int, default=20261118)
ap.add_argument("--perm", type=int, default=1000)
ap.add_argument("--min", type=int, default=15)
ap.add_argument("--max", type=int, default=500)
ap.add_argument("--threads", type=int, default=2)
ap.add_argument("--drop-genes", default=None, help="排序前拿掉符合此正規表示式的基因（M4 敏感度用）")
ap.add_argument("--force", action="store_true")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)


def read_gmt(f):
    return {l.split("\t")[0]: [g for g in l.rstrip("\n").split("\t")[2:] if g] for l in open(f, encoding="utf-8")}


def db_name(f):
    b = os.path.basename(f)
    m = re.match(r"^[a-z]{2}_(.+?)_MSigDB", b)
    return m.group(1) if m else os.path.splitext(b)[0]


gmts = sorted(glob.glob(os.path.join(a.gmt_dir, "*.gmt")))
if a.gmt:
    gmts = [g for g in gmts if os.path.basename(g) in a.gmt]
assert gmts, "找不到 gmt"

for de in a.de:
    cmp = re.sub(r"^DE_", "", os.path.splitext(os.path.basename(de))[0])
    d = pd.read_csv(de, encoding="utf-8-sig").dropna(subset=["stat", "symbol"])
    if a.drop_genes:
        d = d[~d.symbol.astype(str).str.match(a.drop_genes)]
    d = d.loc[d.stat.abs().groupby(d.symbol).idxmax()]
    rnk = d.set_index("symbol").stat.sort_values(ascending=False)
    for g in gmts:
        db = db_name(g)
        out = os.path.join(a.out, f"{cmp}__{db}.csv")
        if os.path.exists(out) and not a.force:
            continue
        t0 = time.time()
        r = gp.prerank(rnk=rnk, gene_sets=read_gmt(g), min_size=a.min, max_size=a.max, permutation_num=a.perm,
                       seed=a.seed, threads=a.threads, outdir=None, no_plot=True, verbose=False).res2d
        r = r.rename(columns={"Term": "gene_set", "NOM p-val": "p", "FDR q-val": "FDR", "FWER p-val": "FWER",
                              "Lead_genes": "leading_edge"})
        r = r[["gene_set", "ES", "NES", "p", "FDR", "FWER", "Tag %", "Gene %", "leading_edge"]]
        for c in ["ES", "NES", "p", "FDR", "FWER"]:
            r[c] = pd.to_numeric(r[c], errors="coerce")
        r.insert(0, "database", db)
        r.insert(0, "comparison", cmp)
        r.sort_values(["FDR", "p"]).to_csv(out, index=False, encoding="utf-8-sig")
        n_up = ((r.FDR < .05) & (r.NES > 0)).sum()
        n_dn = ((r.FDR < .05) & (r.NES < 0)).sum()
        print(f"{cmp:24s} {db:14s} sets={len(r):5d} up={n_up:4d} down={n_dn:4d} [{time.time()-t0:.0f}s]", flush=True)

files = sorted(glob.glob(os.path.join(a.out, "*__*.csv")))
A = pd.concat([pd.read_csv(f, encoding="utf-8-sig") for f in files])
A.to_csv(os.path.join(a.out, "GSEA_全部.csv"), index=False, encoding="utf-8-sig")
S = (A.assign(up=(A.FDR < .05) & (A.NES > 0), down=(A.FDR < .05) & (A.NES < 0))
      .groupby(["comparison", "database"])[["up", "down"]].sum().reset_index())
S.to_csv(os.path.join(a.out, "GSEA_摘要.csv"), index=False, encoding="utf-8-sig")
print(S.to_string(index=False))
