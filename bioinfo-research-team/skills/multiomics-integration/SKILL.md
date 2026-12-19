---
name: "multiomics-integration"
description: "兩層體學（如 DNA 甲基化陣列＋bulk RNA-seq）的組別比較與整合分析，從樣本對齊、純度、各層差異、cis／集合／MOFA 整合到三欄比較與中英簡報交付；不限專案。"
---

# 兩層體學整合分析（通用版）

## 適用範圍
兩組樣本（以下稱「組 A」對「組 B」）同時有兩層體學，要回答三個問題：
1. 兩層各自找到什麼？
2. 兩層共同找到什麼？
3. 這些結論是否只是組織組成（純度）造成的？

主例是 DNA 甲基化陣列（Illumina EPIC／450K）＋bulk RNA-seq。換成其他兩層（蛋白體＋RNA、CNV＋RNA…）時，把各層的前處理與差異分析換掉即可，整合與交付部分不變。

**不重複的規則另見**：簡報版面見 `bilingual-academic-deck`；資料夾排法見 `research-folder-layout`；動既有檔案前的備份見 `backup-before-edit`。

---

## 0. 工具清單（含版本與用途）

版本為實際跑過的組合；換版本時要在簡報的軟體頁註明。

### 統計與生資（R）
| 工具 | 版本 | 用途 | 關鍵設定 |
|---|---|---|---|
| R | 4.3.3 | 執行環境 | 讀中文檔名要 `LC_ALL=C.UTF-8` |
| DESeq2 | 1.42.0 | RNA 差異表現 | 中位數比值尺度因子；Wald；BH；`alpha = 0.05`；預設 Cook's 處理與獨立過濾；`vst(blind = TRUE)` |
| BiocParallel | 1.36.0 | DESeq2 平行 | — |
| limma | 3.58.1 | 甲基化差異（M 值） | `duplicateCorrelation`（block＝個體）→ `lmFit(block, correlation)` → `eBayes` → `topTable` |
| sva | 3.50 | ComBat（只作對照） | `mod = ~ 組別 (+ π)` |
| TSNet | GitHub commit 76d3233 | RNA 純度 | 輸入 ESTIMATE 基質＋免疫基因之 log2(pcTPM+1)；起始值＝ESTIMATE；`set.seed(1)` |
| ESTIMATE | 自寫，等同 tidyestimate 1.1.1 | 純度起始值／對照 | π = cos(0.6049872018 + 0.0001467884 × score) |

### 統計與整合（Python）
| 工具 | 版本 | 用途 | 關鍵設定 |
|---|---|---|---|
| Python | 3.13 | 執行環境 | — |
| numpy | 2.5.3 | 矩陣計算 | — |
| pandas | 3.0.5 | 資料表 | — |
| scipy | 1.18.1 | Spearman、Fisher、秩和、Kruskal | — |
| statsmodels | 0.15.0 | OLS（PCA 之 R²、殘差化） | — |
| gseapy | 1.3.1 | 預排序 GSEA | `prerank`；`permutation_num = 1000`；`seed = 42`；集合 10–500；`threads = 1` |
| mofapy2 | 0.7.5 | MOFA+ 聯合因子 | K = 10；`scale_views = False`；ARD＋spike-and-slab；`convergence_mode = "medium"`；主 seed 42，另跑 1–4 看穩定度 |
| h5py | 3.16.0 | MOFA 模型存檔 | — |
| matplotlib | — | 畫圖 | 字型 `Noto Sans CJK TC`（中文圖必備） |
| adjustText | — | 火山圖標籤去重疊 | — |
| Pillow | — | QA 聯絡表拼圖 | — |
| python-pptx | — | 讀簡報文字與備忘稿做檢查 | — |

> 程式記憶體約 4 GB 時，超過 2,500 個集合的庫（GO BP、CGP）要**依固定亦數分塊**，每塊一個子行程跑 gseapy，結果標明「FDR 估計分塊」。

### 參考資料
| 資料 | 用途 |
|---|---|
| GENCODE v22 | 基因註解（取 protein_coding）；基因符號要與甲基化註解同版 |
| EPIC.hg38.manifest.gencode.v22（Zhou 2017） | 甲基化註解：`distToTSS`、`CGI` 欄 |
| EPIC.hg38.mask 之 `M_general` | 探針遮罩 |
| MSigDB v7.0 之 11 庫＋WikiPathways | GSEA：Hallmark、GO BP／CC／MF、KEGG、Reactome、BioCarta、PID、CGP、C6、TFT、WikiPathways |
| ESTIMATE 141＋141 基因 | RNA 純度 |

