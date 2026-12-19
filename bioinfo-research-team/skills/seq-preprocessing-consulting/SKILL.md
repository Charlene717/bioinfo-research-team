---
name: "seq-preprocessing-consulting"
description: "接到定序公司（如 Novogene）交付的 bulk RNA-seq、CUT&RUN 等原始資料，要在 Windows＋WSL 工作站用 nf-core 前處理，並做資料驗證、資料夾整理、手把手操作流程（Word）、陪跑、QC 對照報告與交付時使用。"
---

# 定序資料前處理接案流程

整理自 一位臨床委託人第二批 bulk RNA-seq（2026-10），並補上第三批 CUT&RUN（2026-11）的經驗。目的：下次做同類工作時，不必再從頭摸索、反覆調整。

整體順序：開工前確認 → 收到資料先驗證與整理 → 寫手把手操作流程 → 陪她跑 → QC 對照報告 → 交付與收尾。

## 0. 開工前

1. **先讀專案文件**（Projects 工具）：`claude/<案名>-bulk-rnaseq-runbook.md`（交接手冊）、`claude/<案名>-bulk-rnaseq-操作流程.md`（RNA-seq 手把手範本）、`claude/<案名>-cutrun-操作流程.md`（CUT&RUN 範本）。新批次從最接近的範本改，不要從零寫。目前專案沒有這些文件時，照本 Skill 第 2 節的骨架重寫。
2. **讀記憶裡的 storage 檔**：2026-11 她把舊批次的 BAM、fastq 和**小鼠 STAR／Salmon index 搬到了 F 槽**。下次跑 RNA-seq 前，要先搬回 `~/rnaseq-pipeline/results/genome/index/`，或改第 9 步的 index 路徑。先詢問她放在 F 槽的哪裡。WSL 裡的 Docker images 要保留，不要 prune。
3. **確認自己碰得到什麼**：雲端工作區碰不到她的 WSL。連結電腦時，`device_bash` 是另一台 Linux VM，只看得到她連結的資料夾（掛在 `$HOME/mnt/<資料夾名>`，例如 `D:\OneDrive\Consulting` 對應 `$HOME/mnt/Consulting`）。前處理由她在 WSL 照操作流程跑；Claude 負責驗證、寫文件、看她貼回的輸出、讀 OneDrive 上的結果。
4. **環境現況（2026-12；每次都用指令重新確認，不要照抄舊數字）**

