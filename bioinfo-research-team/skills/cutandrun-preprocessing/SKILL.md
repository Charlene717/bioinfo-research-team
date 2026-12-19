---
name: "cutandrun-preprocessing"
description: "用 nf-core/cutandrun 前處理 CUT&RUN／CUT&Tag 資料並交付 QC 報告：資料驗證、WSL 執行、磁碟與續跑、去重複 v1/v2、E. coli 檢查、QC 報告與給委託人的訊息。接到 CUT&RUN 或 CUT&Tag 前處理委託時使用。"
---

# CUT&RUN／CUT&Tag 前處理（nf-core/cutandrun）

從 一位臨床委託人第三批（MAFB CUT&RUN，2026-11）整理出來的完整流程與踩過的坑。目的：下次接類似案子不用再重新摸索。

## 0. 溝通原則（使用者的偏好）

- **一律用中文**回覆。
- 她要「一步一步」帶：每次給一段指令，標明**貼到 PowerShell 還是 Ubuntu**，並寫出「應該看到」與「✅ 確認點」。她曾多次把 Ubuntu 指令貼進 PowerShell → 每次需要 Ubuntu 時先提醒 `wsl -d Ubuntu --cd ~`。
- 不確定的事用 AskUserQuestion 選擇題問。
- **不要主動多跑分析**：委託人沒要求的（例如 no-IgG 版本）先問，不要自己加。
- **不要動她的既有環境**：不 prune Docker、不升降系統 Nextflow、不刪別的專案的暫存檔（例如其他委託人的）除非她同意。
- 幫她寫給委託人的訊息要**簡短**（她說過「太冗長了」）；用 message_compose 給草稿，**她確認後才算定稿**，不代傳。
- 呈現 v1/v2 這類分析選擇時，**並列優缺點讓委託人決定**，不要寫成單一建議。

## 1. 接案第一步：確認資料類型

- 委託人可能把 CUT&RUN 資料夾命名成「Bulk RNA-seq」。先看 design.csv / samplesheet / 樣本名（有 IgG、antibody 欄位 → CUT&RUN）。
- 有疑問用 LINE 截圖讓她問委託人；確認物種（這批是 mouse）。
- 資料夾改名成 `CUTRUN_<target>_<日期>`，結構：
  - `00_原始資料`（tar、MD5.txt、checkSize.xls、design.csv、samplesheet；不動）
  - `01_文件`（操作流程 docx、QC 報告 docx）
  - `02_資料驗證`（MD5、物種、比對率、E. coli 檢查紀錄＋腳本）
  - `03_Pre-processing results`（v1）、`03_Pre-processing results_v2_dedup`（v2）
  - `pipeline`（腳本主版本）

## 2. 交付前資料驗證（寫進 02_資料驗證）

1. **tar 大小**對 checkSize.xls。
2. **MD5 逐檔**：從 tar 串流計算每個 fq.gz 的 md5 對 MD5.txt。device_bash 背景程序會在呼叫間被殺 → 寫成**分段、有時間預算、可接續**的腳本，每次跑一段。
3. **物種確認**：抽樣 reads 做 k-mer 比對已知物種資料（species_kmer_check.py）。
4. 樣本表格式：每列檔案存在、control 欄位指到 IgG。

## 3. 執行環境（使用者的 WSL 工作站）

- WSL Ubuntu、Docker、14 核 / 200 GB RAM。系統 Nextflow 26.04.x **不要動**。
- nf-core/cutandrun 3.2.2（2024）與新版 Nextflow 不相容 → 腳本固定 `NXF_VER=24.10.6`（只影響這條流程）。
- 參數一律走 **YAML `-params-file`**（手打 `--xxx` 會有 `Value is [string] but should be [boolean]`）。
- 背景執行：`setsid nohup bash -c '...' < /dev/null > run_X.log 2>&1 &`。監看用 `pgrep -f 'nf-core/cutandrun'`（不是 `nextflow-26`）。
- **第一次在新機器必做相容性測試**（官方 test profile）。
- 參考：GRCm39 primary assembly + GENCODE vM39（與 RNA-seq 共用 `~/references`）；Bowtie2 index 第一次由流程建（1.5–3 小時），之後重用 `00_genome`。