### 簡報與文件
| 工具 | 用途 |
|---|---|
| Node.js＋pptxgenjs | 建 pptx；程式式版面，內容與版面分開 |
| LibreOffice（`soffice --headless --convert-to pdf`） | pptx → pdf |
| poppler（`pdftoppm -r 50 -png`） | pdf → 圖檔做目視 QA |
| pandoc（`-f gfm -t docx`，必要時 `--reference-doc`） | README／講稿 md → docx |
| python-docx | 講稿 docx（每頁：頁碼＋標題＋備忘稿） |
| Crossref API（`https://api.crossref.org/works/<doi>`） | 核對每筆文獻的作者、標題、卷期頁 |
| PubMed（PMID） | 沒有 DOI 的文獻 |

### 執行環境分工（雲端＋使用者電腦）
- **使用者電腦常沒有 CJK 字型和 pptxgenjs**：產圖、建 pptx、轉 pdf 都在雲端做。
- 大矩陣（甲基化 M 值）先在使用者電腦轉成 `.npy`／`.f32`，再傳到雲端。
- 傳輸用 tgz：解開 staging 的路徑深度限制。
- 使用者資料夾內若**不能刪檔**：覆蓋前先把舊檔 `mv` 到備份資料夾，再解壓（tar 覆蓋會報「File exists」）。

---

## 1. 開工前：定義問題與版本
1. 先用 AskUserQuestion 確認這三件事，其餘用合理預設直接做：
   - 主線方法；
   - 樣本版本（是否排除可疑樣本，或兩版並列）；
   - 要幾份簡報。