| 項目 | 值 |
|---|---|
| WSL | Ubuntu 24.04，虛擬磁碟 `G:\WSL\Ubuntu\ext4.vhdx`，帳號 `<帳號>`；從 PowerShell 進入：`wsl -d Ubuntu --cd ~` |
| Nextflow | 系統裝的是 26.04.6，**不要更新**（啟動時的「new version available」忽略） |
| 資源 | WSL 有 14 核心／200 GB；`run_rnaseq.sh` 自動取用 12 核心／160 GB／同時 13 個工作（舊文件寫的「12 核心／160 GB」是使用上限，不是硬體規格） |
| 腳本 | `~/rnaseq-pipeline`（主版本在 `D:\OneDrive\Consulting\<委託案>\Bulk RNA-seq_<日期>\pipeline\`）；CUT&RUN 用 `~/cutandrun-pipeline` |
| 參考 | `~/references`：小鼠 `GRCm39.primary_assembly.genome.fa`＋`gencode.vM39.primary_assembly.annotation.gtf`；人類 GRCh38＋gencode v50 |

5. **她的工作偏好**
   - 用中文。文件交 Word：md 存在專案當原始檔，docx 由 md 轉出。
   - 不確定的事用 AskUserQuestion 給選項，不要在文字裡列一串問題。
   - 改既有檔案前照 backup-before-edit：先確認她沒改過。
   - **刪任何東西前都要先問**，包括 Claude 自己的暫存檔。
   - 替她擬給客戶的訊息：稱「委託人」等職稱，用「詢問」不用「問」；先給她看，她同意了才送。

## 1. 收到資料：驗證與整理（Claude 用 device_bash 做）

### 1-1 先確認是什麼資料

- 讀 tar 目錄，不必解壓，幾秒就出來：`tar -tvf X.tar | head -80`。看樣本數、每個樣本幾個檔、lane、flowcell、library ID。tar 內的順序不是字母順序。
- **不要假設資料類型**：某委託案 第三批原本說是 bulk RNA-seq，實際上是 CUT&RUN。要看客戶附的 design.csv 或 samplesheet、檔名、Novogene 報告。
- 物種：先詢問客戶，最快。工作區連不到 NCBI、沒辦法 BLAST 時，用 1-3 的 k-mer 比對法。第一批就是因為假設人類，白跑了 3.5 小時（比對率只有 4%），所以**每批都要驗物種**。

### 1-2 完整性

- tar 大小對照 `checkSize.xls`：`stat -c %s`。
- **逐檔 MD5**：從 tar 串流計算，不解壓，對照 tar 內各樣本的 `MD5.txt`。device_bash 每次呼叫最多 180 秒，背景程序在呼叫結束後會被收掉，所以要寫成可續跑的迴圈分多次呼叫（附錄 B）。整包 tar 的 MD5 一次要讀完 28.8 GB，做不到；逐檔驗其實更直接。
- 讀取兩個要點：
  - 取單一成員用 `tar -xOf T --occurrence=1 "<成員>"`，找到就停。
  - 抽 reads 用 `sed -n '100001,300000p;300000q'`。少了最後的 `q`，會把整個檔解壓讀完。

### 1-3 物種 k-mer 比對（沒有網路時）

- 參考：已確認物種的舊批次，取 2 個樣本，各 20 萬條 R1。
- 基準：舊批次的另一個樣本（同物種基準線）。
- 測試：新批次的每個樣本，各 2 萬條就夠；10 個樣本一次跑完約 30 秒。
- 加 `--sim 0.01,0.07,0.15`，做出「不同物種」的對照組。
- 判讀：測試樣本跟基準在同一水準，就是同物種；只要有 7% 的序列差異，≥90% 吻合的比例就會掉到 0。某委託案 第二批實測：基準 64.6%、新批次 63.8–66.0%、模擬 1% 是 20.8%、7% 和 15% 都是 0%。
- 程式見附錄 A。最終確認看跑完後的 STAR unique %。

### 1-4 整理資料夾（每批都一樣）

```
<批次資料夾>\
├─ 00_原始資料\               客戶給的原始交付（tar、MD5.txt、checkSize.xls、design.csv…），不改不刪
├─ 01_文件\                   交接手冊、操作流程（Word）
├─ 02_資料驗證\               MD5逐檔驗證_<日期>.txt、物種確認_kmer比對_<日期>.txt、species_kmer_check.py；跑完再加 STAR比對率、QC對照報告
└─ 03_Pre-processing results\  跑完放 counts\、multiqc\、pipeline_info\、samplesheet、run log
```

- 在同一顆磁碟上 `mv` 是瞬間完成的；搬完確認 tar 大小沒變。
- **tar 不在 OneDrive 裡解壓**：會多佔空間又觸發上傳。解壓到 WSL 再跑。
- 驗證紀錄寫成純文字放進 `02_資料驗證`。Claude 工作區裡的暫存檔在工作階段結束時會消失。

## 2. 寫手把手操作流程（Word）

### 2-1 先讀，再寫

- 讀實際的腳本：`run_rnaseq.sh`、`02_check_data.sh`、`01_make_samplesheet.py`、`04_test_run.sh`、`project.conf`，以及上一批的 `README_操作說明`。指令、預期輸出、警告訊息都以腳本為準。
- 用上一批的 `pipeline_info/execution_trace_*.txt` 算出（附錄 C）：總時間、步驟數、各步驟最長耗時、「開跑後 N 分鐘已送出幾個步驟」的節奏表。這是時間估計和陪跑判讀的依據。
- 預期值要寫具體：
  - 每個樣本 fq.gz 的大小：從 tar 目錄算，以 GiB 為單位。
  - 樣本數；samplesheet 列數＝樣本數 × lane 數，再加 1 行標題。
  - 基因數：同一份註解應該跟上一批相同，GENCODE M39 是 78,348。

### 2-2 文件格式（從 PowerShell 開始）

- 開頭放三張表：
  - 標籤說明：PowerShell、Ubuntu、DISKPART、虛線框各代表什麼。
  - 路徑對照：Windows 的 `D:\...` 對應 Ubuntu 的 `/mnt/d/...`；`\\wsl$\Ubuntu\home\<帳號>\` 對應 `~`。
  - 流程總覽：步驟、視窗、時間、要不要盯著。
- 每一步的寫法：要做什麼 → 指令框 → 「應該看到：」加畫面範例 → 「✅ 確認點」（粗體列出要核對的值）→ 「出錯時」。
- 指令框標上語言，轉 Word 時會變成顏色標籤：```powershell、```bash（Ubuntu）、```diskpart。畫面範例用 ```text，會轉成白底虛線框，表示不用貼。
- 路徑有空格一律加雙引號，並註明「複製時連引號一起」。
- 只是檢查、不會改動東西的步驟（環境、腳本比對、參考檔）可以合併成一次貼。

### 2-3 步驟骨架（RNA-seq；CUT&RUN 的差異見 2-4）

| 步 | 內容與要點 |
|---|---|
| 0 | **PowerShell**：`powercfg /change standby-timeout-ac 0` 和 `powercfg /change hibernate-timeout-ac 0`；到設定畫面暫停 Windows Update；`(Get-Item "<tar>").Length` 對照 checkSize；OneDrive 狀態要是綠勾；`[math]::Round((Get-PSDrive G).Free / 1GB)` 要 ≥ 400，不夠就先刪舊 work，再壓縮虛擬磁碟 |
| 1 | `wsl -d Ubuntu --cd ~`；`whoami` 不能是 root；`docker run --rm hello-world \| grep Hello`；`nextflow -version`；`nproc`、`free -g` |
| 2 | 用 `cmp -s` 比對 WSL 和 OneDrive 主版本的 6 個腳本；`grep '^SPECIES' project.conf` |
| 3 | 確認參考檔和 index 都在：`index/star/SA`、`index/salmon/versionInfo.json`、`du -sh`。index 在 F 槽就先搬回 |
| 4 | 先確認上一批的結果已經在 OneDrive，再 `rm -rf` 上一批的 work；`df -h ~` 的 Avail 要 ≥ 400G。**只刪 work，不刪 results**（裡面有 index 和 BAM） |
| 5 | 解壓到 `~/data/<日期>`，不要直接在 /mnt/d 上跑；核對樣本資料夾數、fq.gz 數、`du -sh` |
| 6 | `02_check_data.sh <dir> --skip-md5`（MD5 已經驗過），附上各樣本大小表 |
| 7 | `01_make_samplesheet.py ... -o samplesheet_<日期>.csv`；核對樣本數、列數、`wc -l` |
| 8 | 迷你測試，可選。用 `TESTROOT=~/rnaseq-pipeline/testrun_<日期>` 跟舊的測試隔開；關鍵字寫 chr22，小鼠會自動改用 chr19；最後一行「接下來執行 onesample」忽略 |
| 9 | `setsid nohup bash -c '... DATA_DIR=... OUTDIR=..._<日期> WORKDIR=..._<日期> bash run_rnaseq.sh --star_index ... --salmon_index ...' < /dev/null > run_<日期>.log 2>&1 &`。9-2：`head -25 log`，核對物種、三個路徑都有日期、可用空間。9-3：十分鐘後跑 `grep -a 'Submitted process' .nextflow.log \| grep -c -E 'STAR_GENOMEGENERATE\|SALMON_INDEX'`，要是 0 |
| 10 | 看進度：`pgrep`、`.nextflow.log` 裡的 Submitted 數、`docker ps -q \| wc -l`，對照上一批的節奏表。卡住的定義：Submitted 兩小時沒增加，**而且**容器數是 0。中斷了就原封不動重貼第 9 步（會自動接續） |
| 11 | 要有 `Pipeline completed successfully`，而且後面沒有 `with skipped sample(s)`（有 skipped 時離開碼仍是 0）；核對基因數；STAR `Log.final.out` 迴圈接 `\| tee`，存到 `02_資料驗證\STAR比對率_<日期>.txt`（unique 85–95%、mismatch < 0.5%） |
| 12 | 把 `star_salmon/salmon.merged.*.tsv`（10 個檔）、`multiqc`、`pipeline_info`、samplesheet、log 複製到 `03_Pre-processing results`；在 PowerShell 用 `Invoke-Item "<multiqc_report.html>"` 打開報告；BAM 留在 WSL |
| 13 | 確認結果都沒問題，才刪 `work_<日期>` 和 `~/data/<日期>`（刪了就不能接續）；results 要保留。壓縮虛擬磁碟：系統管理員 PowerShell 執行 `wsl --shutdown` → `diskpart` → `select vdisk file="G:\WSL\Ubuntu\ext4.vhdx"` → `attach vdisk readonly` → `compact vdisk` → `detach vdisk` → `exit`。恢復睡眠：`powercfg /change standby-timeout-ac 30` |
| 14 | 疑難排解表（見第 3 節） |
| 附錄 | 指令總表（PowerShell 和 Ubuntu 分開）、上一批的 QC 參考值、檔案位置 |

### 2-4 CUT&RUN 等其他流程的差異（第三批經驗）

- 用 nf-core/cutandrun 3.2.2。它是 2024 年的流程，**Nextflow 固定用 24.10.6**（設在 `cutandrun.conf` 的 `CUTRUN_NXF_VER`），系統的 26.04.6 不動。用官方測試資料做相容性測試，這步**必做**。
- 監看指令要跟著改成 `pgrep -f 'nf-core/cutandrun'`。用 `nextflow-26` 的話會一直顯示「已結束」。
- 樣本表用客戶給的 `nfcore_samplesheet.csv`，只換成本機路徑。第一次要先建 Bowtie2 index，約 1.5–3 小時。
- GRCm39 沒有官方的 blacklist。沒有 spike-in 資訊時用 CPM 正規化；`--macs_gsize` 用小鼠的有效基因體大小。
- 通用原則：舊流程搭配新版 Nextflow，要先查相容性；所有參數寫進 YAML，用 `-params-file` 傳入。Nextflow 26 的新解析器會把命令列的 `--xxx` 一律當成字串。

### 2-5 交付文件前的檢查

- 把 md 裡所有 `D:\...` 和 `/mnt/d/...` 的路徑抽出來，在電腦上逐一確認存在（`/mnt/d/OneDrive\Consulting/...` 對應 `$HOME/mnt/Consulting/...`）。只有「跑完才會產生」的檔案可以不存在。
- 用附錄 D 轉成 docx，再用 `soffice --headless --convert-to pdf` 和 `pdftoppm` 逐頁看（四頁拼成一張圖看比較省）。檢查標籤、表格欄寬、圖片、分頁位置。
- md 寫回專案，docx 放進 `01_文件`。覆蓋前先比對電腦上那份的 md5，確認還是上次交出的版本。

## 3. 陪跑：看她貼回的輸出

- 每一步都對照確認點，回覆通過，或指出哪裡不對，再給下一段指令。她看到的數字跟文件不同時，說明原因，並順手修正文件（用實際輸出取代原本的估計）。
- **看起來像出錯、其實正常的訊息**（要事先寫進文件）：

| 訊息 | 說明 |
|---|---|
| `[1]+ Done setsid nohup ...` | setsid 把流程交給新的行程後自己先結束；用 pgrep 確認流程還在跑 |
| `Nextflow 26.x is available` | 忽略，不要更新 |
| ``WARN: The operator `first` is useless ...`` | nf-core 程式碼本身的提醒，忽略 |
| run log 裡的進度表好幾小時都沒變 | 背景執行時不會即時更新；改看 `.nextflow.log` 的 Submitted 數 |
| Submitted 數停在 100 左右好幾小時 | STAR 一次只跑一個樣本（每個約 19–21 分鐘，共 10 個），Qualimap 一次跑兩個（每個約 30 分鐘）；容器數大於 0 就正常 |
| `<帳號>@...$: No such file or directory`、`已送出步驟：101: command not found` | 把畫面上的文字貼回去了（在終端機裡按右鍵就是貼上）；無害。要複製畫面文字，用滑鼠選取後按 Ctrl+C |
| `pgrep -f nextflow-26` 一直顯示已結束（CUT&RUN） | Nextflow 版本不同，換成 cutandrun 的 pgrep 寫法 |

- 文件第 14 節的其他疑難：
  - 貼錯視窗：PowerShell 會出現「無法辨識 … 詞彙」，Ubuntu 會出現 `command not found`。
  - `Cannot connect to the Docker daemon`：執行 `sudo systemctl start docker`。
  - `docker.sock` 權限錯誤：`wsl --shutdown` 後重新進入。
  - 貼上後出現 `Sorry, try again.`：sudo 把貼上的內容當成密碼吃掉了，先單獨執行 `sudo -v`。
  - 舊版主控台貼上掉字，或標題列出現「選取」後整個停住：改用「終端機」。
  - 背景行程被 SIGTTIN 凍結：啟動指令漏了 setsid 或 `< /dev/null`。
  - `exit status 137`（記憶體不足）：在 `DATA_DIR=` 那一行最前面加 `MAX_MEM_GB=100 `，重貼。
  - 磁碟滿了：清出空間後重貼第 9 步。
- **時間估計**：拿目前的 Submitted 數，對照上一批同一個時間點；或看某個步驟（例如 Picard）比上一批早或晚多少開始。某委託案 第二批跑了 11 小時 14 分；第一批含建 index 是 12 小時 46 分。
- 9-3 確認是 0 之後，告訴她可以離開了：視窗開著、電腦不要睡眠，並告訴她預估的完成時間。

## 4. QC 對照報告（Word，放 02_資料驗證）

- 要讀的數據（兩批都讀 OneDrive 上的 `multiqc/star_salmon/multiqc_report_data/`）：
  - `multiqc_general_stats.txt`：`star-uniquely_mapped_percent`、`salmon-percent_mapped`、`salmon-library_types`、`fastqc_raw-percent_gc`、`picard_mark_duplicates-PERCENT_DUPLICATION`、`fastp-after_filtering_q30_rate`、`qualimap_rnaseq-reads_aligned_exonic`／`intronic`／`intergenic`、`qualimap_rnaseq-5_3_bias`、`fastqc_raw-total_sequences`（取 `<樣本> Read 1` 那一列，就是 read pairs）。
  - `multiqc_rseqc_infer_experiment.txt`：sense 和 antisense 各約一半，就是 unstranded。
  - `multiqc_star_salmon_deseq2_pca.txt`（PC1、PC2 座標）和 `multiqc_star_salmon_deseq2_clustering.txt`（沒有表頭的距離矩陣，樣本順序同 PCA 檔）。
  - `pipeline_info/execution_trace_*.txt`，以及 run log 結尾的 `Duration`、`CPU hours`、`Succeeded`。
  - mismatch 不在 general stats 裡，用第 11 步存的 STAR 比對率檔。
- 要算的：
  - 每個指標兩批各自的範圍。
  - exonic 比例＝exonic ÷（exonic＋intronic＋intergenic）。
  - 組內、組間距離的範圍和平均；每個樣本與其他樣本的平均距離。
  - **判斷離群**：看它和同組樣本的距離有沒有超出組內範圍，不要只因為它在 PCA 上最偏就說離群。
- PCA 圖：
  - 先讀 dataviz skill。
  - 兩批各畫一格；座標不能跨批比較，要在圖下註明。
  - C 組用 `#2a78d6` 圓點、S 組用 `#eb6834` 三角形。這組顏色已驗證色盲也分得出來，形狀當第二種區分方式。
  - 樣本名逐一調整位置，避免重疊；離群樣本加註解。
  - matplotlib 字型用 `Noto Sans CJK TC`。
