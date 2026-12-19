#!/usr/bin/env python3
"""classify_themes.py — 把顯著集合歸到機制主題（M5）。只供閱讀與整理，不改變任何 NES 或 FDR。

輸入：gsea_prerank.py 的 GSEA_全部.csv（欄位 comparison, database, gene_set, NES, FDR, leading_edge）、
      gmt 資料夾、規則檔（theme_rules_template.py 的格式）。
用法：
  python3 classify_themes.py --gsea GSEA/GSEA_全部.csv --gmt-dir 00_基因集合 --rules theme_rules.py --out 主題分類 \
      [--fdr 0.05] [--exclude-db 論文重點集合]
輸出（--out）：每個集合.csv、主題摘要.csv、代表集合.csv、歸類方式統計.csv、關鍵字專一性.csv
"""
import argparse, glob, importlib.util, os, re
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--gsea", required=True)
ap.add_argument("--gmt-dir", required=True)
ap.add_argument("--rules", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--fdr", type=float, default=0.05)
ap.add_argument("--exclude-db", nargs="*", default=[], help="不分類的資料庫（例如事先指定的重點集合）")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

spec = importlib.util.spec_from_file_location("rules", a.rules)
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
NAME = {t[0]: t[1] for t in R.THEMES}
KW = {t[0]: re.compile(t[3]) for t in R.THEMES if len(t) > 3 and t[3]}
FAM = [(n, re.compile(p), t) for n, p, t in R.FAMILIES]
MAN = {s: (t, why) for s, t, why in R.MANUAL}
DBDEF = getattr(R, "DB_DEFAULT", {})
SKIP = set(getattr(R, "DB_DEFAULT_SKIP_THEMES", ()))
REP_J = getattr(R, "REP_JACCARD", 0.5); REP_MAX = getattr(R, "REP_MAX", 8)


def read_gmt(f):
    return {l.split("\t")[0]: set(g for g in l.rstrip("\n").split("\t")[2:] if g) for l in open(f, encoding="utf-8")}


MEM = {}
for g in glob.glob(os.path.join(a.gmt_dir, "*.gmt")):
    MEM.update(read_gmt(g))

G = pd.read_csv(a.gsea, encoding="utf-8-sig")
G = G[~G.database.isin(a.exclude_db)]
sig = G[G.FDR < a.fdr].copy()
sig["lead"] = sig.leading_edge.fillna("").astype(str).str.split(";")


def classify(name, db, core):
    if name in MAN:
        return MAN[name][0], "人工更正", MAN[name][1]
    if len(core) >= R.FAMILY_MIN_N:
        for fn, pat, t in FAM:
            k = sum(bool(pat.match(x)) for x in core)
            if k >= R.FAMILY_MIN_N and k / len(core) >= R.FAMILY_MIN_FRAC:
                return t, "基因家族", f"{fn}：{k}/{len(core)}"
    if db.startswith("M8"):
        return DBDEF.get(db, "T19"), "資料庫", "M8 細胞類型"
    u = name.upper()
    for t in R.KW_ORDER:
        if t in KW and KW[t].search(u) and not (db in DBDEF and t in SKIP):
            return t, "名稱關鍵字", KW[t].pattern[:60]
    if db in DBDEF:
        return DBDEF[db], "資料庫", f"{db} 預設"
    return "T99", "其他", ""


rows = []
for (db, name), d in sig.groupby(["database", "gene_set"]):
    core = sorted(set(g for le in d["lead"] for g in le if g))
    t, route, why = classify(name, db, core)
    rows.append(dict(database=db, gene_set=name, theme=t, theme_name=NAME.get(t, t), route=route, reason=why,
                     n_comparisons=len(d), min_FDR=d.FDR.min(), core_genes=";".join(core)))
C = pd.DataFrame(rows)
C.to_csv(os.path.join(a.out, "每個集合.csv"), index=False, encoding="utf-8-sig")

M = sig.merge(C[["database", "gene_set", "theme", "theme_name"]], on=["database", "gene_set"])
M["direction"] = M.NES.gt(0).map({True: "up", False: "down"})
(M.groupby(["theme", "theme_name", "comparison", "direction"])
  .agg(n_sets=("gene_set", "size"), mean_NES=("NES", "mean")).reset_index()
  .to_csv(os.path.join(a.out, "主題摘要.csv"), index=False, encoding="utf-8-sig"))
C.groupby(["theme", "theme_name", "route"]).size().unstack(fill_value=0).to_csv(
    os.path.join(a.out, "歸類方式統計.csv"), encoding="utf-8-sig")

# 代表集合：依最小 FDR（同分比 |NES|）排序，與已選集合 Jaccard ≥ REP_J 者略過，最多 REP_MAX
rep = []
best = M.assign(absNES=M.NES.abs()).sort_values(["FDR", "absNES"], ascending=[True, False])
for (t, dr), d in best.groupby(["theme", "direction"]):
    chosen, skipped = [], 0
    for _, r in d.drop_duplicates(["database", "gene_set"]).iterrows():
        s = MEM.get(r.gene_set, set())
        if any(len(s & MEM.get(c, set())) / max(1, len(s | MEM.get(c, set()))) >= REP_J for c in chosen):
            skipped += 1; continue
        chosen.append(r.gene_set)
        rep.append(dict(theme=t, theme_name=NAME.get(t, t), direction=dr, rank=len(chosen), database=r.database,
                        gene_set=r.gene_set, comparison=r.comparison, NES=r.NES, FDR=r.FDR))
        if len(chosen) >= REP_MAX:
            break
    rep.append(dict(theme=t, theme_name=NAME.get(t, t), direction=dr, rank=None, gene_set=f"（略過相似集合 {skipped} 組）"))
pd.DataFrame(rep).to_csv(os.path.join(a.out, "代表集合.csv"), index=False, encoding="utf-8-sig")

# 關鍵字專一性：每個主題的關鍵字在「全部」集合中符合幾組（≤ 3 組的比例高 → 規則是對著本批結果補的）
allnames = [n.upper() for n in MEM]
spec_rows = []
for t, pat in KW.items():
    for alt in pat.pattern.split("|"):
        try:
            rx = re.compile(alt)
        except re.error:
            continue
        spec_rows.append(dict(theme=t, keyword=alt, n_all_sets=sum(bool(rx.search(n)) for n in allnames)))
S = pd.DataFrame(spec_rows)
S.to_csv(os.path.join(a.out, "關鍵字專一性.csv"), index=False, encoding="utf-8-sig")

print(f"顯著集合 {len(C)} 組 → {C.theme.nunique()} 個主題")
print(C.route.value_counts().to_string())
print(f"關鍵字 {len(S)} 個，其中只符合 ≤ 3 組的 {int((S.n_all_sets <= 3).sum())} 個（{(S.n_all_sets <= 3).mean():.1%}）")
