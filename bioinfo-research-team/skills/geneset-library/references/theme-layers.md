# 主題分類：固定層與專案層

幾百組顯著集合很難讀，所以要分組。分組本身**只是整理，不是檢定**，不改變任何 NES 或 FDR。
這裡的設計是兩層，目的是讓「分組」不被結果牽著走。

## 兩層

| | 固定層（FIXED） | 專案層（PROJECT） |
|---|---|---|
| 內容 | 來源資料庫**自己的階層**：Hallmark 的 8 個過程類別、Reactome 頂層／第二層、GO generic slim、其他資料庫的（子）資料庫 | 針對這個研究問題的主題，由**領域專家寫** |
| 何時決定 | 本 skill 事先算好（`hierarchy/`），與任何結果無關 | **看結果之前**寫好，版本控管 |
| 主題數 | **不預先規定**，來源有幾個就幾個 | 任意個，依研究問題 |
| 可否依結果調整 | **不可以** | 看到結果後才改的，必須標成「結果產生後修改（post-output）」，**新舊兩版都保留** |
| 工具 | `scripts/annotate_themes.py` | `bulk-enrichment-workflow` 的 `classify_themes.py`＋規則檔（關鍵字規則仍是專案層的工具） |

## 怎麼用

1. **問使用者**（AskUserQuestion）：要用哪些資料庫、要用哪一層（只用固定層／固定層＋專案層）。
2. **使用者沒有回答的預設**：固定層，加上一個針對本研究特別關注事項的專案層（專案層由領域專家在看結果前寫成規則檔）。
3. 兩層**並排呈現**，不要只挑看起來比較好的那一層。
4. **每次都印出並報告「未分類（UNASSIGNED）」的比例**，分資料庫列出。比例高就直說：固定層是粗的、可能涵蓋不到。
5. 規則檔若在看過結果後才補，方法裡寫「分類規則依本資料的結果逐步建立，並非事先訂定」，保留每一版（沿用 `bulk-enrichment-workflow` M5 的揭露規則）。

## 固定層的規則（`hierarchy/` 的來源與選擇）

欄位：`standard_name, collection, layer_level, theme_id, theme_name, is_primary, source, source_version`。每個集合都出現，即使沒有主題（`theme_id = UNASSIGNED`）。

- **Hallmark**：8 個過程類別取自原始論文 Table 1（Liberzon 2015, Cell Syst, PMC4707969）。取得方式與驗證程度見 `data/sources/hallmark_process_categories.SOURCE.txt`（兩次網頁讀取一致，名稱對照過資料庫，**尚未人工對照印刷版**）。
- **Reactome**：第 1 層＝頂層路徑（無父節點）、第 2 層＝頂層的子路徑中，屬於該集合路徑的祖先（或本身）者。**多個父類別的集合保留全部父類別**（每個集合 × 父類別一列）。
  `primary` 規則：第 1 層取距離最近（邊數最少）的頂層路徑，同距離取編號最小者；第 2 層在該頂層之下取最近的第二層路徑（同距離取編號最小）。
  集合的 R-HSA 編號不在目前 Reactome 版本中，則標 `UNASSIGNED` 並列在 `unmapped.tsv.gz`。（本版 Reactome 階層檔無法取得，尚未產生；腳本與測試已備妥。）
- **GO**（兩個固定層，來源都是 GO 編輯版本體 `go-edit.obo` 的快照，不是有日期的正式發布，已記錄 sha256；同一份檔案、同一份 `is_a`／`part_of` 祖先）：
  - `go_slim_generic`：取 `goslim_generic` 標記的詞中**最具體**者（排除其他命中詞的祖先與三個根節點），限同一面向；`primary`＝距離最近，同距離取編號最小。涵蓋：BP 27%、CC 50%、MF 50%（slim 很粗，細節集合找不到對應）。
  - `go_top_branch`（結構層，近乎全涵蓋）：第 1 層＝集合的 GO 詞的祖先（含自身）中、屬於面向根節點的直接子節點者（BP 20 個、CC 2 個、MF 26 個主題）；第 2 層＝這些子節點的直接子節點中屬於祖先者。多個父類別全部保留。`primary`＝從該詞走到該分支的**僅 is_a 路徑數最多**者（只靠 part_of 到達的記 0），同數取邊數最少，再同則取編號最小；第 2 層在 primary 第 1 層之下用同樣規則。
    編輯版檔案缺少推理機補上的 is_a（有邏輯定義的詞只寫 `intersection_of`），所以這一層把 `intersection_of` 的 genus 當成 is_a 父節點（slim 層沒有這樣做）。
    過時（obsolete）的 GO 編號：有 `replaced_by` 就用它，沒有時若只有一個 `consider` 就用它，替換紀錄在 `go_obsolete_resolution.tsv`（22 個 replaced_by、17 個 consider）；其餘 44 個（BP）無法解決，標 `UNASSIGNED` 並列在 `unmapped.tsv.gz`。
  - **讀者一定要看到的性質**：頂層分支大小極不均。BP 第 1 層：biological regulation 占 primary 的 38.5%、cellular process 34.3%，兩者合計約四分之三；CC 第 1 層只有 2 個主題（cellular anatomical structure 50.3%、protein-containing complex 49.7%）；MF：catalytic activity 34.5%、binding 33.8%。第 2 層在這份檔案上**過碎**（BP 3,117 個主題、中位數 1 組；CC 365、MF 432），因為缺推理機的階層讓許多詞直接掛在頂層分支下；不建議用第 2 層做顯示。完整分布在 `hierarchy/go_top_branch_summary.tsv`。
  - **顯示用的預設（不依任何結果調整）**：`slim_else_top`——該集合有 slim 主題就用 slim，沒有就用 `go_top_branch` 第 1 層；`theme_layer` 欄標示用的是哪一層，報告要說明兩層各占幾組。理由：slim 的主題較有資訊量但涵蓋少，結構層涵蓋近乎全部但太粗。BP 若要用結構層，要同時寫出兩大分支占比。可用 `annotate_themes.py --go-layer slim|top_branch|slim_else_top` 改選；先決定、再看結果。
- **其他資料庫**：資料庫本身（含上層，例如 C2 → C2:CP → C2:CP:REACTOME）。

## 解讀時要寫出來的限制

- 固定層只回答「這組結果落在來源分類的哪裡」，不保證與你的研究問題相關。
- 一個集合可能屬於多個主題；彙總主題層級的數量時要說明用的是 `primary` 還是全部父類別。
- 未分類比例高的資料庫，不要拿主題統計做結論。