- 報告結構：結論（可否交付、物種、鏈特異性、分群、執行情形）→ 執行摘要 → 品質指標對照表（含判讀欄）→ 新批次逐樣本表 → 分群（圖加文字）→ 交付與待確認 → 附註（數據來源、計算方式）。
- **給她看的版本跟給客戶看的版本要分開**：內部版寫「待和委託人確認」；要交給客戶時，改成直接詢問客戶的語氣，放進 `03_Pre-processing results`。
- 某委託案 參考值：

| 指標 | 第一批 | 第二批 |
|---|---|---|
| read pairs | 22.8–23.9 M | 21.7–24.3 M |
| STAR unique | 92.9–94.7% | 93.6–94.8% |
| mismatch | 0.10–0.13% | 0.11–0.13% |
| Salmon mapped | 95.7–96.9% | 94.7–96.6% |
| 鏈特異性 | 10/10 IU（unstranded） | 10/10 IU |
| 重複率 | 33.8–46.1%（C2 最高） | 36.2–41.1% |
| exonic | 93.8–95.5% | 94.0–95.9% |
| 基因數 | 78,348 | 78,348 |
| 分群 | C2 離群；其餘分成跟分組無關的兩群（委託人移除 C2，把兩群當隱藏批次校正） | PC1 完全分開 C/S，沒有離群 |
| 時間 | 12 小時 46 分（含建 index） | 11 小時 14 分 |

