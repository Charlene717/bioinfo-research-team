# M1 基因集合

## 來源

- **先決定用哪一份集合**：使用者有給檔案就用使用者的；沒有、或網路被擋時，用 `geneset-library`（取得順序：使用者檔案 → 重新下載 → 擴充包 → 內附核心包；內附的是 MSigDB 人類版）：`python3 ../geneset-library/scripts/resolve_genesets.py --out 00_基因集合/ --collections H REACTOME GO_BP`。它會寫出 `geneset_provenance.tsv`（資料庫、版本、日期、sha256、來源層、授權），**放進結果資料夾，並寫進方法文字**；內附版本過舊時會警告，要問使用者要不要換新版。使用者沒有偏好時預設只跑 Hallmark + Reactome + GO BP，其餘資料庫要使用者要求才加（先問）。小鼠版內附前，仍用下面的 msigdbr 做法。KEGG Legacy 與 BioCarta 不內附（授權），要用請使用者自己提供檔案。
- MSigDB 最新版（例：2026.1），資料取自 R 套件 msigdbr 的資料套件 **msigdbrdata**（例：26.1.0）。網路受限時可直接下載它的 `sysdata.rda`：`https://raw.githubusercontent.com/igordot/msigdbdf/main/R/sysdata.rda`。
- 小鼠用 MSigDB 的**小鼠原生集合**（`db_target_species = MM`，MGI 基因符號），不要拿人類集合直接轉大小寫。
- **KEGG** 在 MSigDB 只有人類版（C2 CP:KEGG_LEGACY、CP:KEGG_MEDICUS）：用 babelgene 的人鼠直系同源（HCOP）轉換，只保留至少 3 個資料庫支持的對應（`support_n >= 3`）。babelgene 的 `sysdata.rda`：`https://raw.githubusercontent.com/igordot/babelgene/master/R/sysdata.rda`。
- 小鼠版沒有 C6（致癌特徵）與 PID，不要宣稱有做。

## 預設的資料庫

| 資料庫 | MSigDB 代碼 | 備註 |
|---|---|---|
| Hallmark | MH | 50 組，適合當主圖 |
| Reactome、WikiPathways、BioCarta | M2 CP:* | |
| CGP | M2 CGP | 研究特徵，名稱多半是論文作者名，分類時用資料庫預設 |
| GO BP／CC／MF | M5 GO:* | GO BP 最大（約 7,800 組），跑最久 |
| GTRD | M3 GTRD | 轉錄因子標靶 |
| KEGG Legacy、KEGG Medicus | C2（人）→ 小鼠 | 直系同源轉換 |
| M8 細胞類型特徵 | M8 | **分開跑**（見 M2），不影響其他資料庫的 FDR |

事先指定的重點集合（例如依某篇論文的主題從上列資料庫挑出的幾十組）寫成另一個 gmt，GSEA 時當成獨立的「資料庫」，FDR 只在這幾十組內計算，也不進入主題分類。

## 做法

```bash
Rscript scripts/build_genesets.R msigdbrdata_sysdata.rda babelgene_sysdata.rda 00_基因集合/
```

輸出：每個資料庫一個 `mm_<資料庫>_MSigDB<版本>.Mm.gmt`（KEGG 為 `…Hs_to_mouse.gmt`）與 `geneset_summary.csv`（集合數、中位大小、涵蓋基因數；方法文字的表就從這裡取）。中文環境出現編碼錯誤時前面加 `LC_ALL=C.UTF-8`。

人類資料：把腳本裡的 `_mm` 物件換成 `_hs`、`db_target_species` 換成 HS，KEGG 不必轉換。

## 檢查

- 每個 gmt 的集合數與 `geneset_summary.csv` 一致（用 geneset-library 時，與 `geneset_provenance.tsv` 的 `n_sets` 一致）。
- 基因符號和 DE 表的符號系統相同（例如 GENCODE 的 gene_name）；隨機抽 20 個集合，看與 DE 表的交集比例。
