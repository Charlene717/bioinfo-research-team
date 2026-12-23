---
name: bulk-enrichment-workflow
description: Bulk RNA-seq 富集分析與結果統整的模組化流程：建立基因集合、預排序 GSEA、候選基因 ORA、敏感度分析（全域 BH、CAMERA）、把數百個顯著集合歸成機制主題並畫主題關聯，以及方法文字與交付。做完差異表現後要跑富集、統整大量 GSEA 結果、寫富集的方法段落，或使用者問「pathway 太多怎麼整理」時使用。
---

# Bulk RNA-seq 富集分析與統整流程

差異表現（DESeq2 等）做完之後，到「把富集結果整理成可以報告的主題」為止的整套做法。各步驟是**獨立模組**：先和使用者確認要哪些模組，再只讀那幾個模組的說明檔。共用的規則寫在本檔，每個模組都要遵守。

這套流程原本是為「沒有 DEG、但 GSEA 有數百組顯著集合」的資料發展出來的，所以特別重視「集合層次的結論要保守解讀」與「分類只是整理、不是檢定」。

## 第 0 步：確認輸入與要跑的模組

先確認這些，缺什麼就用 AskUserQuestion 問（不要用文字列一串問題）：

| 項目 | 要確認的事 |
|---|---|
| 差異表現結果 | 每項比較一個表，至少有基因 ID、基因符號、`stat`（有符號 Wald 統計量）、`log2FoldChange`、`pvalue`、`padj`；記下 DESeq2 版本、設計式、取的係數、過濾條件 |
| 物種 | 小鼠／人類／其他（決定基因集合來源與直系同源轉換） |
| 比較有幾項 | 例如時間點各自比較、合併模型（處理係數＋時間係數）、交互作用；每一項都會各跑一次 |
| DEG 數 | 有 DEG → ORA 用 DEG；沒有 DEG → ORA 只能用候選基因（未校正），必須標成探索性 |
| 有沒有事先指定的重點集合 | 例如依某篇論文的主題選出的集合；它們要單獨算 FDR |
| 輸出語言 | 中文、英文或中英兩版（英文版用英文檔名） |

接著用 AskUserQuestion（multiSelect）讓使用者勾選模組。預設建議：M1 + M2 + M5 + M7；沒有 DEG 時加 M3；要投稿或結果很多時加 M4、M6。

| 模組 | 做什麼 | 說明檔 |
|---|---|---|
| M1 基因集合 | 決定來源（`geneset-library`：使用者檔案 → 下載 → 擴充包 → 內附核心）並記錄版本；或從 MSigDB 建 gmt（物種原生集合＋KEGG 直系同源轉換＋M8 細胞類型） | `references/m1_gene_sets.md`、`scripts/build_genesets.R`、skill `geneset-library` |
| M2 預排序 GSEA | gseapy prerank，依 Wald 統計量排序，FDR 在各資料庫內計算 | `references/m2_gsea_prerank.md`、`scripts/gsea_prerank.py` |
| M3 ORA | 超幾何檢定（同 clusterProfiler enricher 的算法），背景＝實際檢定的基因 | `references/m3_ora.md` |
| M4 敏感度分析 | 全域 BH、limma CAMERA、移除核糖體／粒線體基因重跑 | `references/m4_sensitivity.md` |
| M5 機制主題分類 | 固定層（來源階層）＋可選的專案層（事先寫的規則）；選代表集合 | `references/m5_theme_classification.md`、`scripts/classify_themes.py`、`scripts/theme_rules_template.py` |
| M6 主題關聯 | 主題的核心 leading-edge 基因 → Jaccard 網絡 → 模組；可選與網絡分群（EnrichmentMap 式）比較 | `references/m6_theme_links.md` |
| M7 報告與方法文字 | 結果表、圖、方法段落（中英）、軟體版本表、交付前檢查 | `references/m7_reporting.md` |

## 共用規則（每個模組都適用）

1. **數字只從結果檔來**。簡報、文件、訊息裡的集合數、NES、FDR 都由程式從結果表讀出，不手打、不憑記憶。
2. **固定可重現**：置換固定隨機種子；記錄每個輸入檔的 MD5、軟體與資料庫版本（MSigDB 版本、msigdbrdata 版本）；基因集合的來源層、版本與 sha256 用 `geneset-library` 的 `geneset_provenance.tsv`。
3. **FDR 的範圍要寫清楚**：GSEA 的 FDR 在「每個資料庫內」計算；事先指定的重點集合另外算；額外加入的資料庫（例如 M8）分開跑，不影響其他資料庫的 FDR。
4. **方向的定義寫清楚**：NES > 0 是「比較組（例如處理組）較高」；交互作用的正值是「後一時間點的處理效應比前一時間點更正」，不等於上調。
5. **沒有 DEG 時**：不要宣稱任何單一基因改變；候選基因（例如 p < 0.05 且 ≥ 1.5 倍）一律標「未經多重檢定校正」，並建議用隨機分組對照評估雜訊。
6. **分類與關聯只供閱讀**：不改變 NES、FDR；如果規則是對著這批結果逐步補的，要在方法與限制裡照實寫，不能說成事先訂定。
7. **不動使用者的檔案**：輸出寫到新的版本資料夾；要改既有檔先備份（有 backup-before-edit skill 就照它）。
8. **交付內容**不出現 AI 字眼、內部版本號、內部分析代號；分析名稱用使用者定的正式名稱。

## 模組之間的資料流

```
DE 結果表（每項比較）──► M2 GSEA ──► GSEA 全結果表 ──► M5 主題分類 ──► M6 主題關聯 ──► M7 報告
          │                 ▲              │
          ├──► M3 ORA        │              └──► M4 敏感度（全域 BH）
M1 基因集合 ─────────────────┘   DE 計數 ──► M4 CAMERA
```

每個模組的輸出欄位固定，下一個模組直接讀：GSEA 全結果表的欄位是 `比較, 資料庫, 基因集, ES, NES, p, FDR, leading_edge`（英文版：`comparison, database, gene_set, …`）。

## 要擴充成別種流程時

這個 skill 採「共用規則＋可選模組」的結構。要加新方法（例如 fgsea、GSVA／ssGSEA、decoupler 的通路活性、單細胞 pseudobulk 的富集），新增一個 `references/mN_*.md`，在上面的模組表加一列，並寫明它的輸出如何接到 M5–M7。只有在**輸入資料的型態完全不同**（例如單細胞層次、空間轉錄體）或**對象不同**（例如要發展成獨立的方法工具）時，才另開一個 skill。