- 交付內容：`03_Pre-processing results`（約 258 MB）加上 QC 報告。BAM 留在 WSL，客戶需要時再另外傳。
- 要詢問客戶的事：
  - 下游差異分析由誰做？第一批是委託人自己做 DESeq2。
  - 新批次單獨分析，還是跟舊批次合併？合併的話模型裡要放入批次（例如 `~ batch + group`），並先看合併後的 PCA。
  - 下游工具要指定鏈特異性時，選 unstranded。

## 5. 收尾

- 更新交接手冊的「執行紀錄」：開跑時間、實際耗時、步驟數、比對率、QC 重點、待確認事項。更新操作流程：用實際輸出取代原本的估計。md 寫回專案，docx 放進 `01_文件`。
- 暫存檔（work 約 300 GB，加上解壓出來的 fastq）由她決定何時刪。可以等客戶確認不用重跑再刪，但**下一批開跑前一定要清**，因為需要 ≥ 400 GB 可用空間。她要求提醒時，用 send_later，訊息寫短（她不想被長篇的自我指示洗版）。

## 6. 技術細節（踩過的坑）

- device_bash：每次呼叫最多 180 秒，背景程序在呼叫結束後會被收掉。`$HOME`（`mnt/` 以外）是 Claude 的暫存區：她看不到，工作階段結束就消失，也不能 stage。
- `device_commit_files` 用 `stagedPath` 有時會送出較早的暫存版本，所以**每次寫入後都要比對電腦上那份的 md5**。`force` 只有在確認電腦上那份仍是上次交出的版本（md5 相同、也沒有 `~$` 開頭的鎖定檔）時才用。
- Markdown 轉 Word 的坑（附錄 D 都已處理）：
  - code span 裡有反引號時，要用雙反引號包起來。
  - 圖片段落不能設固定行高，否則圖會被裁掉。
  - 相鄰兩個程式框之間要插一個空段落，否則會合成一個框。
  - 表格欄寬要先保證最長的、不能斷開的詞放得下。
  - LibreOffice 會在中英混排的格子裡把英文字拆開；文字中間加空格可以避免（例如寫成「Ubuntu + PowerShell」）。
