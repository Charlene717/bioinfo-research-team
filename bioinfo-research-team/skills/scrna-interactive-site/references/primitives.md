# 繪圖元件速查

`shell.html` 與 `charts.js` 已經內建這些元件。全部都**回傳一個 DOM 節點**，自己
`appendChild` 到卡片上；全部用 CSS 變數上色，所以改 `:root` 的色票整份會跟著變。

寬度超過畫面的圖包一層 `wrapScroll(node)`，它會變成可橫向捲動。

## 版面

| 元件 | 用法 | 回傳 |
|---|---|---|
| `card(title, sub)` | 一塊內容 = 一張卡片 | `<section class="card">`，已 append 到 `#app`？**沒有**，要自己 append |
| `h3(parent, text)` | 卡片裡的小標 | `<h3>` |
| `note(parent, text)` | 圖註、警語（灰字小字） | `<p class="note">` |
| `select(options, onchange, value)` | 下拉選單；`options` 可以是 `['a','b']` 或 `[['值','顯示文字'],…]` | `<select>` |
| `labeled(text, node)` | 把選單包上標籤 | `<label>` |
| `legend([[色, 文字], …])` | 色塊圖例 | `<div class="legend">` |
| `wrapScroll(node)` | 包成可橫捲 | `<div class="scrollx">` |
| `tableEl(data, opt)` | 可排序、可篩選的表 | `<div>` |
| `dataPanel(parent, cols, rows, filename, heading)` | 圖底下的「實際數字」＋下載 CSV 鈕 | `<div>` |

`tableEl` 的 `data` 是 `{cols:[…], rows:[[…],…]}`；`opt`：
`cols`（只顯示這幾欄）、`labels`（欄名對照）、`sort`、`desc`、`limit`（預設 600）、
`where`、`cell`（`{欄名: (v,row)=>'<td>…</td>'}`）、`filterMin`（少於幾列就不放篩選框，預設 9）、
`filter:false`（強制不放）。

**每張圖底下都放 `dataPanel`。** 老師會想看數字、會想自己算，圖只是入口。

## 圖

每個元件的 `opt` 都有 `w`／`cw`／`ch`／`padL` 之類的尺寸參數，預設值在程式裡，
不夠寬就調 `padL`（左邊標籤欄）或 `cw`（每格寬）。

| 元件 | 輸入 | 畫出什麼 |
|---|---|---|
| `forest(items, opt)` | `{label, est, lo, hi, sig, dots?, extra?, right?}` | 統合分析森林圖。`sig` 為實心、`right` 是右側加一欄（例如 I²）、`dots` 是各資料集的點。`opt.symlog` 在效果量跨好幾個級距時用；`opt.diamond` 畫菱形（隨機效應匯總） |
| `boxes(groups, opt)` | `{label, values:[…], stats?{mn,q1,med,q3,mx}, group?, color?, sub?, short?}` | 盒鬚圖，一組一盒，點是個別捐贈者。只有五數摘要沒有逐點時放 `stats`；`opt.pair` 讓疾病／對照成對並排 |
| `bars(items, opt)` | `{label, value, color?, extra?}` | 橫條 |
| `stacked(items, keys, opt)` | `items` 每項 `{label, 各 key: 數值}` | 百分比堆疊條（組成圖）。圖例會自動折行 |
| `heat(rowsL, colsL, get, opt)` | `get(row, col) → 數值` | 熱圖。`opt.diverging` 切成雙向色階（紅上藍下） |
| `bubble(rowsL, colsL, get, opt)` | `get(row, col) → {val, size}` | 氣泡圖：顏色＝值、大小＝顯著度或細胞比例 |
| `panelBubble(groups, cols, get, opt)` | `groups` 每組 `{panel, genes:[…]}`、`get(gene, col) → {val, size, extra?}` | marker 氣泡圖，左側有灰底的基因分組欄，欄名斜 55°。給「狀態 marker（平均表現量 z 分數）」這種圖用 |
| `fcGrid(rows, cols, opt)` | `rows` 每列 `{label, values:[…]}` | 方格矩陣，格子裡直接寫 log2FC 數字；`opt.max` 設色階上限，無法檢定的格子畫斜線底紋 |
| `themeGrid(rows, cols, opt)` | `rows` 每列 `{theme, group, groupLabel, cells:[{n, padj, flag}]}` | 主題 × 細胞類的總覽格；格子可點（`opt.onPick`） |
| `volcano(rows, opt)` | `{x, y, label, padj}`（**已經算好**，不是取值函式） | 火山圖，用 canvas 畫，上萬點也不卡 |
| `scatter(pts, opt)` | `{x, y, label?, color?, r?}` | 散點圖；`opt.reg:true` 加一條回歸虛線 |
| `dumbbell(items, opt)` | `{label, a, b}` | 啞鈴圖：一列兩點（對照 vs 疾病）加連線 |
| `slope(pairs, opt)` | `{label, a, b}` | 斜率圖：同一個人前後兩點 |
| `goDot(items, opt)` | `{label, x, size, extra?}` | 富集詞條點圖：x＝−log10 padj、點大小＝基因數 |
| `donut(parts, opt)` | `{k, v, color?}` | 甜甜圈＋右側圖例 |
| `arcNet(nodes, links, opt)` | `nodes:[名稱]`、`links:[{s, t, v}]` | 圓周網路（細胞通訊） |
| `sankey(links, opt)` | `{s, t, v}` | 桑基圖（標註對照、來源 → 去向） |

## 小工具

`T(key)` 拿原始表 `{cols, rows}`；`objs(key)` 拿成物件陣列。
`uniq(a)`、`by(arr, f)`（分組成 Map）、`fmt(v, d)`（數字格式化，很小的 p 值自動轉科學記號）、
`quantile(sorted, q)`、`niceStep(range)`、`esc(s)`、`textW(str, px)`（估字寬，中日韓字算一個全形）。
`hover(el, text)` 掛浮動提示。
