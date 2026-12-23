---
name: geneset-library
description: 提供富集分析與基因集合評分用的基因集合來源（內附 MSigDB 人類核心集合、可選擴充包、固定主題層、來源與授權紀錄）；使用者沒給基因集合資料庫、或網路被擋時使用，也用於新增物種或新版本、替結果表加上固定主題。
---

# 基因集合資料庫（geneset-library）

富集分析、ssGSEA／評分之前，要先有一份**說得出來源與版本**的基因集合。這個 skill 做三件事：
(1) 照固定順序決定用哪一份基因集合，並把來源寫成紀錄；(2) 內附 MSigDB 人類核心集合，沒網路、使用者沒提供時也能跑；
(3) 附一層**固定的主題分類**（來源資料庫自己的階層），讓幾百組結果可以先不看結果就分組。

**不做統計。** GSEA、ORA、FDR、敏感度分析都在 `bulk-enrichment-workflow`；本 skill 只負責「用哪份集合」與「怎麼分組」。

## 內附內容（MSigDB 2026.2.Hs，發布日 2026-10-15，Ensembl 116，基因符號）

核心包放在 `data/human/v2026.2/core/`，每個資料庫一個 gz 檔；CC BY 4.0。

| 資料庫 | 代碼 | 集合數 | 預設跑？ |
|---|---|---|---|
| Hallmark | H | 50 | 是 |
| Reactome | C2:CP:REACTOME | 1,867 | 是 |
| GO Biological Process | C5:GO:BP | 6,905 | 是 |
| GO Cellular Component | C5:GO:CC | 1,094 | 要求才跑 |
| GO Molecular Function | C5:GO:MF | 1,918 | 要求才跑 |
| WikiPathways | C2:CP:WIKIPATHWAYS | 927 | 要求才跑 |
| PID | C2:CP:PID | 196 | 要求才跑 |
| 經典路徑（其餘 19 組） | C2:CP | 19 | 要求才跑 |
| 致癌特徵 | C6 | 189 | 要求才跑 |
| 細胞類型特徵 | C8 | 866 | 要求才跑（**分開跑**，見 `bulk-enrichment-workflow` M2） |
| 3CA 癌細胞 meta-program | C4:3CA | 148 | 要求才跑 |

合計 14,179 組。其餘 19,645 組 CC BY 4.0 的集合（C1、CGP、miRDB、GTRD、HPO、ImmuneSigDB 等）放在**擴充包**
`geneset-library-extended-human-v2026.2.zip`（不隨 plugin 內附；KEGG MEDICUS 在擴充包內另一個資料夾，授權不同）。
**沒有**也不會提供：KEGG Legacy、BioCarta（授權不允許轉發；要用請使用者自己給檔案）。

其他檔案：`geneset_metadata.tsv.gz`（所有可轉發集合的來源欄位與 PMID）、`gene_ids.tsv.gz`（符號 ↔ NCBI gene id，
用來即時轉成 Entrez GMT，不另存第二份）、`hierarchy/`（固定主題層）、`MANIFEST.tsv`（每個檔案的 sha256）、`ATTRIBUTION.md`。
小鼠版（2026.2.Mm）還沒內附，見下方「新增物種或版本」。

## 取得順序（resolution order）

對每個要用的資料庫，依序找，找到就停：

1. **使用者提供的檔案**（`--user-gmt H=檔案.gmt`）。使用者給了就用使用者的，不另外換。
2. **重新下載最新版**：只在網路可用**而且**使用者要最新版時（`--fresh 版本號`；版本號要使用者指定或先查 MSigDB 發布說明，不要猜）。失敗就警告並往下一層，不會悄悄換。
3. **擴充包**：在快取資料夾（`$GENESET_LIBRARY_CACHE`，預設 `~/.cache/geneset-library/`）找 zip，或由 `$GENESET_LIBRARY_EXTENDED_URL` 下載（預設空白，由擁有者以 release 附件發布）。
4. **內附核心包**。

```bash
python3 scripts/resolve_genesets.py --species human --out 00_基因集合/ \
    [--collections H REACTOME GO_BP] [--id-type symbols|entrez] [--user-gmt H=my.gmt] [--fresh 2026.3] [--offline]
python3 scripts/resolve_genesets.py --list        # 目前能取得什麼
```

- 要求的資料庫取不到時，**以非 0 結束並說明原因，不寫任何檔、不用別的集合頂替**。
- 內附檔案會先對 `MANIFEST.tsv` 驗 sha256；不符就拒用。
- 輸出的 `geneset_provenance.tsv` 每個資料庫一列：`collection, species, id_type, msigdb_version, msigdb_date, source_tier, source, sha256_source, sha256_output, n_sets, licence, resolved_utc, age_days, warning`。

**每份分析輸出都要記錄實際用的是哪個來源與版本**：把 `geneset_provenance.tsv` 放進結果資料夾並寫進方法文字（「MSigDB 2026.2.Hs，內附核心包」）。
內附版本比 `--max-age-days`（預設 365 天）舊時，腳本會警告；看到警告要告訴使用者「有可能已有新版，要不要換」，不要自己決定。
使用者提供的檔案，版本與授權工具無從驗證，紀錄裡會標明。

## 預設要跑哪些資料庫