- 其他：
  - 背景跑 Nextflow 一律用 `setsid nohup ... < /dev/null`。
  - 不要用 `LINES` 當變數名稱。
  - 「檔案存在」不等於「做完了」，要先寫成 .tmp 再改名。
  - `wsl --export` 不會自己建資料夾；確認備份真的存在之前，絕不執行 `--unregister`。

## 附錄 A：species_kmer_check.py

```python
# species_kmer_check.py — 沒網路時，用「已確認物種的舊批次」判斷新批次的物種
# 用法: python3 species_kmer_check.py 參考1.txt [參考2.txt ...] -- 基準.txt 測試1.txt ... [--sim 0.01,0.07,0.15]
#   *.txt = 一行一條序列：zcat x.fq.gz | sed -n '2~4p' | sed -n '100001,300000p;300000q'
#   基準 = 舊批次中「沒放進參考」的另一個樣本（同物種基準線），寫在 -- 後第一個
#   --sim：把基準 reads 打入隨機鹼基差異，當不同物種的對照（約 1% 品系、7% 小鼠↔大鼠、15% 小鼠↔人類）
import sys, random
K, MOD = 31, 8                       # 31-mer、canonical、1/8 抽樣（同一個行程內 hash 一致，所以要一次跑完）
tr = str.maketrans('ACGTN', 'TGCAN')

def kmers(s):
    r, L, out = s.translate(tr)[::-1], len(s), []
    for i in range(L - K + 1):
        a = s[i:i+K]
        if 'N' in a: continue
        h = hash(min(a, r[L-i-K:L-i]))
        if h % MOD == 0: out.append(h)
    return out

args = sys.argv[1:]
sim = []
if '--sim' in args:
    j = args.index('--sim'); sim = [float(x) for x in args[j+1].split(',')]; del args[j:j+2]
i = args.index('--'); refs, tests = args[:i], args[i+1:]
ref = set()
for fn in refs:
    for l in open(fn): ref.update(kmers(l.strip()))

def report(name, seqs):
    fr = [sum(k in ref for k in ks) / len(ks) for ks in (kmers(s) for s in seqs) if len(ks) >= 3]
    n = len(fr)
    print(f'{name:28s} >=90%: {100*sum(x>=.9 for x in fr)/n:5.1f}%   '
          f'>=50%: {100*sum(x>=.5 for x in fr)/n:5.1f}%   zero: {100*sum(x==0 for x in fr)/n:5.1f}%')

for fn in tests:
    report(fn, (l.strip() for l in open(fn)))
rng = random.Random(1)
for d in sim:
    base = [l.strip() for l in open(tests[0])]
    report(f'模擬 {d:.0%} 差異', (''.join(rng.choice('ACGT'.replace(c, '')) if c in 'ACGT' and rng.random() < d else c
                                      for c in s) for s in base))
```

抽 reads 的方式（在 device_bash 裡，暫存放 `$HOME`）：

```bash
take() { zcat | sed -n '2~4p' | sed -n '100001,300000p;300000q'; }          # 參考／基準：各 20 萬條
take < "$HOME/mnt/<舊批次>/01.RawData/C1/C1_<...>_L3_1.fq.gz" > ref_C1.txt
T="$HOME/mnt/<新批次>/00_原始資料/<X>.tar"                                   # 測試：每樣本 2 萬條，不解壓
for s in C1 C2 C3 C4 C5 S1 S2 S3 S4 S5; do
  m=$(tar -tf "$T" | grep "/$s/" | grep '_1.fq.gz$' | head -1)
  tar -xOf "$T" --occurrence=1 "$m" | zcat | head -n 480000 | sed -n '2~4p' | tail -n 20000 > new_$s.txt
done
python3 species_kmer_check.py ref_C1.txt ref_S1.txt -- ref_C3.txt new_*.txt --sim 0.01,0.07,0.15
```

## 附錄 B：逐檔 MD5（device_bash，可續跑；重複呼叫直到全部算完）