### 參數（methods 也照這寫）

| 參數 | 設定 | 理由 |
|---|---|---|
| `normalisation_mode` | `CPM` | 各組細胞數不同時 spike-in 正規化會把「細胞少」誤當「訊號弱」 |
| `peakcaller` | `seacr,macs2` | SEACR 主、MACS2 對照 |
| `use_control` | `true` | IgG 當背景 |
| `macs_gsize` | 小鼠 GRCm39 150bp：2495461690；人 GRCh38 150bp：2913022398 | deepTools effective genome size |
| blacklist | 無（GRCm39 沒有官方的） | |
| `publish_dir_mode` | `link` | **避免結果複製一份吃光磁碟** |
| `skip_heatmaps` | 預設開 | COMPUTEMATRIX_GENE_ALL 可跑 >6 小時；之後要再用 deepTools 補 |
| `dedup_target_reads` | v1 不加、v2 加 | 見第 5 節 |

## 4. 磁碟與中斷（最常出事的地方）

- WSL vhdx 上限約 1 TB。work 目錄會長到數百 GB。開跑前確認 `df -h ~` 可用 ≥ 400 GB。
- 空間不夠時，把大檔搬到外接/其他磁碟（她用 F 槽）：`rsync -a --remove-source-files --info=stats1 <src>/ /mnt/f/<dest>/`，必要時在原位置放 symlink（例如 fastq 目錄）。
- 搬走 RNA-seq 的 STAR/Salmon index 時要**記錄**，專案結束要搬回：
  ```bash
  rsync -a --remove-source-files --info=stats1 /mnt/f/rnaseq_index_backup/genome/ ~/rnaseq-pipeline/results/genome/
  find /mnt/f/rnaseq_index_backup -type d -empty -delete
  ```
- 磁碟滿崩潰後：只刪**失敗的 work 子目錄**（沒有 `.exitcode` 或 exitcode≠0 的），成功的保留才能 resume。
- **resume 從頭跑（顯示 never run）**：`.nextflow/history` 壞了。用 `work/` 或 `.nextflow/cache/<session-id>` 找回 session ID，在 history 補一行（tab 分隔），然後 `-resume <session-id>` 明確指定（做一個 `run_cutandrun_resume.sh`）。
- 跑 v2 也用同一個 session ID resume：trim、比對會被快取，只重算去重複之後的步驟（約半天內）。

## 5. 去重複：v1 vs v2（呈現給委託人時要並列）

- **v1（nf-core 預設，只對 IgG 去重複）**：保留 MNase 同位置反覆切割的真實片段、弱 peak 較不易漏；但低起始量／高重複率樣本會有 PCR 重複堆出的假 peak，且 target 與 IgG 處理不一致，訊號可能被高估。
- **v2（`--dedup_target_reads`）**：較保守、與 IgG 一致；可能漏掉弱 peak。
- **兩版都有的 peak 可信度最高**。v2 結果放**另一個資料夾**，v1 保留當版本紀錄。
- 這批觀察：v2 SEACR consensus peaks 少 40–70%，MACS2（對 IgG）幾乎歸零 → 代表整體富集弱。

## 6. 判讀 QC（從 MultiQC 的 multiqc_data 讀數字）

讀 `multiqc_data/` 的 `multiqc_primary_fripscore_plot.txt`、`multiqc_picard_dups.txt`、`multiqc_samtools_flagstat.txt`、`multiqc_primary_peakrepro_plot.txt`、`deeptools_plot_PCA.txt`，加上各 peak bed 行數。每樣本整理：raw pairs、trim 保留%、比對率、重複率、去重複後有效片段、FRiP、peak 數（v1/v2）。

參考門檻：
- 轉錄因子去重複後有效片段 ≥ 5–10M；低於約 3–4M 建議排除或標低品質。
- FRiP：好的 TF CUT&RUN 通常 > 10%；個位數表示富集弱。
- PCA：看 target 樣本是否偏向 IgG。

