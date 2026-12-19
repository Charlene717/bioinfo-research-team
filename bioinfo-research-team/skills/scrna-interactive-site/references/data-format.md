# data.json 怎麼放資料

整份網頁只有一個 JSON，`build.py` 把它直接嵌進 HTML。沒有任何外部請求，
所以離線能開、可以直接當附件寄出去。

## 骨架

```json
{
  "tables": {
    "<表名>": { "cols": ["欄1","欄2",…], "rows": [[…],[…],…] }
  },
  "umap":  { … 見下 … },
  "<其他區塊>": { … }
}
```

- `tables` 底下每一張表就是一個分析輸出的 CSV，欄名照原樣，不要改成中文。
  程式裡用 `T('表名')` 拿 `{cols, rows}`，`objs('表名')` 拿物件陣列。
- 欄位型別保持原樣：數字就是數字，不要變成字串，否則排序會用字典序。
- 缺值用 `null`，不要用 `"NA"` 或 `""`。
- `tables` 以外的區塊（UMAP、細胞通訊、富集…）資料形狀特殊、體積大，各自開一個
  頂層 key，`shell.html` 一開始用 `RAW.<key>` 取。分頁要不要出現就看這個 key 在不在
  （見 `shell.html` 的 `TABS` 過濾）。

## 命名慣例

| 表名 | 內容 |
|---|---|
| `ds_overview` | 資料集 × 細胞數 × 捐贈者數 |
| `celltypes` | 細胞型別清單與細胞數 |
| `donors` | 捐贈者層級的後設資料與品管 |
| `de_<範圍>` | 差異表現結果：`cell_type, gene, log2FC, lfcSE, padj, baseMean` |
| `meta_<基因>` | 跨資料集統合：`cell_type, est, lo, hi, padj, I2, k` |
| `enr_<範圍>` | 富集：`group, db, id, desc, padj, geneID, Count` |
| `comp_<層級>` | 組成：`donor, condition, dataset, <類別>, n, pct` |
| `marker_<層級>` | marker 氣泡圖：`gene, panel, cell_type, mean_z, pct_expr` |

## 檔案大小

嵌進去就是整份下載，所以**資料量要先在 R 端收斂**：

- 差異表現只留 `padj < 0.05` 或 `|log2FC| >= 0.25` 的列；全表留在 CSV 給人下載。
- 富集只留顯著詞條，`geneID` 只留前 15 個基因。
- 逐細胞的東西一律抽樣（見下）。
- 完成後看 `build.py` 印的 MB 數。30 MB 左右瀏覽器還開得動，再大就要再砍。
  真的要全量，就把全表放成 CSV 放在旁邊的 `_analysis_export\` 資料夾，網頁只放摘要。

## UMAP：逐細胞資料的壓縮

六萬顆細胞 × 數十個基因如果用 JSON 數字陣列會是上百 MB，所以座標與表現量都壓成
base64。`shell.html` 裡的 `b64u16`、`b64sparse` 負責解開。

```json
"umap": {
  "n": 60000,
  "x": "<base64 的 Uint16>",          // 座標先線性縮放到 0–65535
  "y": "<base64 的 Uint16>",
  "xmin": -12.3, "xmax": 15.1, "ymin": -9.8, "ymax": 11.4,
  "cats": { "celltype": {"levels": ["AT1","AT2",…], "codes": "<base64 的 Uint8>"} },
  "genes": { "COL1A1": {"idx": "<base64 LEB128 間距>", "val": "<base64 的 Uint8>"} },
  "gmax":  { "COL1A1": 4.82 }
}
```

- 分類欄存成 `levels` ＋ `Uint8` 代碼（超過 256 類就要改 `Uint16`，目前沒有）。
- 基因表現量是稀疏的：只存非零細胞。索引用 LEB128 存**相鄰間距**，值用 `Uint8`
  （先除以該基因的 `gmax` 再乘 255）。沒出現的細胞還原成 0。
- 這樣六萬顆細胞 × 38 個基因大約 6 MB。

**抽樣要分層**：細胞型別 × 條件，每層至少 50 顆。不分層抽樣會讓小的細胞群在圖上消失。
圖註要寫清楚這是抽樣的子集，不是全部細胞。

## 從 R 匯出

分析端寫一支 `export_for_site.R`，把上面每張表寫成 CSV，再用一支 Python 把 CSV 併成
`data.json`。**不要在 R 裡直接組 JSON**——數字精度與 `NA` 的處理很容易出事。

匯出腳本要留在結果資料夾的 `_source/R/` 底下，網頁才重現得出來。