```bash
cd "$HOME/md5work" 2>/dev/null || { mkdir -p "$HOME/md5work" && cd "$HOME/md5work"; }
T="$HOME/mnt/Consulting/<客戶>/<批次>/00_原始資料/<X>.tar"
[ -s fq.txt ] || tar -tf "$T" | grep 'fq.gz$' > fq.txt
[ -s exp.norm ] || for m in $(tar -tf "$T" | grep '/MD5.txt$'); do tar -xOf "$T" --occurrence=1 "$m"; echo; done \
  | awk 'NF==2 && $2 ~ /fq.gz$/ {n=split($2,a,"/"); print $1"  "a[n]}' | sort -u > exp.norm
touch got.md5; S=$SECONDS
while read -r m; do
  b=$(basename "$m"); grep -q "  $b$" got.md5 && continue
  (( SECONDS - S > 140 )) && break
  echo "$(tar -xOf "$T" --occurrence=1 "$m" | md5sum | cut -d' ' -f1)  $b" >> got.md5
done < fq.txt
echo "已算 $(wc -l < got.md5) / $(wc -l < fq.txt)；預期 $(wc -l < exp.norm) 筆"
[ "$(wc -l < got.md5)" -eq "$(wc -l < fq.txt)" ] && diff <(sort -k2 exp.norm) <(sort -k2 got.md5) && echo "ALL MD5 MATCH"
```

算完後，用 `join` 把兩份清單合成「樣本／檔名／Novogene MD5／實際 MD5／結果」的表格，寫成 `02_資料驗證\MD5逐檔驗證_<日期>.txt`。表頭註明驗證日期、方法，以及 tar 大小比對結果。

## 附錄 C：從上一批的 execution_trace 算節奏與耗時

```python
# 用法: python3 trace_pace.py execution_trace_*.txt   （上一批的 pipeline_info 裡）
import csv, re, sys, datetime as dt
from collections import defaultdict
rows = [r for r in csv.DictReader(open(sys.argv[1]), delimiter='\t') if r['submit'] != '-']
dur = lambda s: sum(float(v) * {'ms': .001, 's': 1, 'm': 60, 'h': 3600, 'd': 86400}[u]
                    for v, u in re.findall(r'([\d.]+)(ms|s|m|h|d)', s))
ts = lambda r: dt.datetime.strptime(r['submit'][:19], '%Y-%m-%d %H:%M:%S')
t0 = min(map(ts, rows)); t1 = max(ts(r) + dt.timedelta(seconds=dur(r['duration'])) for r in rows)
print('總時間', t1 - t0, '｜步驟數', len(rows), '｜狀態', dict((k, sum(r['status'] == k for r in rows)) for k in {r['status'] for r in rows}))
for m in (18, 60, 95, 120, 180, 240, 360, 480, 600, 720):
    print(f'{m:4d} 分鐘：已送出 {sum((ts(r) - t0).total_seconds() <= m * 60 for r in rows)}')
agg = defaultdict(list)
for r in rows:
    agg[r['name'].split(' (')[0].split(':')[-1]].append(((ts(r) - t0).total_seconds() / 60, dur(r['duration']) / 60))
for p, v in sorted(agg.items(), key=lambda x: -max(d for _, d in x[1]))[:12]:
    print(f'{p:28s} n={len(v):3d}  最長 {max(d for _, d in v):3.0f} 分  第一個在開跑後 {min(s for s, _ in v):4.0f} 分')
```

某委託案 第一批的節奏，可直接寫進操作流程第 10 步：18 分鐘 35 個、1 小時 74、3 小時 98、6 小時 107、8 小時 203、10 小時 350、12 小時 384（共 387）。STAR 比對從開跑後第 177 分鐘開始，每 19 分鐘一個；Picard 從第 440 分鐘開始；Qualimap 從第 608 分鐘開始。

## 附錄 D：build_docx.js（md 轉 Word）

用法：存成檔案後執行 `NODE_PATH=$(npm root -g) node build_docx.js in.md out.docx`（docx、marked 兩個套件已預裝）。轉完用 docx skill 的 `scripts/office/validate.py` 檢查，再轉 PDF 逐頁看。圖片只支援 PNG，路徑以 md 檔所在的資料夾為準。

```js
// Markdown -> Word (.docx) for consulting docs (操作流程、交接手冊、QC 報告).
// Usage: NODE_PATH=$(npm root -g) node build_docx.js in.md out.docx
// Supports: # / ## / ### / ####, paragraphs, **bold**, `code`, ``code with `backticks` ``, <br> in tables,
// tables (auto column widths), bullet + ordered lists, blockquotes, images ![alt](relative.png, PNG only),
// fenced code: ```bash = Ubuntu tag, ```powershell = PowerShell tag, ```diskpart = DISKPART tag,
// ```text = sample output (white, dashed, "不用貼"), other/no language = grey box without tag.
const fs = require('fs');
const path = require('path');
const { marked } = require('marked');
const { Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType,
  ShadingType, BorderStyle, AlignmentType, HeadingLevel, LevelFormat, Footer, PageNumber } = require('docx');

const [, , IN, OUT] = process.argv;
const md = fs.readFileSync(IN, 'utf8');

const BODY = { ascii: 'Calibri', hAnsi: 'Calibri', eastAsia: 'Microsoft JhengHei', cs: 'Calibri' };
const MONO = { ascii: 'Consolas', hAnsi: 'Consolas', eastAsia: 'Microsoft JhengHei', cs: 'Consolas' };
const PAGE_W = 11906, MARGIN = 1134, CONTENT_W = PAGE_W - 2 * MARGIN;   // A4, 2 cm margins
const C = { head: '1F3864', rule: '8EAADB', grid: 'BFBFBF', thFill: 'DCE6F2', codeFill: 'F4F4F4',
  codeLine: 'D0D0D0', quoteBar: '5B9BD5', quoteFill: 'F2F6FB', quoteText: '404040', codeInline: 'F0F0F0' };

