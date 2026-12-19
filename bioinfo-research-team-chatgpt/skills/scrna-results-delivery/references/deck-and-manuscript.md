# 主簡報與文稿

## 簡報是主檔，不是產物

她會自己開 PowerPoint 改字、改版面、調表格。所以：

**就地修補，不要重建。** 不管改動多小，都是解開 pptx、改 `ppt/slides/slideN.xml`、再壓回去，
不是重跑一支生成腳本把整份蓋掉。一次重建就會把她幾十頁的手改全部抹掉。

動手前先確認她改了什麼：

```bash
python3 tools/diff_pptx.py <她的檔> <上次的檔>     # 專案裡有這支就用
# 沒有的話：解開兩份、比 ppt/slides/*.xml 的文字
```

差異只要不是這次任務要改的，一律當成她的手改，保留。

### 修補流程

```bash
python3 -c "import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall('unpacked')" deck.pptx
# 改 unpacked/ppt/slides/slideN.xml
(cd unpacked && rm -f ../out.pptx && zip -XrDy ../out.pptx .)
python3 <pptx skill>/scripts/office/validate.py out.pptx --original deck.pptx
```

- 解析 XML 用 `defusedxml.minidom`，**不要**用 `xml.etree.ElementTree` 來回—— 它會改寫
  namespace 前綴，整份簡報會壞掉。
- 文字前後有空白的 `<a:t>` 要加 `xml:space="preserve"`。
- 改完逐頁比對一次，確認她改的地方都還在，才可以覆蓋原檔。

### 多份簡報一起改

同一個改動（例如換標題、改細胞數）常常要套到六份簡報。**寫一支腳本一次做完**，
一份一份手改必漏。改完每一份都要：解壓驗證壓縮檔完整、`validate.py` 過、
重出 PDF、確認頁數跟改之前一樣。

PDF 重出用 `soffice.py --headless --convert-to pdf`，裸 `soffice` 在沙箱會卡住。
**重出後一定要確認頁數**——有一次傳檔的快取吐回舊版 PDF，頁數從 142 變成 132 才發現。
遇到這種事換一個新檔名再傳一次。

## 文稿的數字同步

細胞數、捐贈者人數這種數字會同時出現在：Methods 中文、Methods 英文、Results 中文、
Results 英文，有時還在摘要和圖說裡。**改一處就要全部掃過一遍。**

```bash
grep -rn "563,799\|563799" <文稿資料夾>      # 先找出所有出現的地方
```

- 每一處都用單次取代（確認 replacement count == 1），不要全域 replace。
- `.docx` 改完要驗壓縮檔完整性，再抽出 `word/document.xml` 確認改到的是正文不是註解。
- 中文版與英文版的數字格式不同（「449,434 個細胞」vs「449,434 cells」），不要互相套用。
- 改之前先備份（見 `working-rules.md`）。

## 給外部看的內容不提版本號

要交給老師、合作者、審稿人的東西，**內文不可以出現版本號**：
`v1`–`v6`、本版、這一版、上一版、新版、改版、`this version`、`the previous version`。
版本號只能出現在**資料夾名稱、檔案名稱，以及明確是內部用的檔案**裡。

要留的（這些不是版本號，是軟體或資料的版本，照寫）：
`Seurat v5`、`CellChat v2`、`10x Genomics 3' v2/v3.1`、`DESeq2 v1.40.2`、`R v4.3.1`、
`celltype_harmonized_v2/v3`、`lineage_v2`。

內部的版本紀錄（`版本紀錄.md` 這種）**不要跟著交付包一起給出去**，裡面全是版本號。