使用者沒有表示偏好時，預設跑 **Hallmark + Reactome + GO BP**，其他資料庫只在使用者要求時才加。
**先用 AskUserQuestion 問使用者**要哪些資料庫、要用哪種主題層（見下節）；使用者沒有回答就照預設進行，並在報告裡寫明「採預設」。
多重檢定要記得：**只有實際跑的資料庫才算進 FDR 的範圍**，不要為了多找結果把整個 MSigDB 都跑一遍。各資料庫適不適合，看 `references/collections.md`。

## 固定主題層

結果很多時要分組，固定層是**來源自己的階層，事先算好、不依結果調整**：

| 資料庫 | 固定層 | 來源 |
|---|---|---|
| Hallmark | 8 個過程類別 | Hallmark 原始論文 Table 1（Liberzon 2015） |
| Reactome | 頂層（與第二層）路徑 | Reactome 的路徑階層（本版**尚未附上**，見下） |
| GO BP／CC／MF | generic GO slim（涵蓋少）＋結構層 `go_top_branch`（面向根節點的子節點，近乎全涵蓋）；顯示預設＝有 slim 用 slim、否則用結構層第 1 層 | GO 編輯版本體 `go-edit.obo` 快照（不是正式發布），`goslim_generic` 標記與 `is_a`／`part_of` |
| 其他 | MSigDB 的（子）資料庫本身 | MSigDB `collection` 表 |

```bash
python3 scripts/annotate_themes.py --results GSEA_全部.csv --set-col gene_set --out GSEA_全部.主題.csv
```

加上 `theme_id, theme_name, theme_layer, …` 欄位，**不刪任何一列**；沒有主題的標 `UNASSIGNED`，並印出未分類的比例（每次都要把這個比例放進報告）。
多個父類別的集合保留全部父類別（`--all-parents`），預設只用 `primary`（規則見 `references/theme-layers.md`）。
**本版的限制**（詳見 `hierarchy/HIERARCHY_SOURCES.tsv`、`HIERARCHY_COVERAGE.tsv`）：Reactome 階層檔當時無法取得，所以 **Reactome 層目前不存在**，Reactome 集合全是 `UNASSIGNED`，直到有人提供 `ReactomePathways.txt` 與 `ReactomePathwaysRelation.txt` 並重跑 `build_library.py --reactome-pathways … --reactome-relation … --reactome-release …`（會記錄兩檔的 sha256 與 Reactome 版本）。GO 的 generic slim 只涵蓋約 27%（BP）／50%（CC、MF），結構層補到 BP 99.4%、CC 與 MF 約 99–100%，但頂層分支大小不均（BP 的 biological regulation 占 38.5%），細節在 `references/theme-layers.md`。

兩層設計（固定層＋專案層）與使用者沒回答時的預設，見 `references/theme-layers.md`。

## 授權與標示

- MSigDB 2022.1 以後採 **CC BY 4.0**：要引用 MSigDB（`ATTRIBUTION.md` 有完整引用）**以及每個資料庫的原始來源**；方法文字寫明版本（「MSigDB 2026.2.Hs」）。
- 排除（不轉發）：KEGG_LEGACY（186 組）、BIOCARTA（292 組）。要用請使用者自己提供檔案，並遵守其授權。
- **KEGG MEDICUS（790 組）**：資料庫內標 CC BY 4.0，但 MSigDB 授權頁寫 CC BY-SA 4.0；本 skill 採較嚴格的讀法，**不放進核心包**，只在擴充包獨立資料夾並附自己的授權聲明。使用時提醒使用者：衍生物再散布要用 CC BY-SA 4.0。
- 這些差異與細節都在 `data/<物種>/<版本>/ATTRIBUTION.md`。

## 新增物種或新版本

每一份內附資料都由同一支腳本重建，不手動整理：

```bash
python3 scripts/fetch_hierarchy_sources.py --out hier_src/        # 取得階層來源並記錄（被擋的會記成失敗，不會中斷）
python3 scripts/build_library.py --species mouse \
    --symbols-gmt msigdb.v2026.2.Mm.symbols.gmt --json msigdb_v2026_2_Mm.json --db msigdb_v2026.2.Mm.db \
    [--entrez-gmt msigdb.v2026.2.Mm.entrez.gmt] --hier-src hier_src/ --extended-out dist/
```

腳本會檢查 GMT／JSON／DB 的集合數一致、以 Entrez GMT 驗證符號轉 ID、套用授權規則、寫出 `MANIFEST.tsv` 與 `ATTRIBUTION.md`；同樣輸入得到完全相同的位元組。
小鼠的核心集合清單（`SPECIES["mouse"]["core"]`）建完要對照資料庫裡的實際資料庫名稱確認。新增後執行 `python3 -m pytest skills/geneset-library/tests`。

## 檔案

```
SKILL.md
scripts/   build_library.py  resolve_genesets.py  annotate_themes.py  fetch_hierarchy_sources.py
references/ collections.md  theme-layers.md
data/<物種>/v<版本>/  core/  gene_ids.tsv.gz  geneset_metadata.tsv.gz  hierarchy/  MANIFEST.tsv  ATTRIBUTION.md
data/sources/         Hallmark 類別表與出處說明
tests/
```