const unesc = s => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"')
  .replace(/&#39;/g, "'").replace(/&amp;/g, '&');

// ---- inline tokens -> runs ------------------------------------------------------
function runs(tokens, st = {}) {
  const out = [];
  const textRuns = (txt, s) => {
    unesc(txt).split('\n').forEach((part, i) => {          // soft line breaks stay as breaks (Chinese text)
      out.push(new TextRun({ text: part, break: i > 0 ? 1 : undefined, bold: s.bold, italics: s.em,
        color: s.color, size: s.size, font: BODY }));
    });
  };
  for (const t of tokens || []) {
    switch (t.type) {
      case 'strong': out.push(...runs(t.tokens, { ...st, bold: true })); break;
      case 'em': out.push(...runs(t.tokens, { ...st, em: true })); break;
      case 'codespan':
        out.push(new TextRun({ text: unesc(t.text), font: MONO, bold: st.bold, color: st.color,
          size: st.size ? st.size - 2 : 19, shading: { type: ShadingType.CLEAR, color: 'auto', fill: C.codeInline } }));
        break;
      case 'br': out.push(new TextRun({ break: 1 })); break;
      case 'html': if (/<br\s*\/?>/i.test(t.raw)) out.push(new TextRun({ break: 1 })); else textRuns(t.raw, st); break;
      case 'link': out.push(...runs(t.tokens, st)); break;
      case 'image': {   // PNG scaled to the text width, aspect kept
        const buf = fs.readFileSync(path.resolve(path.dirname(IN), t.href));
        const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
        const W = Math.round(CONTENT_W / 1440 * 96);
        out.push(new ImageRun({ type: 'png', data: buf, transformation: { width: W, height: Math.round(W * h / w) },
          altText: { title: t.text, description: t.text, name: t.text } }));
        break;
      }
      case 'text': case 'escape':
        if (t.tokens && t.tokens.length) out.push(...runs(t.tokens, st)); else textRuns(t.text, st);
        break;
      default: textRuns(t.raw || t.text || '', st);
    }
  }
  return out;
}

// ---- blocks ----------------------------------------------------------------------
const P_SPACING = { after: 120, line: 300 };
function para(tokens, opts = {}) {
  return new Paragraph({ children: runs(tokens, opts.style), spacing: opts.spacing || P_SPACING, ...opts.p });
}

function heading(t) {
  const cfg = {
    1: { level: HeadingLevel.TITLE, size: 36, before: 0, after: 200 },
    2: { level: HeadingLevel.HEADING_1, size: 30, before: 360, after: 160 },
    3: { level: HeadingLevel.HEADING_2, size: 25, before: 280, after: 120 },
    4: { level: HeadingLevel.HEADING_3, size: 22, before: 220, after: 100 },
  }[Math.min(t.depth, 4)];
  return new Paragraph({
    heading: cfg.level, keepNext: true,
    spacing: { before: cfg.before, after: cfg.after },
    border: t.depth === 2 ? { bottom: { style: BorderStyle.SINGLE, size: 8, color: C.rule, space: 4 } } : undefined,
    children: runs(t.tokens, { bold: true, color: C.head, size: cfg.size }),
  });
}

// which window a command block belongs to -> coloured tag above the box
const SHELL = {
  bash:       ['Ubuntu',     '2E7D32', '貼到 Ubuntu 視窗（提示字元是 <帳號>@<電腦名>:~$）'],
  powershell: ['PowerShell', '1F5AA6', '貼到 PowerShell 視窗（提示字元是 PS C:\\...>）'],
  diskpart:   ['DISKPART',   '6A1B9A', '在 DISKPART> 提示字元下，一行一行貼'],
};
function codeBlock(t) {
  const lang = (t.lang || '').trim().toLowerCase();
  const isOutput = lang === 'text';          // sample screen output: white, dashed, not to be pasted
  const shell = SHELL[lang];
  const lines = t.text.replace(/\s+$/, '').split('\n');
  const b = isOutput ? { style: BorderStyle.DASHED, size: 6, color: 'A6A6A6', space: 4 }
                     : { style: BorderStyle.SINGLE, size: 4, color: C.codeLine, space: 4 };
  const out = [];
  if (shell) out.push(new Paragraph({ keepNext: true, spacing: { before: 100, after: 20 }, children: [
    new TextRun({ text: ` ${shell[0]} `, bold: true, color: 'FFFFFF', size: 16, font: BODY,
      shading: { type: ShadingType.CLEAR, color: 'auto', fill: shell[1] } }),
    new TextRun({ text: `  ${shell[2]}`, color: '595959', size: 16, font: BODY }),
  ] }));
  lines.forEach((ln, i) => out.push(new Paragraph({
    keepLines: true, keepNext: i < lines.length - 1 && lines.length <= 25,   // short blocks never split
    spacing: { before: i === 0 ? (shell ? 20 : 60) : 0, after: i === lines.length - 1 ? 160 : 0, line: 250 },
    indent: { left: 120, right: 120 },
    shading: { type: ShadingType.CLEAR, color: 'auto', fill: isOutput ? 'FFFFFF' : C.codeFill },
    border: { top: b, bottom: b, left: b, right: b },
    children: [new TextRun({ text: ln.length ? ln : ' ', font: MONO, size: 17, color: isOutput ? '404040' : undefined })],
  })));
  out.push(new Paragraph({ spacing: { after: 0, line: 120 }, children: [] }));  // keeps adjacent blocks as separate boxes
  return out;
}

function blockquote(t) {
  const out = [];
  for (const sub of t.tokens) {
    if (sub.type === 'space') continue;
    out.push(new Paragraph({
      children: runs(sub.tokens || [{ type: 'text', text: sub.text }], { color: C.quoteText }),
      indent: { left: 200, right: 120 },
      spacing: { before: 40, after: 80, line: 300 },
      shading: { type: ShadingType.CLEAR, color: 'auto', fill: C.quoteFill },
      border: { left: { style: BorderStyle.SINGLE, size: 24, color: C.quoteBar, space: 8 } },
    }));
  }
  return out;
}

function list(t) {
  const start = Number(t.start) || 1;
  return t.items.map((it, i) => {
    const toks = it.tokens.flatMap(x => (x.type === 'text' || x.type === 'paragraph') ? (x.tokens || [x]) : []);
    if (t.ordered)   // literal numbers keep the source's numbering when a list is split by code blocks
      return new Paragraph({ children: [new TextRun({ text: `${start + i}.\t`, font: BODY }), ...runs(toks)],
        indent: { left: 420, hanging: 300 }, tabStops: [{ type: 'left', position: 420 }],
        spacing: { after: 60, line: 300 } });
    return new Paragraph({ numbering: { reference: 'bullets', level: 0 }, children: runs(toks),
      spacing: { after: 60, line: 300 } });
  });
}

const visLen = s => [...s].reduce((n, ch) => n + (/[\u2E80-\uFFFF]/.test(ch) ? 2 : 1), 0);
function table(t) {
  const ncol = t.header.length;
  const all = [t.header, ...t.rows];
  // each column first gets room for its longest unbreakable token (so `--pseudo_aligner` or GENCODE never
  // split mid-word), then spare width goes out by how long its text runs, then any leftover proportionally
  const UNIT = 122, PAD = 260;                        // DXA per half-width char; cell margins
  const cellText = (r, c) => unesc(r[c].text).replace(/[*`]/g, '');
  const minU = [...Array(ncol).keys()].map(c => Math.max(4, ...all.map(r =>
    Math.max(0, ...cellText(r, c).split(/<br\s*\/?>|[\s，、（）：；]+/i).map(visLen)))));
  const wantU = [...Array(ncol).keys()].map(c => Math.min(90, Math.max(...all.map(r =>
    Math.max(...cellText(r, c).split(/<br\s*\/?>/i).map(visLen))))));
  let widths = minU.map(u => Math.min(u, 40) * UNIT + PAD);
  const spare = CONTENT_W - widths.reduce((a, b) => a + b, 0);
  const extra = wantU.map((u, c) => Math.max(0, u * UNIT + PAD - widths[c]));
  const extraSum = extra.reduce((a, b) => a + b, 0) || 1;
  const give = Math.min(Math.max(spare, 0), extraSum);
  widths = widths.map((x, c) => x + give * extra[c] / extraSum);
  const left = CONTENT_W - widths.reduce((a, b) => a + b, 0);
  const tot = widths.reduce((a, b) => a + b, 0);
  widths = widths.map(x => Math.round(x + left * x / tot));
  widths[widths.indexOf(Math.max(...widths))] += CONTENT_W - widths.reduce((a, b) => a + b, 0);

  const border = { style: BorderStyle.SINGLE, size: 4, color: C.grid };
  const borders = { top: border, bottom: border, left: border, right: border };
  const mkRow = (cells, isHead) => new TableRow({
    tableHeader: isHead, cantSplit: true,
    children: cells.map((cell, c) => new TableCell({
      width: { size: widths[c], type: WidthType.DXA }, borders,
      margins: { top: 60, bottom: 60, left: 100, right: 100 },
      shading: isHead ? { type: ShadingType.CLEAR, color: 'auto', fill: C.thFill } : undefined,
      children: [new Paragraph({ spacing: { after: 0, line: 280 },
        children: runs(cell.tokens, isHead ? { bold: true, size: 20 } : { size: 20 }) })],
    })),
  });
  return [
    new Table({ width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: widths,
      rows: [mkRow(t.header, true), ...t.rows.map(r => mkRow(r, false))] }),
    new Paragraph({ spacing: { after: 120 }, children: [] }),
  ];
}

const children = [];
for (const t of marked.lexer(md.replace(/^---\n[\s\S]*?\n---\n/, ''))) {   // drop YAML front matter
  switch (t.type) {
    case 'heading': children.push(heading(t)); break;
    case 'paragraph': {
      const onlyImage = t.tokens.length === 1 && t.tokens[0].type === 'image';
      // an image paragraph gets no fixed line height (else it is clipped); a lead-in line ending in a
      // colon ("應該看到：") stays on the same page as the block it introduces
      children.push(para(t.tokens, { spacing: onlyImage ? { before: 120, after: 120 } : undefined,
        p: onlyImage ? { alignment: AlignmentType.CENTER, keepNext: true }
          : /[：:]\s*$/.test(t.text) ? { keepNext: true } : {} }));
      break;
    }
    case 'code': children.push(...codeBlock(t)); break;
    case 'blockquote': children.push(...blockquote(t)); break;
    case 'list': children.push(...list(t)); break;
    case 'table': children.push(...table(t)); break;
    case 'hr': case 'space': break;
    default: console.warn('unhandled block:', t.type);
  }
}

const doc = new Document({
  creator: 'Author', title: (md.match(/^# (.+)$/m) || [, ''])[1],
  styles: { default: { document: { run: { font: BODY, size: 21 } } } },
  numbering: { config: [{ reference: 'bullets', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•',
    alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 420, hanging: 260 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: 16838 },
      margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: ['第 ', PageNumber.CURRENT, ' 頁，共 ', PageNumber.TOTAL_PAGES, ' 頁'],
        size: 18, color: '808080', font: BODY })] })] }) },
    children,
  }],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(OUT, b); console.log('wrote', OUT, b.length, 'bytes'); });
```