2. 開新版本資料夾 `日期_VN_名稱\`，底下放：
   - `輸入_自<來源>複製\`：先複製輸入，原始結果只讀；
   - `程式\`、`結果\`、`簡報\<組名>\`、`_to_delete\`。
3. 個資：病歷號、姓名等可識別資訊不寫進任何產出；要比對只在記憶體裡做，交付前用正規式掃描。

## 2. 樣本對齊與身分檢查
- **比較兩層時，兩層樣本必須是同一批**。只有一層的樣本不放進任何一步；純度也只用這批樣本重新估計。
- 同一個體有多份樣本時，甲基化用 `duplicateCorrelation`；另做「每人一件」的敏感度。
- **身分檢查**（任一項不符就並列「含／不含該樣本」兩版）：
  - **性別**：RNA 看 XIST 對 Y 基因（RPS4Y1 等）；陣列看 chrY 平均 M − chrX 平均 M。
  - **基因型指紋**：挑主要由基因型決定的探針（自體、多峰、T 對 N 相關高），z 化後兩兩 Pearson。同一人約 0.9 以上，不同人約 0。
  - **缺失多型**（如 GSTM1）：陣列 β 的兩群對照自己的 RNA 表現。
  - **同晶片其他樣本**：都正確就可以排除晶片錯誤。
- 晶片／批次與組別的混雜程度用 Cramér's V 報告。混雜高時批次不進主模型，改做敏感度。

## 3. 純度（組織組成）
- **兩層用同一個 π**，且 π 不能來自被校正的那一層。例如用 RNA 的 TSNet 校正甲基化可以；用甲基化估的純度校正甲基化就是循環。
- RNA 的 TPM 先做 pcTPM：只留蛋白編碼基因，重新加總到 10⁶，去掉短 RNA 佔比的技術差。
- **甲基化本身的純度（iDMC 思路，Zheng 2017）**：有配對正常組織時最合適。
  1. 正常組織 β 中位 < 0.2 的位點中，取（T−N）最大的 2,000 個；正常中位 > 0.8 的位點中，取（T−N）最負的 2,000 個。
  2. 逐件換算：hyper 用 (β − b_N)/(1 − b_N)，hypo 用 (b_N − β)/b_N。
  3. 兩組各取第 90 百分位，截在 [0, 1]，再平均。
  - **只用來描述（如 PCA）與作敏感度，不作主共變數**。拿它校正會把組別差異一併扣掉；要用「同模型只換 π」的差異數展示這一點。
- 選了哪個純度方法，附錄就要有比較頁：LUMP、InfiniumPurify、PAMES、RF_Purify、MEpurity、參考矩陣去卷積、自用法。每法列：選位點與參考、量到什麼、用在本資料的問題；再寫理由（原理＋與獨立純度如 WES 的一致性）與限制。

## 4. 各層前處理與差異分析

### RNA
1. 取蛋白編碼基因。
2. 預先過濾：`rowSums(count ≥ 10) ≥ 最小組件數`。
3. DESeq2 兩個模型：`~ 組別`（R0）、`~ π + 組別`（RP），π 用 0–1 原值。
4. DEG 門檻：padj < 0.05 且 |log2FC| > 1。
5. VST 給 cis 與 MOFA 用。

### 甲基化
1. 廠商 β（沒有 IDAT 就寫明：無法做 detection p、Funnorm）→ M 值：M = log2(β/(1−β))。
2. 探針過濾：只留 cg、自體染色體、未被 Zhou 遮罩；每步報數目。
3. 基因層級值：
   - 啟動子：TSS −1,500～+1,000 探針的 M 平均；
   - CpG 島：島內 ≥ 3 探針的 M 平均。
4. limma：`M ~ 組別 (+ π)`，block＝個體；共識相關用隨機 20,000 個特徵估；BH。
5. 效應量報 Δβ：同一模型套在 β 上。
6. **敏感度一次跑齊**，每項報顯著數、與主模型 t 相關、前 1,000 名方向一致率：
   - 晶片當 block
   - 只用混片
   - 配對 T−N
   - 每人一件
   - β 值取代 M
   - π 換其他估計
   - 排除可疑樣本
   - ComBat（只作「膨脹」對照）
7. PCA：取前 20,000 高變異 CpG；各 PC 對晶片、組別、各純度做單變項 R²；晶片虛無期望 R² ≈ (晶片數−1)/(n−1)。

### 兩層共用：GSEA
- 排序量：RNA 用 Wald（同符號取 |stat| 最大），甲基化用啟動子 t。
- **甲基化 NES 乘 −1 換成表現方向**，再和 RNA 比。
- 注意 CpG 密度與探針數偏差：GC-rich TFT 集合與 polycomb 標的集合易顯著。

## 5. 整合：兩種情境＋一種分開比對

| 代號 | 情境 | 兩層模型 | 相關 | MOFA 輸入 |
|---|---|---|---|---|
| ① | 都不校正 | `~ 組別` | 一般 Spearman | 原值 |
| ② | 都校正 | `~ π + 組別` | 對 π 的偏 Spearman | 先對 π 殘差化 |
| ③ | 分開比對 | 各層單獨（含 π） | 不配對 | — |

**「只校正一層」不做**：兩層處理不同，結果不可比。

### cis（基因層級）
- 在兩層皆有的基因內逐基因計算。
- 偏 Spearman：兩變數各取秩 → 對 [1, π] 做 OLS 取殘差 → Pearson。
- q 值：BH（全部基因）。
- 候選需同時符合：ρ < −0.3、甲基化 q < 0.1、RNA padj < 0.1、兩層方向相反。
- 另報 DMG × DEG 的 2×2 表與 Fisher 檢定。

### 集合層級
- 同名集合配對。
- 兩層 FDR < 0.05 叫「兩層皆顯著」；再加上 NES 同號才算「共同」。
- 依主題規則歸類計數；另報兩層 NES 的相關。

### MOFA+
- 兩層各取變異前 2,000 個特徵（非缺值 ≥ 70%），逐特徵 z 化。
- R² ≥ 0.02 才算該層的因子：兩層都達標＝共同因子，只有一層＝該層獨有。
- 因子對組別用 **Freedman–Lane 置換**（共變數＝批次＋π）：
  1. 只用共變數擬合，得到擬合值與殘差；
  2. 把殘差打亂後加回擬合值；
  3. 重新擬合含組別的完整模型，取組別的 t；
  4. 重複 999 次；p = (1 + #|t*| ≥ |t|)/(1 + 999)；
  5. 10 個因子內做 BH。
- 另報 AUC = U/(n₁n₂)、種子穩定度、因子與各純度的相關。

### ③ 分開比對
- DMG ∩ DEG（Fisher 檢定＋反向比例）。
- 主題層級比對。
- 自訂特徵：甲基化用啟動子 z 平均的 AUC；RNA 用 GSEA（集合 4–500）。
- 逐件分數相關。

### 三欄比較
- **基因只在兩層皆有的範圍內比較**。
- 三欄是「共同／只有層 A／只有層 B」，各列基因、集合、因子。
- 「共同」的定義依分析而異：①② 用 cis 候選，③ 用清單重疊。
- 只在 ① 共同、到 ② 消失的，標為「來自純度」。
- ③ 的清單等於 ②，簡報要明講。

## 6. 簡報結構

**正文**依序：
1. 重點
2. 設計、樣本與純度、PCA
3. 各層單獨結果
4. ③ 分開比對
5. 情境設定、cis、集合、MOFA
6. 三種情況各一頁三欄比較＋一頁總結
7. 替代方法小節
8. 結論

- 混用多種方法的頁面，小標旁寫方法名。

**附錄**：每一層與整合部分各自包含：
- 標準符號流程圖（起訖、資料、處理、判斷、預定處理、文件；右側兩欄：演算法與數值｜用途與意義）；
- 步驟數字表；
- 數學式頁；
- 敏感度表與圖；
- 方法選擇比較頁；
- 軟體版本頁；
- 完整書目頁。

**出處等級**標在每個設定後面：
- [S] 團隊或合作者論文
- [T] 團隊文件
- [O] 方法原著或工具預設
- [D] 自訂，待討論

**文獻**：
- 每頁底部放「方法與參數出處」框，列完整書目（作者、年、標題、期刊、卷期頁、doi）。
- 不確定的文獻一律用 Crossref 核對。
- 把文獻集中在一個資料庫檔（key → [等級, 主題中, 主題英, 書目]），供各頁引用。

**講稿**：
- 每份獨立成立，不提其他版本。
- 格式：先放講稿，接 `=====` 分隔線，再放方法、參數與閾值。
- **英文版先放中文講稿**，再放英文講稿。
- 另出講稿 docx。

**配套說明簡報**（例如可疑樣本的證據）：
- 壓到最少頁。範例 5 張：封面；一頁結論＋證據磚；兩頁證據圖；一頁比較與建議。
- 每個新版本資料夾都要放齊。

## 7. 圖的規則
- 火山圖兩個方向不同色（紅 ▲＝組 A 較高、青 ●＝較低），所有層統一。
- adjustText 避開標籤重疊。
- 英文版圖**逐張目視**，包括從舊資料夾沿用的圖。
  - 常見漏網：主題名稱、圖標題中的樣本標籤。
  - 發現中文就重畫英文版，用對照表翻譯。

## 8. 交付前檢查
1. pptx → pdf → 聯絡表，目視溢出、重疊、圖太小。
2. 用 python-pptx 掃英文版的投影片、表格、備忘稿中的 `[一-鿿]`；允許的只有中文講稿段與檔名。
3. 只改講稿或圖時，比對新舊 pptx：每頁文字是否相同、哪幾頁的圖的雜湊變了。
4. 掃 7 位以上數字串，確認沒有個資。
5. 數字一律從結果表讀出，不憑記憶。

## 9. 交付
- 最新版資料夾名稱加 `#_`。
- 上層 README 加入新版本列；README 的 md 與 docx 同等重要，只重出改過的那一份。
- 改前先備份到 `_backup\日期-時間_說明\`，並登錄 INDEX。
- 版本 README 寫：目的、定義、簡報清單、資料來源、程式與重建順序、可刪檔案。
- 回報使用者：
  - 完整路徑；
  - 每項意見怎麼處理；
  - 沒動到的部分；
  - `_to_delete` 可刪清單。

## 10. 常用文獻（皆已核對）

| 主題 | 文獻 |
|---|---|
| DESeq2 | Love 2014 Genome Biol 15:550 |
| 獨立過濾 | Bourgon 2010 PNAS 107:9546 |
| limma | Ritchie 2015 NAR 43:e47 |
| 經驗貝氏 | Smyth 2004 SAGMB 3:Art3 |
| duplicateCorrelation | Smyth 2005 Bioinformatics 21:2067 |
| M 值 | Du 2010 BMC Bioinf 11:587 |
| BMIQ | Teschendorff 2013 Bioinformatics 29:189 |
| 探針遮罩 | Zhou 2017 NAR 45:e22 |
| 甲基化分析流程 | Maksimovic 2017 F1000Res 5:1281 |
| GSEA | Subramanian 2005 PNAS 102:15545 |
| gseapy | Fang 2023 Bioinformatics 39:btac757 |
| 甲基化集合分析偏差 | Geeleher 2013 Bioinformatics 29:1851 |
| MOFA+ | Argelaguet 2020 Genome Biol 21:111 |
| Freedman–Lane | Freedman & Lane 1983 J Bus Econ Stat 1:292 |
| 置換法比較 | Anderson & Legendre 1999 |
| GLM 置換推論 | Winkler 2014 NeuroImage 92:381 |
| 置換 p 值不為 0 | Phipson & Smyth 2010 |
| TSNet | Petralia 2018 Bioinformatics 34:i528 |
| ESTIMATE | Yoshihara 2013 Nat Commun 4:2612 |
| InfiniumPurify | Zheng 2017 Genome Biol 18:17 |
| LUMP | Aran 2015 Nat Commun 6:8971 |
| PAMES | Benelli 2018 Bioinformatics 34:1642 |
| RF_Purify | Johann 2019 BMC Bioinf 20:428 |
| MEpurity | Liu 2019 Bioinformatics 35:5298 |
| 參考矩陣去卷積 | Houseman 2012 BMC Bioinf 13:86 |
| 陣列身分 QC | Heiss & Just 2018 Clin Epigenetics 10:73 |
| 偏相關 | Kim 2015 CSAM 22:665 |
| Fisher 精確檢定 | Fisher 1922 |
| BH | Benjamini & Hochberg 1995 |