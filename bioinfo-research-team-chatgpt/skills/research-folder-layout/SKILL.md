---
name: "research-folder-layout"
description: "研究專案資料夾的標準編排與命名，可選中文、English 或中英並列：新建研究專案、整理或健檢研究資料夾，或在研究專案裡新增分析階段／版本、會議、討論、對外交付、投稿、文獻、原始資料，或問檔案該放哪、怎麼命名時使用。不用於教學影片系列。"
---

# 研究專案資料夾編排

所有研究專案（多中心合作、單一實驗室分析、替合作者代跑分析、方法論文）共用同一套資料夾編排：編號固定的頂層資料夾、日期在前的名稱、自含的分析版本、每個資料夾一份 README（.md＋.docx）、`results.json` 當數字來源、凍結的對外交付、`_backup`＋INDEX、`_to_delete` 不刪、重現測試與原結果分開。目的：任何一個對話窗開工都找得到東西，寫進程式與 README 的路徑不會失效，報告與交付過的東西永遠找得回原樣。

## 為什麼這樣規定

| 常見問題 | 對策 |
|---|---|
| 結構邊做邊改，每重整一次就要改寫程式、README、同步狀態檔裡的路徑 | 一開始就用固定的標準資料夾；名稱建立後不改 |
| 把「最新／現行」寫進名稱（例如 `#_` 開頭），狀態一變就得改名 | 狀態只寫在 README 與根目錄的現行版本表 |
| 路徑太深太長，Windows／Office 打不開（Excel 218、其他 259 字元） | 版本內最多兩層；名稱只寫「做什麼」；檔名 ≤ 50 字 |
| 新版本把整個舊版本（連簡報引擎、原始碼）複製進來，越套越深 | 自含但不套娃：只複製用到的檔 |
| 把改了什麼寫進檔名，名稱越來越長 | 改了什麼寫在 README 的版本表 |
| 傳輸與建置暫存堆在雲端同步資料夾，佔空間又拖慢同步 | 暫存放工作階段暫存區，不進專案資料夾 |
| Windows 中文環境壓的 zip 解出亂碼檔名 | 用 `unzip -O cp950` 解 |
| 參考別的專案時，把它的名稱、代號、專有詞一起帶進新專案 | 只取結構；用 `audit --forbid` 檢查 |

搭配 **backup-before-edit**：動任何既有檔案（改名、搬移、修改、重建）前先載入它照做。

## 何時用、何時不用

- 用：新建研究專案資料夾；在研究專案裡新增階段、分析版本、會議、討論、交付、投稿版本、文獻、原始資料；整理或健檢研究資料夾；問「這個檔放哪、怎麼命名」。
- 不用：教學影片系列（A～Q 系列各有 skill）、課程網站、程式套件的 git repo（repo 放 OneDrive 以外，同步會弄壞 `.git`；研究資料夾只記 repo 路徑與 commit）。

## 八條原則

1. **名稱是地址，建立後不改。** 程式、README、同步狀態檔都靠路徑引用。剛建立、還沒被引用前可以修正錯字；之後不改。
2. **狀態不寫進名稱。** 「現行／已取代／凍結（已報告或交付）」寫在版本 README 與根目錄的「現行版本」表；報告或交付過的那一版原樣複製到 01 或 03。
3. **日期在前，版本用 `YYYYMMDD_VN`。** VN＝同一層、同一天的第 N 個。不用全專案流水號（v1、v2…一路編下去），不寫「最新」「final」。
4. **原始資料唯讀，分析版本自含，交付凍結。**
5. **淺而短。** 版本內最多再兩層；全路徑目標 ≤ 200 字元，Excel 檔絕不超過 218。
6. **不刪、不就地覆蓋。** 要清的移到 `_to_delete\`；改既有檔前備份到 `_backup\`。
7. **暫存不進專案。** 雲端傳輸、部署、建置的暫存放工作階段暫存區（device_bash 的 `$HOME/mnt/outputs` 或 `$HOME`、雲端容器的工作目錄），完成後只把成品寫回版本資料夾。
8. **參考專案只取結構，不帶內容。** 新專案的資料夾名、檔名、README、範例、程式註解與複製來的工具，都不出現參考專案的名稱、計畫代號或專有詞（正在做那個專案時例外）。複製過東西就跑 `audit --forbid` 確認。

## 標準資料夾

編號固定、跨專案一致：00 說明、01 會議、02 討論、03 對外、04 樣本、05 分析、06 方法、07 行政、08 投稿、09 其他、10 文獻。用不到的可以不建，號碼不挪用。下表以中文版為例，英文與中英並列見下一節。

| 資料夾 | 放什麼 | 不放什麼 |
|---|---|---|
| `README.md` | 一句話目標、**現行版本表**、資料夾地圖、規則摘要 | |
| `00_說明與紀錄\` | 研究策略（改版另存新日期）、`工作日誌.md`、`搬移紀錄\`、`舊版說明\` | 分析結果、簡報 |
| `01_會議紀錄\` | 一場會議一個資料夾：紀錄原檔、`我方簡報\`（報告那一版的副本）、他方簡報、決議與待辦 | 為會議做的分析（放 05） |
| `02_討論與回覆\` | 會議以外的討論：提問與回覆、老師確認版、審閱意見 | 回覆用的分析（放 05） |
| `03_對外報告\` | 交付時的原樣＋`交付清單.md`（凍結） | 還在改的版本、講稿、原始碼、個資 |
| `04_臨床與樣本資料\` | 收到的臨床表、樣本核對表原檔（唯讀）、`舊版\` | 分析用的整理版樣本表（放 `05_…\00_共用\metadata\`） |
| `05_分析歷程\` | 全部分析：階段 → 分析版本（見下節） | 原始資料、通用教學 |
| `06_方法與教學\` | 通用的方法說明、教學、文獻解析，依主題 | 只為某版本寫的說明（放該版本） |
| `07_計畫書與行政\` | 計畫書、IRB、資料使用協議、進度報告、經費（送審版與核准版分開） | 分析 |
| `08_投稿\` | `YYYYMMDD_VN_階段\`：manuscript、figures、scripts、投稿文件、審查回覆 | 還在探索的分析 |
| `09_其他\` | 相關但不在主線的側支（長大就另開專案） | 主線分析 |
| `10_參考文獻\` | 別人的論文全文與補充資料，依主題 `NN_主題\`、`90_其他_未分類\` | 公開資料集（放 `Data\外部參考\`） |
| `Data\` | 原始資料，依資料類型；`外部參考\` 放公開資料集 | 衍生資料與結果 |
| `_tools\` | `research_folder.py`、`sync_docs.py`＋`ref.docx` | 分析程式（放各版本） |
| `_backup\` | 改檔前備份 `YYYYMMDD-HHMM_說明\`＋`INDEX.md` | 其他專案的備份 |
| `_archive\` | 原始下載壓縮檔、整批封存（只進不出） | 還會用到的檔 |
| `_to_delete\` | 可以刪但還沒刪的，一項一個 `YYYYMMDD_說明\`；使用者決定才刪 | 正式資料、備份 |
| `_重現測試_非原始結果\` | 重現程式在別處重跑的結果，只供核對 | 原始結果 |

## 語言：中文、English、中英並列

建專案時選一種，整個專案固定用它；不清楚用哪種就用 AskUserQuestion 問使用者（中文／English／中英並列）。之後的 `new`、`log`、`move`、`audit` 會從既有資料夾名稱自動判斷，不必再指定。

| | 中文 `--lang zh` | English `--lang en` | 中英並列 `--lang bi`（英文在前） |
|---|---|---|---|
| 頂層資料夾 | `05_分析歷程` | `05_Analyses` | `05_Analyses_分析歷程` |
| 版本內子資料夾 | `輸入資料 程式 結果 圖 簡報` | `inputs code results figures slides` | 同 English |
| README | 中文 | English | 同一份：標題與欄位「English / 中文」，說明段落英文在上、中文在下 |
| 工作日誌 | `工作日誌.md` | `WORKLOG.md` | `WORKLOG_工作日誌.md` |
| 交付清單 | `交付清單.md` | `DELIVERY.md` | `DELIVERY_交付清單.md` |
| 重現測試 | `_重現測試_非原始結果` | `_repro_not_original` | `_repro_not_original_非原始結果` |

- 00～10 的英文名：`00_Overview`、`01_Meetings`、`02_Discussions`、`03_Deliverables`、`04_Clinical_Samples`、`05_Analyses`、`06_Methods`、`07_Admin`、`08_Manuscripts`、`09_Other`、`10_References`；其餘固定名稱見附錄的 `TOP` 與 `WORDS`。`Data\`、`_tools\`、`_backup\`、`_archive\`、`_to_delete\` 三種語言都一樣。
- 自己取的名稱（階段、版本、會議）跟著專案語言；中英並列的專案用英文，或「英文_中文」，同一個專案內保持一致。
- 腳本的提示與健檢報告固定用中文。

## 命名

- 日期一律台灣時間（device_bash 的 `date` 是 UTC，凌晨會差一天；腳本已處理）。
- 資料夾 `YYYYMMDD_說明`；版本 `YYYYMMDD_VN_說明`（`next-id` 取號）；備份批次 `YYYYMMDD-HHMM_說明`。
- 簡報 `YYYYMMDD_VN_主題[_版型]_ZH.pptx`／`_EN.pptx`，pdf 同前綴；張數、改了什麼、在哪報告過寫進版本 README 的簡報表，不寫進檔名。
- 圖 `F1_短名_zh.png`／`_en.png`；文獻 `第一作者年份_期刊_短標題.pdf`；別人給的原檔（會議紀錄、臨床表、資料）保留原檔名。
- 長度：階段名 ≤ 20 字、版本名（不含日期與 VN）≤ 24 字、檔名 ≤ 50 字。
- 自己取的名稱不用 `#`、空白（改底線）、`&`、半形括號，以及 Windows 禁用的 `<>:"/\|?*`。
- 程式用路徑讀寫的名稱固定不變：`Data\`、`_tools\`，以及版本內的 `輸入資料\ 程式\ 結果\ 圖\ 簡報\`（English 與中英並列為 `inputs\ code\ results\ figures\ slides\`）。

## 05_分析歷程：階段 → 分析版本

```
05_分析歷程\
├─ README.md                 階段表：期間、問題、各版本與狀態
├─ 00_共用\                  metadata\vN_YYYYMMDD_說明\（樣本表＋CHANGELOG）、共用函式
└─ YYYYMMDD_階段\            一段時間內的一個研究問題；README 列版本表
   └─ YYYYMMDD_VN_分析名\    一次完整的分析，自含
      ├─ README.md          需求原話、狀態、輸入表（來源＋md5）、方法、結果、限制、下一步、重跑
      └─ 輸入資料\  程式\（run.sh）  結果\（results.json）  圖\  簡報\