### 比對率低時的排查（不要先怪分析）

1. **adapter dimer**：抽樣原始 reads 數含 `GATCGGAAGAGC` 且插入片段極短的比例（也解釋 Novogene 報告 GC 偏高）。
2. **E. coli carry-over／spike-in**：CPM 模式不會跑 spike-in 比對，所以 log 裡沒有 → 自己下載 E. coli K-12 MG1655（NC_000913.3），扣掉 dimer 後算 31-mer 吻合比例（ecoli_kmer_check.py）。
3. E. coli 比例和小鼠比對率幾乎一一對應時 → 是細胞少＋等量 spike-in，不是污染、不是分析出錯。請委託人確認細胞數與 spike-in 用量。
4. 被問「是不是分析造成的」：列出軟體版本、參數、resume 不影響結果（快取是逐步驗證的），再用上面數據說明。

## 7. 交付

### 帶回 OneDrive（BAM、bedGraph、片段檔太大留 Ubuntu）

```bash
rsync -a --prune-empty-dirs --include='*/' --include='*.bed' --include='*.bigWig' --exclude='*' "$R/03_peak_calling/" "$DEST/03_peak_calling/"
cp -r "$R/04_reporting" "$R/pipeline_info" "$DEST/"
```

- 刪掉 heatmap 的大型 `.mat.tab`（OneDrive 空間不夠時）。
- OneDrive 主帳號常滿、同步卡住 → 交付前請她用手機/網頁確認分享連結看得到檔案。
- **QC 報告要放進分享的資料夾**（或另給連結），訊息裡提到報告時確認對方點得到。

### QC 報告（Word，docx-js；中文；4 頁左右）

章節：一、摘要（5–6 點）；二、各樣本 QC 指標表（含 dimer、E. coli、比對率、重複率、有效片段）＋說明；三、Peak calling v1 vs v2 表、consensus peaks 表、判讀（重複間一致性、PCA）；四、結論與建議（資料品質、正規化、v1/v2 並列取捨、樣本取捨、驗證：MARE motif 富集＋IGV 看已知標的、重做建議與陽性對照抗體）；五、檔案位置；附錄英文 methods（兩種去重複都寫）。

- docx 轉換器：numbered list 每個清單要重新編號（numbering instance），表格欄寬中文字算約 1.8 倍寬。轉 PDF 看過再交。
- 存檔名帶日期（`<案名>_CUTRUN_QC報告_YYYYMMDD.docx`），改版另存新日期，舊版留在 01_文件。
- 寫進報告的序列、motif 等未查證知識要提醒她確認。

### 給委託人的 LINE 訊息（範本，簡短）

```
OO醫師好，（若延誤：不好意思晚了幾天，這幾天電腦和雲端同步出了點問題，現在才正常顯示🙏）
MAFB 樣本也去重複的版本（v2）跑完了：（連結）

兩版只差在 MAFB 樣本有沒有去重複，其他參數都一樣：
• v1（預設，只有 IgG 去重複）：保留較多弱訊號，但重複率高的樣本可能有 PCR 重複堆出的假 peak
• v2（也去重複）：較保守、和 IgG 處理一致，但可能漏掉部分弱 peak
兩版都有的 peak 可信度最高，要用哪一版看您後續分析需求決定。

細節都寫在資料夾裡的 QC 報告。您自己重跑的話，加 --dedup_target_reads 就是 v2、不加就是 v1。有問題再跟我說，謝謝！
```

## 8. 收尾

- 委託人確認不用重跑後：刪 `work_<日期>`、compat_test、解壓 fastq（tar 原檔在 OneDrive）。
- 搬回第 4 節移走的 RNA-seq index。
- 更新專案文件（操作流程／runbook／QC 報告 md）與 F 槽備份位置紀錄。
- 需要提醒時：加到 Google 行事曆該委託人的子行事曆，紅色，標題不加「提醒：」前綴。