```

- **開新版本**：資料、方法、參數、程式任一改變；或要改已報告／交付過的版本。
- **就地改**（先照 backup-before-edit 備份）：還在草稿時的修正。**只改簡報**：在 `簡報\` 加新前綴的檔，舊檔留著。
- 平行的模型或情境（例：兩種模型設定、兩組參數）＝同一階段的兩個版本；比較再開一個版本，不多加一層分組資料夾。
- **自含但不套娃**：小輸入複製到 `輸入資料\`，大檔只記相對路徑＋md5；沿用舊程式只複製用到的檔，README 寫「改自 `…\程式\x.py`」；簡報引擎在 `程式\_deck-engine\` 放一份快照即可。**不把整個舊版本複製進新版本。**
- 簡報、文件、講稿的數字都取自 `結果\results.json`（或結果表），不手打。
- 重現測試的結果放 `_重現測試_非原始結果\`，不放回原版本。
- AI 工具的討論或查證稿放在用到它的版本或討論資料夾，檔名 `工具_YYYYMMDD_說明`，README 標「未查證／已查證」。

## 會議、討論、交付

- **01**：`YYYYMMDD_會議類型_主題`。只放會議本身：紀錄原檔、`我方簡報\`、他方簡報、逐字稿（標「未校對」）、README（出席、決議、待辦表：事項、負責、期限、狀態、對應分析）。報告過的分析版本，README 記「YYYY-MM-DD 於某會議報告」，狀態改凍結。
- **02**：`YYYYMMDD_對象_主題`，一輪一個子資料夾。
- **03**：`YYYYMMDD_對象_內容`＋`交付清單.md`（對象、方式、檔案與 md5、刻意不含什麼）。交付後不改，要更正就開新資料夾。對外版拿掉講稿（備忘稿）、原始碼、個資；給外籍對象的包用英文子資料夾。

## 原始資料與個資

- `Data\` 唯讀，依資料類型分子資料夾（例如 `RNA\`、`scRNA\`、`WES\`）；新一批資料另開 `YYYYMMDD_說明\`，不覆蓋。`Data\README.md` 記來源表：提供者、取得日期、樣本×特徵、md5、可否外傳。公開資料集 `Data\外部參考\<編號>_<說明>\` 附網址、下載日、版本、授權。
- 含直接識別資料（姓名、病歷號、生日、身分證號）的檔只放 `04_…`；05、03、簡報、雲端傳輸、GitHub 一律用研究編號。
- 收到 Windows 中文環境壓的 zip：`unzip -O cp950`（或 Python 3.11 的 `metadata_encoding="cp950"`），解完先核對檔名再搬。自己要打包傳輸用 tar。

## 交接：現行版本表與工作日誌

- 根目錄 README 的「現行版本」表（工作線、現行位置、狀態、更新日）是開工第一個看的地方。
- 工作日誌（中文版 `00_說明與紀錄\工作日誌.md`，其他語言見「語言」一節）：新的在最上面。每次收工、或要換對話窗之前補一筆：做了什麼、動了哪些路徑、現行版本有沒有變、待辦。開工先讀最新兩三筆。
- 現行版本一變，同一輪內更新：根目錄表、階段 README 的狀態欄、工作日誌。
- 補工作日誌用 `log`（`；` 分成多點）：只在最上面插入一筆、不動舊內容，跟 `_backup\INDEX.md` 一樣是只往上加的紀錄檔。核對現行版本表用 `status`，它列出每個分析版本 README 的狀態。

## 怎麼做

**取得腳本**：先用專案裡的 `_tools\research_folder.py`（init 會放一份）。沒有的話，把附錄的程式碼用 heredoc（`<<'PYEOF'`）寫到 device_bash 的 `$HOME/rftool/research_folder.py`——不要寫進使用者的資料夾——再跑 `python3 -m py_compile` 與 `--version` 確認。專案裡那份比附錄舊（看 `--version`），就改用附錄版本跑，不必覆蓋專案裡的檔。只建一兩個資料夾時也可以照附錄的 README 範本手動建；init、健檢、搬移一律用腳本。device_bash 裡專案在 `$HOME/mnt/<資料夾名>`；回報用 Windows 路徑（`get_device_info` 的 connectedFolders）。

### A. 新建專案
1. 確認專案名（短，建議 ≤ 10 字）、上層位置、一句話目標、語言（中文／English／中英並列）、要不要 `.docx` 雙胞胎；不清楚就用 AskUserQuestion，位置選項取自 `device_list_dir` 實際列出的資料夾，不猜。
2. `device_request_folder_access` 要上層資料夾；要 `.docx` 雙胞胎時一併要一個已有 `_tools\sync_docs.py` 的專案（用哪一個先問使用者）。
3. `python3 "$HOME/rftool/research_folder.py" init "$HOME/mnt/<上層資料夾>/<專案名>" --lang zh|en|bi --desc "一句話" [--sync-from "$HOME/mnt/<別專案>/_tools"] --dry-run` 給使用者看，同意後去掉 `--dry-run`。複製來的 `sync_docs.py` 會自動把來源專案名稱換成「本專案」。
4. 有 sync_docs.py 就跑 `python3 _tools/sync_docs.py .`；從別的專案複製過東西，就跑 `audit --forbid "<來源專案名稱>,<計畫代號>"`，命中的改成本專案的說法；填根目錄 README；用 `log` 補第一筆工作日誌。

### B. 新增階段、版本、會議、交付
```bash
cd "$HOME/mnt/<專案>"
python3 _tools/research_folder.py new stage   . 階段名
python3 _tools/research_folder.py new version "05_分析歷程/YYYYMMDD_階段名" 分析名
python3 _tools/research_folder.py new meeting . 進度會議_第3次      # 另有 discuss、deliver、paper
python3 _tools/research_folder.py next-id "<版本資料夾>/簡報"      # 新簡報檔名的 YYYYMMDD_VN
python3 _tools/research_folder.py log . "新增…；待辦…"            # 收工補工作日誌
python3 _tools/research_folder.py status .                        # 各分析版本的狀態
```
建完：填 README（需求原話與時間、輸入表、方法、重跑）；上一層 README 表格補一列；成為現行版本就更新根目錄表與工作日誌；跑 sync_docs。

### C. 健檢（只讀）
```bash
python3 "$HOME/rftool/research_folder.py" audit "$HOME/mnt/<專案>" --win-root '<Windows 路徑>' --out "$HOME/rftool/audit.md"
```
約 3 萬項的專案要兩分多鐘，接近 device_bash 上限：`timeout_ms` 給 178000、`--budget 160`；更大就加 `--no-size` 或分子資料夾跑。`--forbid` 會讀每個文字檔與 docx／pptx／xlsx 的內容，適合新專案或子資料夾。給使用者看「需要處理」「建議修正」的數量與最嚴重的例子，再用 AskUserQuestion 問要處理哪些；報告要存進專案（`00_…\健檢_YYYYMMDD.md`）先問。

### D. 重整既有專案（使用者同意才做）
1. 先健檢，用 AskUserQuestion 確認範圍（只修打不開的長路徑／也整理命名／全面重整）。一次只做一種調整，驗證完再做下一種。
2. 對照表 `舊路徑<TAB>新路徑`（相對專案根目錄）寫在暫存區，`move` 先預演給使用者看。
3. 照 backup-before-edit 先備份之後要改寫路徑的文字檔（README、程式、`_tools\.doc_sync_state.json`）；搬移本身不改內容。
4. `move … --apply --note 說明`：紀錄自動寫進 `00_…\搬移紀錄\`。
5. 照腳本列出的「仍寫著舊路徑」逐一改寫；程式裡 `../` 的相對路徑另外檢查，重跑 `run.sh` 驗證；跑 sync_docs；工作日誌補一筆。

### E. 依舊規則建的既有專案
- 名稱含 `#_`、層數很深、資料夾名稱不同的既有專案：不跑 init，不改既有名稱。用暫存區那份腳本對它跑 `new`、`next-id`、`status`、`audit` 即可（會自動找 01、02、03、05、08 開頭的資料夾）；要把腳本放進它的 `_tools\` 先問。
- 新的階段、版本、會議、交付照本規則：不加 `#_`、名稱短、版本內最多兩層。
- 沒有現行版本表或工作日誌的，第一次需要時先問使用者，再加進根目錄 README 與它的 `00_…\`。
- 健檢列出的長路徑、暫存殘留、散在各層的 `_backup`／`_to_delete` 等：使用者要求時才照 D 處理，長路徑先處理 Excel 檔。
- 那個專案自己另有的規矩（例如 `.md`／`.docx` 雙向同步、簡報指紋檢查）照 backup-before-edit。

## 回報

- 給完整 Windows 路徑（`E:\…`），不給容器或 device_bash 路徑。
- 說清楚建了／改了／搬了什麼，備份與搬移紀錄在哪。
- 健檢先講「需要處理」，再講「建議修正」，不要一次丟出全部清單。

## 附錄：research_folder.py

只新增、不覆蓋、不刪除。README 範本（根目錄、階段、分析版本、會議、討論、交付清單、投稿）都在 `ROOT`、`T_*` 常數裡，用 `[[中文|English]]`（行內）與 `<<中文|English>>`（段落）寫成，`tr()` 依語言取用；手動建資料夾時照專案語言抄對應的那一半（中英並列為英文在前）。

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""research_folder.py（research-folder-layout，版本 2026-11-17.3）：研究專案資料夾的建立、新增、健檢、搬移。只新增，不覆蓋、不刪除。
  init    <專案> [--lang zh|en|bi] [--name 名稱] [--desc 一句話] [--skip 06,07] [--sync-from 別專案或其_tools] [--dry-run]
  new     stage|version|meeting|discuss|deliver|paper <位置> <名稱> [--date YYYYMMDD] [--lang …]
          version 的 <位置> 是階段資料夾；其他是專案根目錄
  next-id <資料夾> [--date YYYYMMDD]          印出下一個 YYYYMMDD_VN（簡報檔名前綴用）
  log     <專案> "做了什麼；動了哪裡；待辦"   在工作日誌最上面插入一筆（；分成多點）
  status  <專案>                             列出 05 裡每個分析版本 README 的狀態
  audit   <專案> [--win-root "E:\…\專案"] [--forbid "不該出現的字詞,…"] [--out 報告.md] [--examples 8] [--no-size]
  move    <專案> <對照表.tsv（舊路徑<TAB>新路徑）> [--apply] [--note 說明] [--win-root …]
語言：zh＝中文、en＝English、bi＝中英並列（英文在前）。init 沒給 --lang 時沿用既有資料夾的語言，全新專案預設 zh；
其他指令從既有資料夾名稱自動判斷。日期預設台灣時間（環境變數 RF_UTC_OFFSET 可改）。
"""
import argparse, datetime as dt, os, re, shutil, sys, time, zipfile

VERSION = "2026-11-17.3"
TZ = dt.timezone(dt.timedelta(hours=int(os.environ.get("RF_UTC_OFFSET", "8"))))
LANGS = ("zh", "en", "bi")
SKIP_SCAN = {"_backup", "_to_delete", "_archive"}
NO_DESCEND = {"_to_delete", "_archive", "_superseded", ".git", "node_modules", "__pycache__"}
WORDS = {  # 固定名稱與用字：(中文, English, 中英並列＝英文在前)
    "log": ("工作日誌.md", "WORKLOG.md", "WORKLOG_工作日誌.md"),
    "movelogs": ("搬移紀錄", "move_logs", "move_logs_搬移紀錄"),
    "oldreadmes": ("舊版說明", "old_readmes", "old_readmes_舊版說明"),
    "old04": ("舊版", "old_versions", "old_versions_舊版"),
    "shared05": ("00_共用", "00_shared", "00_shared_共用"),
    "unsorted": ("90_其他_未分類", "90_unsorted", "90_unsorted_未分類"),
    "ext": ("外部參考", "external", "external_外部參考"),
    "our": ("我方簡報", "our_slides", "our_slides_我方簡報"),
    "deliver": ("交付清單.md", "DELIVERY.md", "DELIVERY_交付清單.md"),
    "s_in": ("輸入資料", "inputs", "inputs"),
    "s_code": ("程式", "code", "code"),
    "s_res": ("結果", "results", "results"),
    "s_fig": ("圖", "figures", "figures"),
    "s_sld": ("簡報", "slides", "slides"),
    "c": ("：", ": ", "："),
    "langname": ("中文", "English", "English + 中文"),
    "this": ("本專案", "this project", "本專案"),
}
VSUB = ("s_in", "s_code", "s_res", "s_fig", "s_sld")
PAPER_SUB = ["manuscript", "figures", "scripts"]
STD_SUB = {WORDS[k][i] for k in VSUB for i in range(3)} | set(PAPER_SUB)
# 範本語法：[[中文|English]] 行內；<<中文|English>> 段落；{名稱} 代入。中英並列時英文在前。
TOP = [  # (編號, (中文, English, 中英並列), 放, 不放, 補充)
    ("00", ("00_說明與紀錄", "00_Overview", "00_Overview_說明與紀錄"),
     "[[專案說明、研究策略、工作日誌（交接）、搬移紀錄、退役的舊說明|project brief, strategy notes, work log (handover), move logs, retired READMEs]]",
     "[[分析結果、簡報|analysis results, slides]]",
     "<<`{log}`（新的在上）、`{movelogs}\\`、`{oldreadmes}\\`、`研究策略_YYYYMMDD.md`（改版另存，不覆蓋）。|`{log}` (newest on top), `{movelogs}\\`, `{oldreadmes}\\`, `strategy_YYYYMMDD.md` (each revision under a new date; never overwrite).>>"),
    ("01", ("01_會議紀錄", "01_Meetings", "01_Meetings_會議紀錄"),
     "[[一場會議一個資料夾：會議紀錄原檔、我方報告的簡報副本（凍結）、他方簡報、決議與待辦|one folder per meeting: original minutes, frozen copies of the slides we presented, others' slides, decisions and action items]]",
     "[[為會議做的分析（放 05）|analyses made for the meeting (they go in 05)]]",
     "<<命名 `YYYYMMDD_會議類型_主題`；報告用的簡報原樣複製到 `{our}\\`。|Name: `YYYYMMDD_type_topic`; copy the slides we presented, unchanged, into `{our}\\`.>>"),
    ("02", ("02_討論與回覆", "02_Discussions", "02_Discussions_討論與回覆"),
     "[[會議以外的討論：提問與回覆、老師確認版、審閱意見；一輪一個子資料夾|discussions outside meetings: questions and replies, PI-approved versions, review comments; one subfolder per round]]",
     "[[回覆用到的分析（放 05）|analyses behind the replies (they go in 05)]]",
     "<<命名 `YYYYMMDD_對象_主題`。|Name: `YYYYMMDD_with-whom_topic`.>>"),
    ("03", ("03_對外報告", "03_Deliverables", "03_Deliverables_對外報告"),
     "[[交付給合作對象的原樣（凍結）＋交付清單|exactly what was delivered (frozen) + delivery checklist]]",
     "[[還在改的版本、講稿、原始碼、個資|work in progress, speaker notes, source code, personal data]]",
     "<<命名 `YYYYMMDD_對象_內容`；交付後不改，要更正就開新資料夾。|Name: `YYYYMMDD_recipient_content`; never edited after delivery, corrections go into a new folder.>>"),
    ("04", ("04_臨床與樣本資料", "04_Clinical_Samples", "04_Clinical_Samples_臨床與樣本資料"),
     "[[收到的臨床表、樣本核對表原檔（唯讀）；舊版放 `{old04}\\`|clinical tables and sample sheets as received (read-only); older versions in `{old04}\\`]]",
     "[[分析用的整理版樣本表（放 `{f05}\\{shared05}\\metadata\\`）|cleaned sample sheets for analysis (they go in `{f05}\\{shared05}\\metadata\\`)]]",
     "<<**含直接識別資料（姓名、病歷號、生日、身分證號）的檔只放這裡**，分析與對外一律用研究編號。|**Files with direct identifiers (names, medical record numbers, birth dates, ID numbers) stay here only**; analyses and deliverables use study IDs.>>\n\n"
     "| [[檔案|File]] | [[版本日期|Version date]] | [[提供者|From]] | [[內容|Contents]] | [[含識別資料|Identifiers]] |\n|---|---|---|---|---|"),
    ("05", ("05_分析歷程", "05_Analyses", "05_Analyses_分析歷程"),
     "[[全部分析，依時間階段；每個分析版本自含輸入、程式、結果、圖、簡報、README|all analyses by time stage; each analysis version holds its own inputs, code, results, figures, slides and README]]",
     "[[原始資料、通用教學|raw data, general tutorials]]",
     "<<`YYYYMMDD_階段\\` → `YYYYMMDD_VN_分析名\\` → {subs}。`{shared05}\\`：樣本表版本（`metadata\\vN_YYYYMMDD_說明\\`＋CHANGELOG）、簡報引擎。|`YYYYMMDD_stage\\` → `YYYYMMDD_VN_analysis\\` → {subs}. `{shared05}\\`: sample-sheet versions (`metadata\\vN_YYYYMMDD_description\\` + CHANGELOG), slide engine.>>\n\n"
     "| [[階段|Stage]] | [[期間|Period]] | [[問題|Question]] | [[分析版本（狀態）|Versions (status)]] |\n|---|---|---|---|"),
    ("06", ("06_方法與教學", "06_Methods", "06_Methods_方法與教學"),
     "[[通用的方法說明、教學、文獻解析，依主題|general method notes, tutorials and paper walkthroughs, by topic]]",
     "[[只為某個分析版本寫的說明（放該版本）|notes for a single analysis version (keep them in that version)]]",
     "<<`主題\\YYYYMMDD_名稱\\`。|`topic\\YYYYMMDD_name\\`.>>"),
    ("07", ("07_計畫書與行政", "07_Admin", "07_Admin_計畫書與行政"),
     "[[計畫書、IRB、資料使用協議、進度報告、經費|proposals, IRB, data use agreements, progress reports, budget]]",
     "[[分析|analyses]]", "<<送審版與核准版分開放。|Keep submitted and approved versions apart.>>"),
    ("08", ("08_投稿", "08_Manuscripts", "08_Manuscripts_投稿"),
     "[[論文稿、主圖與補充圖、圖的程式、投稿文件、審查回覆|manuscripts, main and supplementary figures, figure code, submission files, reviewer responses]]",
     "[[還在探索的分析|exploratory analyses]]",
     "<<`YYYYMMDD_VN_階段\\`；圖只讀 05 裡凍結版本的結果，來源路徑寫在 README。|`YYYYMMDD_VN_stage\\`; figures read only frozen results from 05, with source paths in the README.>>"),
    ("09", ("09_其他", "09_Other", "09_Other_其他"),
     "[[相關但不在主線的側支主題|related side topics outside the main line]]", "[[主線分析|main-line analyses]]",
     "<<`YYYYMMDD_主題\\`；側支長大了就另開專案。|`YYYYMMDD_topic\\`; a side topic that grows becomes its own project.>>"),
    ("10", ("10_參考文獻", "10_References", "10_References_參考文獻"),
     "[[別人發表的論文全文與補充資料，依主題 `NN_主題\\`、`{unsorted}\\`|papers by others with their supplements, by topic `NN_topic\\` and `{unsorted}\\`]]",
     "[[公開資料集（放 `Data\\{ext}\\`）|public datasets (they go in `Data\\{ext}\\`)]]",
     "<<檔名 `第一作者年份_期刊_短標題.pdf`；全文只供內部閱讀。|File name `FirstAuthorYear_Journal_ShortTitle.pdf`; full texts are for internal reading only.>>\n\n"
     "| [[有全文|Full text]] | [[文獻（作者 年份 期刊 DOI）|Paper (authors, year, journal, DOI)]] | [[與本專案的關係|Relevance]] |\n|---|---|---|"),
    ("", ("Data", "Data", "Data"),
     "[[原始資料（唯讀），依資料類型；公開資料集放 `{ext}\\`|raw data (read-only) by data type; public datasets in `{ext}\\`]]",
     "[[衍生資料與結果（放 05）|derived data and results (they go in 05)]]",
     "<<程式以相對路徑讀這裡：不改名、不就地修改；新一批資料另開 `YYYYMMDD_說明\\`。|Code reads this folder by relative path: never rename or edit in place; each new batch gets its own `YYYYMMDD_description\\`.>>\n\n"
     "| [[檔案|File]] | [[類型|Type]] | [[提供者／來源|Source]] | [[取得日期|Received]] | [[樣本×特徵|Samples × features]] | md5 | [[可否外傳|Shareable]] |\n|---|---|---|---|---|---|---|"),
    ("", ("_tools", "_tools", "_tools"),
     "[[本專案的小工具：research_folder.py、sync_docs.py＋ref.docx|project tools: research_folder.py, sync_docs.py + ref.docx]]",
     "[[分析程式（放各版本的 `{s_code}\\`）|analysis code (it goes in each version's `{s_code}\\`)]]", ""),
    ("", ("_backup", "_backup", "_backup"),
     "[[改既有檔前的備份（`YYYYMMDD-HHMM_說明\\`）與 INDEX.md|backups taken before editing existing files (`YYYYMMDD-HHMM_description\\`) and INDEX.md]]",
     "[[其他專案的備份|backups of other projects]]", ""),
    ("", ("_archive", "_archive", "_archive"),
     "[[原始下載壓縮檔、整批封存|original downloaded archives, bulk archives]]", "[[還會用到的檔|files still in use]]",
     "<<只進不出；要用時複製出去。|Add-only; copy files out when you need them.>>"),
    ("", ("_to_delete", "_to_delete", "_to_delete"),
     "[[可以刪但還沒刪的東西，一項一個 `YYYYMMDD_說明\\`|things that can go but are not deleted yet, one `YYYYMMDD_description\\` per item]]",
     "[[正式資料、備份|real data, backups]]",
     "<<Claude 不刪除；使用者看過類別後自己刪。|Claude never deletes; the user reviews and deletes.>>\n\n"
     "| [[名稱|Name]] | [[類別|Category]] | [[為什麼可刪|Why it can go]] |\n|---|---|---|"),
    ("", ("_重現測試_非原始結果", "_repro_not_original", "_repro_not_original_非原始結果"),
     "[[重現程式在別處重跑的結果，只供核對|results of re-running the code elsewhere, for checking only]]", "[[原始結果|original results]]",
     "<<對外報告一律以 05 的原結果為準；這裡的檔勿引用、勿複製回原結果資料夾。|Deliverables always use the original results in 05; never cite these files or copy them back.>>"),
]
BACKUP_INDEX = """# _backup · [[備份索引|Backup index]]

<<**位置**：`{name}\\_backup\\`。與其他專案的 `_backup\\` 不要互相混放。|**Location**: `{name}\\_backup\\`. Never mix in backups from other projects.>>

## [[規則|Rules]]
<<要改任何既有檔案之前，先把原檔複製進來。一次改動 = 一個批次資料夾 `YYYYMMDD-HHMM_說明`，裡面保留原本的相對路徑結構。還原方式：照相對路徑複製回專案根目錄。**備份只加不刪；要刪之前一定先問過使用者。**|Before changing any existing file, copy the original here. One change = one batch folder `YYYYMMDD-HHMM_description` that keeps the original relative paths. To restore, copy back along the same paths. **Backups are add-only; never delete without asking the user.**>>

## [[備份紀錄|Backup log]]
| [[日期|Date]] | [[批次資料夾|Batch folder]] | [[改了什麼|What changed]] | [[為什麼|Why]] |
|---|---|---|---|
"""
ROOT = """# {name}

{desc}

- [[建立|Created]]{c}{iso}
- [[資料夾規則|Folder rules]]{c}research-folder-layout
- [[語言|Language]]{c}{langname}

## [[現行版本（開工前先看這裡）|Current versions (read this first)]]
| [[工作線|Line of work]] | [[現行位置|Current location]] | [[狀態|Status]] | [[更新日|Updated]] |
|---|---|---|---|
| [[（例）主分析|(e.g.) main analysis]] | `{f05}\\YYYYMMDD_…\\YYYYMMDD_V1_…\\` | [[現行|current]] | {iso} |

<<狀態只寫在這張表與各 README，不寫進資料夾名或檔名。|Status lives only in this table and in each README, never in folder or file names.>>

## [[資料夾地圖|Folder map]]
| [[資料夾|Folder]] | [[放什麼|What goes here]] | [[不放什麼|What does not]] |
|---|---|---|
{rows}

## [[規則摘要|Rules in brief]]
<<- 命名：`YYYYMMDD_說明`；版本 `YYYYMMDD_VN_說明`（同一層同一天的第 N 版）。名稱建立後不改。
- `Data\\` 與 `{f04}\\` 的原檔唯讀；每個分析版本自含輸入、程式、結果、圖、簡報與 README。
- 報告或交付過的版本原樣複製到 `{f01}\\` 或 `{f03}\\` 凍結；之後要改就開新版本。
- 不刪檔，移到 `_to_delete\\`；改既有檔前先備份到 `_backup\\`；傳輸與建置暫存不放進專案資料夾。
- `.md` 與 `.docx` 雙向同步：`python3 _tools/sync_docs.py .`（有這支工具時）。|- Names: `YYYYMMDD_description`; versions `YYYYMMDD_VN_description` (the Nth version of that day at that level). Names never change once created.
- Originals in `Data\\` and `{f04}\\` are read-only; every analysis version holds its own inputs, code, results, figures, slides and README.
- A presented or delivered version is copied unchanged into `{f01}\\` or `{f03}\\` and frozen; later changes go into a new version.
- Nothing is deleted: move it to `_to_delete\\`; back up to `_backup\\` before editing an existing file; keep transfer and build temp files out of the project folder.
- `.md` and `.docx` stay in two-way sync: `python3 _tools/sync_docs.py .` (when the tool is present).>>
"""
LOG_HEAD = ("# [[工作日誌（交接筆記）|Work log (handover notes)]]\n\n"
            "<<新的寫在最上面：做了什麼、動了哪些路徑、現行版本有沒有變、還沒做完的事。|Newest on top: what was done, which paths changed, whether the current version changed, what is still open.>>\n")
LOG = LOG_HEAD + "\n## {iso}\n- [[依 research-folder-layout 建立標準資料夾。|Standard folders created with research-folder-layout.]]\n"
T_STAGE = """# {title}

- [[問題|Question]]{c}
- [[期間|Period]]{c}{iso} –
- [[相關會議／討論|Related meetings / discussions]]{c}

| [[分析版本|Analysis version]] | [[做了什麼（與前一版差在哪）|What it does (vs. the previous version)]] | [[狀態|Status]] | [[報告／交付紀錄|Presented / delivered]] |
|---|---|---|---|
"""
T_VERSION = """# {title}

**[[需求|Request]] {iso}**{c}[[「（貼上原話）」|"(paste the original request)"]]

**[[狀態|Status]]**{c}[[草稿（可改為：現行／已取代，被 `…` 取代／凍結，已報告或交付，見 `{f01}\\…`、`{f03}\\…`）|draft (options: current / superseded by `…` / frozen, presented or delivered, see `{f01}\\…`, `{f03}\\…`)]]

| [[子資料夾|Subfolder]] | [[內容|Contents]] |
|---|---|
| `{s_in}\\` | [[小檔複本；大檔只記路徑（見下表）|copies of small inputs; large files by path only (see below)]] |
| `{s_code}\\` | [[計算、畫圖、簡報；`run.sh` 是重跑順序|analysis, figures, slides; `run.sh` reruns everything in order]] |
| `{s_res}\\` | [[表（csv／xlsx）；`results.json` 是簡報與文件所有數字的來源|tables (csv/xlsx); `results.json` is the source of every number in slides and documents]] |
| `{s_fig}\\` | [[中英各一（`_zh`／`_en`）|one file per language (`_zh` / `_en`)]] |
| `{s_sld}\\` | [[`YYYYMMDD_VN_主題_ZH／EN`（pptx＋pdf 同一前綴）|`YYYYMMDD_VN_topic_ZH/EN` (pptx + pdf share the prefix)]] |

## [[輸入|Inputs]]
| [[檔案|File]] | [[來源（相對專案根目錄）|Source (relative to the project root)]] | md5 | [[用途|Purpose]] |
|---|---|---|---|

## [[方法|Methods]]

## [[主要結果|Key results]]

## [[限制與注意|Limitations and caveats]]

## [[下一步|Next steps]]

## [[重跑|Rerun]]
[[在 `{s_code}\\` 執行 `bash run.sh`（環境：）。|Run `bash run.sh` in `{s_code}\\` (environment: ).]]
"""
T_MEETING = """# {title}

- [[日期|Date]]{c}{iso}
- [[形式|Format]]{c}
- [[出席|Attendees]]{c}
- [[會議紀錄原檔照原檔名放這裡；我方報告的簡報原樣複製到 `{our}\\`|Keep the original minutes here under their own names; copy the slides we presented, unchanged, into `{our}\\`]]

| [[我方報告|Our presentation]] | [[報告人|Presenter]] | [[簡報副本|Slide copy]] | [[對應分析版本|Analysis version]] |
|---|---|---|---|

## [[決議|Decisions]]

## [[待辦|Action items]]
| [[事項|Item]] | [[負責|Owner]] | [[期限|Due]] | [[狀態|Status]] | [[對應分析|Analysis]] |
|---|---|---|---|---|
"""
T_DISCUSS = """# {title}

- [[對象|With]]{c}
- [[開始|Started]]{c}{iso}
- [[回覆用到的分析放 `{f05}\\`，這裡只放提問、回覆文件與送出的版本|Analyses behind the replies live in `{f05}\\`; keep only the questions, the replies and the versions sent here]]

| [[輪次|Round]] | [[日期|Date]] | [[提問|Questions]] | [[回覆文件|Reply]] | [[狀態|Status]] |
|---|---|---|---|---|
"""
T_DELIVER = """# [[交付清單|Delivery checklist]]{c}{title}

- [[交付日期|Delivered on]]{c}{iso}
- [[對象|To]]{c}
- [[方式|Channel]]{c}[[email／雲端連結／上傳平台|email / cloud link / upload portal]]
- [[對應分析版本|Analysis version]]{c}`{f05}\\…`
- [[凍結：交付後不再修改，要更正就開新的交付資料夾|Frozen: never edited after delivery; corrections go into a new delivery folder]]

| [[檔案|File]] | [[說明|Description]] | md5 |
|---|---|---|

[[刻意不含：講稿（備忘稿）、原始碼、含識別資料的檔、內部討論。|Deliberately excluded: speaker notes, source code, files with identifiers, internal discussion.]]
"""
T_PAPER = """# {title}

- [[階段|Stage]]{c}[[初稿／投稿（期刊）／審查回覆 R1|draft / submission (journal) / revision R1]]
- [[圖的來源（05 的凍結版本）|Figure sources (frozen versions in 05)]]{c}

| [[子資料夾|Subfolder]] | [[內容|Contents]] |
|---|---|
| `manuscript\\` | [[稿件、cover letter|manuscript, cover letter]] |
| `figures\\` | main, supplementary, parts |
| `scripts\\` | [[組圖程式|figure assembly scripts]] |
"""
KINDS = {  # 種類: (頂層編號；None＝給定的資料夾, 加 VN, 說明檔（WORDS 鍵或 None＝README.md）, 範本, 子資料夾)
    "stage": ("05", False, None, T_STAGE, []),
    "version": (None, True, None, T_VERSION, list(VSUB)),
    "meeting": ("01", False, None, T_MEETING, []),
    "discuss": ("02", False, None, T_DISCUSS, []),
    "deliver": ("03", False, "deliver", T_DELIVER, []),
    "paper": ("08", True, None, T_PAPER, PAPER_SUB),
}
ILLEGAL = re.compile(r'[<>:"/\\|?*]')
DATED, DATED_ANY = re.compile(r"^20\d{6}_"), re.compile(r"^(?:#_)?20\d{6}_")
TEMP = re.compile(r"(^~\$|^\.~lock|^__pycache__$|\.tmp$|^te?mp$|傳輸暫存|部署暫存|建置暫存)", re.I)
MOJIBAKE = re.compile("[\ufffd\u2500-\u257f]|[\u0080-\u00ff]{2,}")
CJK = re.compile("[\u3400-\u9fff]")
INLINE, BLOCK = re.compile(r"\[\[([^\[\]|]*)\|([^\[\]]*)\]\]"), re.compile(r"<<(.*?)\|(.*?)>>", re.S)
TEXT_EXT = {".md", ".txt", ".r", ".rmd", ".qmd", ".py", ".sh", ".js", ".json", ".yaml", ".yml", ".tsv", ".tex", ".ipynb"}


class Keep(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def tr(text, lang, **kw):
    """換成指定語言：zh 取中文、en 取英文、bi 英文在前（行內用 / 隔開，段落分兩段），再代入 {名稱}。"""
    if lang == "bi":
        text = BLOCK.sub(lambda m: m.group(2) + "\n\n" + m.group(1), text)
        text = INLINE.sub(lambda m: m.group(2) + " / " + m.group(1), text)
    else:
        k = 1 if lang == "zh" else 2
        text = BLOCK.sub(lambda m: m.group(k), text)
        text = INLINE.sub(lambda m: m.group(k), text)
    return text.format_map(Keep(kw))


def detect_lang(root, default="zh"):
    """看頂層編號資料夾的名稱投票：只有中文→zh、只有英文→en、兩者都有→bi。"""
    votes = []
    for e in (os.listdir(root) if root and os.path.isdir(root) else []):
        m = re.match(r"^\d\d_(.+)$", e)
        if m and os.path.isdir(os.path.join(root, e)):
            c, a = bool(CJK.search(m.group(1))), bool(re.search(r"[A-Za-z]", m.group(1)))
            votes.append("bi" if c and a else "zh" if c else "en")
    return max(sorted(set(votes)), key=votes.count) if votes else default


def words(lang, root=None):
    """該語言的固定名稱，加上專案裡實際的頂層資料夾名（f00～f10）。"""
    i = LANGS.index(lang)
    w = {k: v[i] for k, v in WORDS.items()}
    have = os.listdir(root) if root and os.path.isdir(root) else []
    for num, names, *_ in TOP:
        if num:
            hit = sorted(e for e in have if e.startswith(num + "_") and os.path.isdir(os.path.join(root, e)))
            w["f" + num] = hit[0] if hit else names[i]
    w["subs"] = ("、" if lang == "zh" else ", ").join(w[k] for k in VSUB)
    return w


def project_root(path):
    p = os.path.abspath(path)
    for _ in range(8):
        if os.path.isdir(p) and any(e.startswith("05_") and os.path.isdir(os.path.join(p, e)) for e in os.listdir(p)):
            return p
        p = os.path.dirname(p)
    return os.path.abspath(path)


def now():
    return dt.datetime.now(TZ)


def ymd(a):
    d = getattr(a, "date", None) or now().strftime("%Y%m%d")
    if not re.fullmatch(r"20\d{6}", d):
        sys.exit(f"日期要 YYYYMMDD：{d}")
    return d, f"{d[:4]}-{d[4:6]}-{d[6:]}"


def clean(name):
    name = name.strip().replace(" ", "_")
    if ILLEGAL.search(name) or "#" in name or name.endswith("."):
        sys.exit(f"名稱不能含 <>:\"/\\|?* 或 #，也不能以句點結尾：{name}")
    if len(name) > 24:
        print(f"⚠ 名稱 {len(name)} 字，建議 ≤ 24；細節寫進 README，路徑才不會超長")
    return name


def find_top(root, num):
    hits = [e for e in sorted(os.listdir(root)) if e.startswith(num + "_") and os.path.isdir(os.path.join(root, e))]
    if len(hits) != 1:
        sys.exit(f"{root} 底下 {num}_ 開頭的資料夾有 {len(hits)} 個（應為 1）：{hits}；沒有就先跑 init")
    return os.path.join(root, hits[0])


def next_v(folder, d):
    pat, n = re.compile(r"^(?:#_)?" + d + r"_V(\d+)(?:[_.]|$)"), 0
    for e in (os.listdir(folder) if os.path.isdir(folder) else []):
        m = pat.match(e)
        n = max(n, int(m.group(1))) if m else n
    return n + 1


def cmd_init(a):
    root, log, rows = os.path.abspath(a.root), [], []
    found = detect_lang(root, None)
    lang = a.lang or found or "zh"
    if found and a.lang and found != a.lang:
        log.append((f"注意：既有資料夾是 {found}，這次指定 {a.lang}；既有的不改名，只補缺的", root))
    i, (_, iso) = LANGS.index(lang), ymd(a)
    name, W = a.name or os.path.basename(root), words(lang, root)
    skip = {x.strip() for x in (a.skip or "").split(",") if x.strip()}
    have = [e for e in (os.listdir(root) if os.path.isdir(root) else []) if os.path.isdir(os.path.join(root, e))]

    def put(path, text=None, src=None):
        if os.path.exists(path):
            return log.append(("略過（已存在）", path))
        log.append(("新增", path))
        if a.dry_run:
            return
        os.makedirs(path if text is None and src is None else os.path.dirname(path), exist_ok=True)
        if src:
            shutil.copy2(src, path)
        elif text is not None:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)

    for num, names, p_in, p_out, note in TOP:
        if (num and num in skip) or skip & set(names):
            continue
        same = [e for e in have if (e.startswith(num + "_") if num else e in names)]
        d = os.path.join(root, same[0] if same else names[i])
        if same and same[0] != names[i]:
            log.append((f"沿用既有 {same[0]}，不另建 {names[i]}", d))
        rows.append(f"| `{os.path.basename(d)}\\` | {tr(p_in, lang, **W)} | {tr(p_out, lang, **W)} |")
        put(d)
        if names[0] == "_backup":
            put(os.path.join(d, "INDEX.md"), tr(BACKUP_INDEX, lang, **W).replace("{name}", name))
            continue
        body = f"# {os.path.basename(d)}\n\n- [[放|Put here]]{{c}}{p_in}\n- [[不放|Not here]]{{c}}{p_out}\n\n{note}"
        put(os.path.join(d, "README.md"), tr(body, lang, **W).rstrip() + "\n")
        if num == "00":
            put(os.path.join(d, W["log"]), tr(LOG, lang, iso=iso, **W))
        if names[0] == "_tools":
            me = os.path.abspath(__file__)
            if os.path.abspath(os.path.join(d, "research_folder.py")) != me:
                put(os.path.join(d, "research_folder.py"), src=me)
            src_tools = a.sync_from and (a.sync_from if os.path.basename(os.path.normpath(a.sync_from)) == "_tools"
                                         else os.path.join(a.sync_from, "_tools"))
            for f in (("sync_docs.py", "ref.docx") if src_tools else ()):
                if os.path.exists(os.path.join(src_tools, f)):
                    put(os.path.join(d, f), src=os.path.join(src_tools, f))
                    if f.endswith(".py") and not a.dry_run:
                        src_name = os.path.basename(os.path.dirname(os.path.abspath(src_tools)))
                        left = neutralize(os.path.join(d, f), src_name, W["this"])
                        log.append((f"已把來源專案名稱「{src_name}」換成「{W['this']}」" +
                                    (f"；仍有 {'、'.join(left)}，請人工檢查" if left else ""), os.path.join(d, f)))
    desc = a.desc or tr("[[（一句話：研究問題與合作單位）|(one sentence: research question and collaborators)]]", lang)
    text = tr(ROOT, lang, iso=iso, **W).replace("{rows}", "\n".join(rows)).replace("{name}", name).replace("{desc}", desc)
    put(os.path.join(root, "README.md"), text)
    for act, p in log:
        print(f"{act}：{os.path.relpath(p, root)}")
    print("（預演，沒有寫入；確認後拿掉 --dry-run）" if a.dry_run else
          f"完成（語言：{W['langname']}）。下一步：填根目錄 README 的一句話與現行版本；有 sync_docs.py 就跑一次。")


def cmd_new(a):
    num, versioned, rkey, tpl, subs = KINDS[a.kind]
    where = os.path.abspath(a.where)
    root = project_root(where) if num is None else where
    parent = where if num is None else find_top(where, num)
    if not os.path.isdir(parent):
        sys.exit(f"找不到資料夾：{parent}")
    if a.kind == "version" and not any(x.startswith("05_") for x in parent.split(os.sep)):
        print("⚠ 這個位置不在 05_ 底下；分析版本通常放在 05 的某個階段資料夾裡")
    lang = a.lang or detect_lang(root)
    W, (d, iso) = words(lang, root), ymd(a)
    label = clean(a.label)
    folder = f"{d}_V{next_v(parent, d)}_{label}" if versioned else f"{d}_{label}"
    path = os.path.join(parent, folder)
    if os.path.exists(path):
        sys.exit(f"已存在：{path}")
    for s in [""] + [W.get(x, x) for x in subs]:
        os.makedirs(os.path.join(path, s), exist_ok=True)
    with open(os.path.join(path, W[rkey] if rkey else "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(tr(tpl, lang, iso=iso, **W).replace("{title}", folder))
    print(path)
    print("記得：上一層 README 的表格補一列；成為現行版本時更新根目錄 README 的「現行版本」與工作日誌。")


def cmd_next_id(a):
    d, _ = ymd(a)
    print(f"{d}_V{next_v(os.path.abspath(a.where), d)}")


def neutralize(path, src_name, repl):
    """從別的專案複製來的文字檔：把來源專案名稱（含英數與中文間加空白的寫法）換成 repl，回傳仍殘留的英數代號。"""
    spaced = re.sub(r"(?<=[A-Za-z0-9])(?=[^\x00-\x7f])|(?<=[^\x00-\x7f])(?=[A-Za-z0-9])", " ", src_name)
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    for v in sorted({src_name, spaced}, key=len, reverse=True):
        text = text.replace(v, repl)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return [w for w, rx in matchers(re.findall(r"[A-Za-z][A-Za-z0-9]+", src_name)) if rx.search(text)]


def matchers(words_):
    """英數字詞比對整個詞（不分大小寫），中文直接比對。"""
    return [(w, re.compile((r"(?<![A-Za-z0-9])" + re.escape(w) + r"(?![A-Za-z0-9])") if w.isascii() else re.escape(w), re.I))
            for w in words_ if w]


def content_hits(path, low, rxs):
    """文字檔讀全文；docx／pptx／xlsx 讀裡面的 XML。回傳命中的字詞。"""
    try:
        if low.endswith(tuple(TEXT_EXT)) and os.path.getsize(path) <= 5 * 1024 ** 2:
            with open(path, encoding="utf-8", errors="ignore") as f:
                blob = f.read()
        elif low.endswith((".docx", ".pptx", ".xlsx")) and os.path.getsize(path) <= 50 * 1024 ** 2:
            with zipfile.ZipFile(path) as z:
                blob = "\n".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith(".xml"))
        else:
            return []
    except (OSError, zipfile.BadZipFile):
        return []
    return [w for w, rx in rxs if rx.search(blob)]


def cmd_log(a):
    root = os.path.abspath(a.root)
    d00, lang = find_top(root, "00"), a.lang or detect_lang(root)
    have = [x for x in WORDS["log"] if os.path.exists(os.path.join(d00, x))]
    p = os.path.join(d00, have[0] if have else WORDS["log"][LANGS.index(lang)])
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            old = f.read()
    else:
        old = tr(LOG_HEAD, lang)
    entry = f"## {now():%Y-%m-%d %H:%M}\n" + "".join(f"- {x.strip()}\n" for x in re.split(r"[\n；]", a.text) if x.strip())
    i = old.find("\n## ")
    new = old[:i + 1] + entry + "\n" + old[i + 1:] if i >= 0 else old.rstrip("\n") + "\n\n" + entry
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)
    print(f"已加到 {os.path.relpath(p, root)} 最上面")


def cmd_status(a):
    top, rows = find_top(os.path.abspath(a.root), "05"), []
    for stage in sorted(os.listdir(top)):
        sp = os.path.join(top, stage)
        if not os.path.isdir(sp) or stage.startswith(("00_", "_")):
            continue
        for v in sorted(os.listdir(sp)):
            vp, st = os.path.join(sp, v), "（沒有 README）"
            if not (os.path.isdir(vp) and DATED_ANY.match(v)):
                continue
            if os.path.exists(os.path.join(vp, "README.md")):
                st = "（README 沒有狀態行）"
                with open(os.path.join(vp, "README.md"), encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        if line.startswith("**") and ("狀態" in line[:24] or "Status" in line[:24]):
                            s = re.split(r"[：:]", line, maxsplit=1)[-1].strip()
                            st = "草稿（範本預設，未更新）" if ("可改為" in s or "options:" in s or s.startswith("草稿（現行")) else s[:60]
                            break
            rows.append(f"| `{stage}\\{v}\\` | {st} |")
    print("| 分析版本 | 狀態 |\n|---|---|\n" + "\n".join(rows) if rows else "05 底下還沒有分析版本。")


def walk(root, budget):
    """scandir 走訪：略過根目錄的 _backup／_to_delete／_archive，也不進入各層的同類資料夾與 __pycache__、.git；逾時回傳 (None, None)；空資料夾回傳 (rel, "EMPTY")。"""
    t0, stack = time.time(), [""]
    while stack:
        rel = stack.pop()
        if time.time() - t0 > budget:
            yield None, None
            return
        try:
            items = list(os.scandir(os.path.join(root, rel) if rel else root))
        except OSError:
            continue
        if rel and not items:
            yield rel, "EMPTY"
        for e in items:
            if not rel and e.name in SKIP_SCAN:
                continue
            r = f"{rel}/{e.name}" if rel else e.name
            yield r, e
            if e.is_dir(follow_symlinks=False) and not (e.name in NO_DESCEND or e.name.startswith("_backup")):
                stack.append(r)


def cmd_audit(a):
    root = os.path.abspath(a.root)
    base = len(a.win_root.rstrip("\\/")) + 1 if a.win_root else 60
    keys = "toolong illegal mojibake dupnum forbid temp nested noreadme deep hash space nodate toplevel longname oldreadme nodocx big empty"
    F = {k: [] for k in keys.split()}
    rxs = matchers([w.strip() for w in (a.forbid or "").split(",")])
    readmes = {"README.md", "README.docx"} | set(WORDS["deliver"])
    sync, n, cut, t0 = os.path.exists(os.path.join(root, "_tools", "sync_docs.py")), 0, False, time.time()
    for rel, e in walk(root, a.budget):
        if rel is None:
            cut = True
            break
        w = rel.replace("/", "\\")
        if e == "EMPTY":
            if os.path.basename(rel) not in STD_SUB:
                F["empty"].append(w)
            continue
        n += 1
        name, isdir, parts = e.name, e.is_dir(follow_symlinks=False), rel.split("/")
        full, low, top = base + len(rel), e.name.lower(), parts[0]
        if full > 259 or (not isdir and low.endswith((".xlsx", ".xlsm", ".xls", ".csv")) and full > 218):
            F["toolong"].append((full, w))
        for k, hit in (("illegal", ILLEGAL.search(name) or name != name.rstrip(" .")), ("hash", "#" in name),
                       ("space", " " in name), ("mojibake", MOJIBAKE.search(name)), ("temp", TEMP.search(name)),
                       ("oldreadme", name.startswith(("README_舊", "README_old")) and
                        not any(x in rel for x in WORDS["oldreadmes"]))):
            if hit:
                F[k].append(w)
        if len(name) > 40:
            F["longname"].append((len(name), w))
        if rxs:
            got = sorted({x for x, rx in rxs if rx.search(name)} | set([] if isdir else content_hits(e.path, low, rxs)))
            if got:
                F["forbid"].append(("、".join(got), w))
        if isdir and len(parts) > 1 and (name.startswith("_backup") or name in ("_to_delete", "_archive")):
            F["nested"].append(w)
        if isdir and top.startswith("05_") and len(parts) >= 6:
            F["deep"].append((len(parts) - 1, w))
        unit = isdir and not name.startswith("00_") and (
            (len(parts) == 2 and top[:3] in ("01_", "02_", "03_", "05_", "08_")) or
            (len(parts) == 3 and top.startswith("05_") and bool(DATED_ANY.match(name))))
        if unit:
            if len(parts) == 2 and not DATED.match(name) and "#" not in name:
                F["nodate"].append(w)
            if not readmes & set(os.listdir(e.path)):
                F["noreadme"].append(w)
        if sync and not isdir and low.endswith(".md") and "summaries" not in parts \
                and not os.path.exists(e.path[:-3] + ".docx"):
            F["nodocx"].append(w)
        if not a.no_size and not isdir and top != "Data":
            try:
                mb = e.stat(follow_symlinks=False).st_size / 1024 ** 2
                if mb > 200:
                    F["big"].append((round(mb), w))
            except OSError:
                pass
    nums = {}
    for e in sorted(os.listdir(root)):
        if os.path.isdir(os.path.join(root, e)):
            m = re.match(r"^(\d\d)_", e)
            if m:
                nums.setdefault(m.group(1), []).append(e)
            elif not e.startswith("_") and e != "Data":
                F["toplevel"].append(e)
    F["dupnum"] = [f"{k}：{'、'.join(v)}" for k, v in nums.items() if len(v) > 1]
    lang = detect_lang(root)
    out = [f"# 資料夾健檢：{os.path.basename(root)}（{now():%Y-%m-%d %H:%M}）", "",
           f"掃描 {n} 項（略過 _backup、_to_delete、_archive），{time.time() - t0:.0f} 秒；專案語言 {lang}；"
           f"Windows 根目錄以 {base - 1} 字元計" + ("（未給 --win-root，估計值）。" if not a.win_root else "。")]
    if cut:
        out.append(f"**{a.budget} 秒到，只掃了一部分**；可對子資料夾分次跑。")
    sections = [
        ("需要處理（會打不開或出錯）", [
            ("路徑過長", "toolong", "Excel 開檔上限 218 字元、其他 259；縮短上層名稱或減少層數。"),
            ("Windows 不合法字元或結尾空白／句點", "illegal", ""),
            ("疑似亂碼檔名", "mojibake", "多半是 zip 編碼不符：`unzip -O cp950` 重解，核對後舊的移到 _to_delete。"),
            ("頂層編號重複", "dupnum", "一個號碼只能有一個資料夾。"),
            ("出現不該有的字詞（--forbid）", "forbid", "多半是從參考專案帶進來的：名稱、README、範例改成本專案的說法；複製來的工具只改註解與說明字串。")]),
        ("建議修正（新東西照新規則；既有的要改名先問使用者）", [
            ("暫存或建置殘留", "temp", "移到 `_to_delete\\YYYYMMDD_說明\\`；暫存改放工作階段暫存區。"),
            ("散在各層的 _backup／_to_delete／_archive", "nested", "集中到根目錄的同名資料夾（保留相對路徑），內容不檢查。"),
            ("沒有 README 的階段／版本／會議／交付", "noreadme", ""),
            ("05 底下太深（≥ 6 層）", "deep", "分析版本內最多再分兩層。"),
            ("名稱含 #", "hash", "狀態不寫在名稱；既有的不改名，改記在 README。"),
            ("名稱含空白", "space", "程式路徑要加引號；新名稱用底線。"),
            ("缺日期前綴", "nodate", "01、02、03、08 的項目與 05 的階段要 `YYYYMMDD_` 開頭。"),
            ("不在標準清單的頂層資料夾", "toplevel", "併入標準資料夾，或在根目錄 README 說明用途。")]),
        ("參考", [
            ("名稱超過 40 字", "longname", "名稱只留「做什麼」，細節寫進 README。"),
            ("散落的舊說明 README_舊*／README_old*", "oldreadme", "可集中到 00 的舊版說明資料夾。"),
            ("有 .md 沒 .docx", "nodocx", "跑 `python3 _tools/sync_docs.py .`。"),
            ("大檔（> 200 MB，不含 Data）", "big", "確認該放 Data、_archive，或移出 OneDrive。"),
            ("空資料夾", "empty", "")])]
    for head, items in sections:
        out += ["", f"## {head}"]
        if not any(F[k] for _, k, _ in items):
            out.append("- 無")
        for title, k, tip in items:
            v = sorted(F[k], reverse=True) if F[k] and isinstance(F[k][0], tuple) else F[k]
            if not v:
                continue
            out.append(f"- **{title}**：{len(v)} 項。{tip}")
            out += [f"  - {x[0]}　`{x[1]}`" if isinstance(x, tuple) else f"  - `{x}`" for x in v[:a.examples]]
            if len(v) > a.examples:
                out.append(f"  - …其餘 {len(v) - a.examples} 項")
    missing = [t[1][LANGS.index(lang)] for t in TOP if t[0] and t[0] not in nums]
    if missing:
        out.append(f"- **未建立的標準資料夾**：{'、'.join(missing)}（用不到可以不建；編號保留，不挪作他用）")
    text = "\n".join(out) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)


def count(p):
    if os.path.isfile(p):
        return 1, os.path.getsize(p)
    fs = [os.path.join(r, x) for r, _, xs in os.walk(p) for x in xs]
    return len(fs), sum(os.path.getsize(x) for x in fs)


def cmd_move(a):
    root = os.path.abspath(a.root)
    norm = lambda s: s.strip().strip('"').replace("\\", "/").strip("/")
    base = len(a.win_root.rstrip("\\/")) + 1 if a.win_root else 60
    plan = []
    with open(a.map, encoding="utf-8-sig") as f:
        for line in f:
            if line.strip() and not line.startswith("#"):
                cols = line.rstrip("\n").split("\t")
                if len(cols) < 2:
                    sys.exit(f"每列要「舊路徑<TAB>新路徑」：{line!r}")
                old, new = norm(cols[0]), norm(cols[1])
                o, nw = os.path.join(root, old), os.path.join(root, new)
                why = "來源不存在" if not os.path.exists(o) else "目標已存在（不覆蓋）" if os.path.exists(nw) else ""
                if not why:
                    inner = [os.path.relpath(os.path.join(r, x), o) for r, ds, xs in os.walk(o) for x in ds + xs]
                    longest = base + len(new) + max([len(x) + 1 for x in inner] + [0])
                    why = f"搬後最長路徑 {longest} 字元（> 218）" if longest > 218 else ""
                plan.append((old, new, why))
                print(f"{'✗ ' + why if why else '✓'}　{old}  →  {new}")
    if not a.apply:
        return print("（預演，沒有搬動；全部 ✓ 且使用者同意後加 --apply）")
    if any(w for *_, w in plan):
        sys.exit("有 ✗ 的列，先修正對照表")
    d00 = find_top(root, "00")
    have = [x for x in WORDS["movelogs"] if os.path.isdir(os.path.join(d00, x))]
    logdir = os.path.join(d00, have[0] if have else WORDS["movelogs"][LANGS.index(detect_lang(root))])
    os.makedirs(logdir, exist_ok=True)
    logp = os.path.join(logdir, f"{now():%Y%m%d-%H%M}_{clean(a.note or 'move')}.tsv")
    with open(logp, "w", encoding="utf-8-sig", newline="\n") as lg:
        lg.write("時間 time\t舊路徑 old\t新路徑 new\t檔數 files\t位元組 bytes\t結果 result\n")
        for old, new, _ in plan:
            o, nw = os.path.join(root, old), os.path.join(root, new)
            before = count(o)
            os.makedirs(os.path.dirname(nw), exist_ok=True)
            try:
                os.rename(o, nw)
                res = "成功 ok" if count(nw) == before and not os.path.exists(o) else f"數量不符 mismatch {before}→{count(nw)}"
            except OSError as err:
                res = f"失敗 failed：{err}"
            bs = "\\"
            lg.write(f"{now():%Y-%m-%d %H:%M}\t{old.replace('/', bs)}\t{new.replace('/', bs)}\t{before[0]}\t{before[1]}\t{res}\n")
            print(f"{res}　{old} → {new}")
    print(f"搬移紀錄：{os.path.relpath(logp, root)}")
    needles = []
    for old, _, _ in plan:
        needles += [(old, old), (old.replace("/", "\\"), old)]
        if len(os.path.basename(old)) >= 10:
            needles.append((os.path.basename(old), "名稱 " + os.path.basename(old)))
    skip_words = set(WORDS["movelogs"]) | set(WORDS["oldreadmes"])
    hits = {}
    for rel, e in walk(root, a.budget):
        if rel is None or e == "EMPTY" or e.is_dir() or any(x in rel for x in skip_words) \
                or os.path.splitext(e.name)[1].lower() not in TEXT_EXT:
            continue
        try:
            if e.stat().st_size <= 5 * 1024 ** 2:
                with open(e.path, encoding="utf-8", errors="ignore") as fh:
                    text = fh.read()
                hits.update({rel: hits.get(rel, set()) | {lab for nd, lab in needles if nd in text}})
        except OSError:
            pass
    hits = {k: v for k, v in hits.items() if v}
    print("\n仍寫著舊路徑或舊名稱的文字檔（先照 backup-before-edit 備份再改；程式裡的 ../ 相對路徑掃不到，要另外看）："
          if hits else "沒有文字檔寫著舊路徑（程式裡的 ../ 相對路徑掃不到，要另外看）。")
    for k, v in sorted(hits.items()):
        print(f"  {k}　← {'；'.join(sorted(v))}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=VERSION)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    for x in ("root", "--name", "--desc", "--skip", "--sync-from", "--date"):
        p.add_argument(x)
    p.add_argument("--lang", choices=LANGS)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(f=cmd_init)
    p = sub.add_parser("new")
    p.add_argument("kind", choices=list(KINDS))
    for x in ("where", "label", "--date"):
        p.add_argument(x)
    p.add_argument("--lang", choices=LANGS)
    p.set_defaults(f=cmd_new)
    p = sub.add_parser("next-id")
    for x in ("where", "--date"):
        p.add_argument(x)
    p.set_defaults(f=cmd_next_id)
    p = sub.add_parser("log")
    for x in ("root", "text"):
        p.add_argument(x)
    p.add_argument("--lang", choices=LANGS)
    p.set_defaults(f=cmd_log)
    p = sub.add_parser("status")
    p.add_argument("root")
    p.set_defaults(f=cmd_status)
    p = sub.add_parser("audit")
    for x in ("root", "--win-root", "--out", "--forbid"):
        p.add_argument(x)
    p.add_argument("--examples", type=int, default=8)
    p.add_argument("--budget", type=int, default=150)
    p.add_argument("--no-size", action="store_true")
    p.set_defaults(f=cmd_audit)
    p = sub.add_parser("move")
    for x in ("root", "map", "--note", "--win-root"):
        p.add_argument(x)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--budget", type=int, default=150)
    p.set_defaults(f=cmd_move)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
```