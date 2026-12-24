# 版本紀錄

[English](CHANGELOG.md) | **繁體中文**

## 0.9.1 — 2026-12-24

- 步調（團隊規則 1f）：多位成員的工作開始前，由使用者選擇快速結果／標準／嚴謹，各附預估時間；結果一出來就先給使用者看，只改用詞的修改不重新走完整流程，實際時間超過估計一半以上時統籌者要停下來詢問。
- 模型：每位成員改為預設 `model: opus`（原本 16 位中 9 位固定為 `sonnet`），這是不受對話模型影響的下限。新增團隊規則 1e：預設配置是「全員最強」（Opus；對話使用更強的模型時改用該模型）；統籌者說明三種配置（全員最強；平衡；省用量），每個專案詢問一次、記錄選擇、在啟動成員時套用，並且不得無聲降級。
- 團隊規則 12b：統籌者不得無聲停下——工作一停就要說明，並用選擇題詢問接下來做什麼；每次報告結尾寫明背景還有什麼在跑。
- 文件：Claude 帳號裡的版本是上傳的外掛，用 `.plugin` 檔更新，和 GitHub 各自獨立。

## 0.9.0 — 2026-12-23

- 新增 skill `project-cost-estimate` 與團隊規則 1c、1d：統籌者先判斷任務大小（輕量路徑或完整關卡），派工前提出快速／標準／完整三種方案與可刪減項目及用量範圍，記錄實際用量，超出就停下來詢問；審核迭代預設最多兩輪。附五種協作模式（分流、平行、評估迭代、接力、動態統籌）與團隊做法的對照表。

- 新增 skill `scrna-preprocessing-qc`：團隊預設的單細胞前處理與品質管制流程。雙聯體用兩個獨立工具逐樣本偵測，只刪兩者都判定的細胞；一律印出交集、聯集與預期數；參數在第一次執行前定案；細胞集有版本號。`charlene-analyst`、`bioinfo-analyst`、`data-engineer`、`biostatistician` 都已改為依此執行。

### 新增
- **`geneset-library` skill。** 內附 MSigDB 2026.2 人類核心基因集合（11 個資料庫、14,179 組，CC BY 4.0，已排序並 gzip），固定的取得順序（使用者檔案、重新下載、擴充包、內附核心包）、每次分析都要記錄的來源列、`resolve_genesets.py`（輸出基因符號或 Entrez 的 GMT）、`annotate_themes.py` 與事先算好的固定主題層（Hallmark 過程類別、GO generic slim、資料庫層；Reactome 層因建置時無法取得 Reactome 檔案，暫未附上）。全部由 `build_library.py` 重建，所以加入小鼠版只需再跑一次。KEGG Legacy 與 BioCarta 不轉發；KEGG MEDICUS（依 MSigDB 授權頁為 CC BY-SA 4.0）不放進核心包，只放在另行發布的擴充包。`bulk-enrichment-workflow` 的 M1、M5 已改用它，M5 的主題改成「固定層＋看結果前寫好的選用專案層」。
- **結果交付包新增四位成員。** 範例專家（`example-curator`）對照既有範例維護交付包檢查表，指出缺什麼、哪裡太單薄；視覺化專家（`visualization-specialist`）負責互動圖表與圖表之間的連動（任何基因名稱都能開出盒鬚圖；火山圖採標準設計）；介面設計專家（`interface-designer`）負責版面、導覽、搜尋，以及把材料與方法、參考文獻做成可以瀏覽的頁面；機制圖繪製專家（`mechanism-illustrator`）把工作模型畫成由程式產生的 SVG 卡通圖，點細胞和箭頭可以看到背後的數據。`/team` 的成員表與分析 skill 對照表已改為把網頁工作分派給他們；圖表設計師維持負責靜態圖。
- **團隊會議記錄**（`/team` 規則 15）。成員只向協調者回報，彼此不對話，所以一個決定是怎麼來的，過去分散在實驗紀錄本、審核文件和對話裡。現在協調者會維護 `notebook/MEETING-MINUTES.md`，在每個階段結束和每次停下來之前更新：決定一覽表（誰決定、何時、記錄在哪，包含沒有經過 PI 的決定和暫定的決定）、依議題分節（誰提出、每位成員怎麼說、決定、負責人、未決事項、來源檔案）、待辦事項，以及這份記錄沒有包含的內容。可以在旁邊放一份翻譯版。專案新增：會議記錄範本、`tools/minutes_to_docx.py` 與 `make minutes`（由 Markdown 產生 Word 檔，需要 `python-docx`）。`CLAUDE.md`、`AGENTS.md` 和「共用檔案只有一位寫入者」的規則都已納入這個檔案。

## 0.8.1 — 2026-12-21

### 新增
- 範例現在有簡報：`examples/crc-lee2020/slides/` 內含 26 張的中英文導覽簡報（附講稿的 PowerPoint、PDF，以及一頁會在 GitHub 上逐張顯示投影片與講稿的 Markdown），由 `make slides` 建置。repo 首頁 README 已加上連結。plugin 本身沒有變動。

### 修正（打包）
- 發布壓縮檔不再帶有唯讀檔案。0.8.0 把範例裡受寫入保護的 `data/raw/.gitkeep` 以唯讀打包，導致下一次在 Windows 執行 `git update-from-zip` 時以「Permission denied」中止。

## 0.8.0 — 2026-12-19

### 新增
- **實際跑完的範例 `examples/crc-lee2020/`。** 團隊用作者的細胞註解、以病人為單位，把一份公開的大腸直腸癌單細胞研究（兩個 GEO 世代）從頭到尾重新分析一次：凍結的計畫、三次經過審核的計畫修訂、對照檢查、偏離分析、探索性的假說清單、五張圖、互動式結果網頁與中英文報告。它的事先登記結果是「在陽性對照關卡停止、未發出判定」；之後的一切都標註為事後偏離分析。範例保留程式、小型結果表、數值基準、審核文件與實驗紀錄，不含原始資料（`make data` 會下載）。
- **文獻步驟的全文規則。** 專案新增工具 `tools/fetch_fulltext.py`：依 `refs/references.bib` 的文獻鍵查詢開放取用的全文（Europe PMC；若自行提供 e-mail 也會查 Unpaywall），下載能取得的，其餘寫進 `refs/fulltext/NEEDED.md`。`literature-scout`、`/lit-review` 與 `/team` 現在遇到拿不到全文的關鍵論文時會停下來請 PI 提供，只讀到摘要的內容一律標為 `abstract-level`，不再默默只靠摘要。

### 變更
- **報告長度由使用者決定**（`/team` 規則 14、`manuscript-writer`）：團隊不再自行替報告與書面整理設字數上限。長度可能有影響時會請使用者選擇；沒有答覆就寫完整版。期刊論文仍照期刊自己的字數規定。
- `scrna-interactive-site` 引擎：兩個條件顏色與對應的字串鍵改用中性名稱（`--case`／`--ctl`、`t('case')`）；哪些組別標籤算病例組由一個可改的樣式決定（`charts.js` 的 `CASE_RE`）。用舊版引擎做的網頁搭配自己那份引擎仍可照常使用；要換到新引擎時，把 `views.js` 裡舊的病例組顏色變數與字串鍵改名為 `--case`／`case`。

## 0.7.2 — 2026-12-19

### 修正
- `submit` skill 的說明裡有 `<journal>`，把 plugin 存進 Claude 帳號時會被拒絕（「description cannot contain XML tags」）。Claude Code 自己的驗證不會擋這個，所以 `tools/build_release.py` 現在會檢查每個 skill 和成員的說明是否含有角括號標籤。

## 0.7.1 — 2026-12-19

### 新增（維護者工具；plugin 本身沒有變動）
- `tools/update_repo.sh`（`git update-from-zip`）：一個步驟從發布壓縮檔更新 repo。它先解壓縮到暫存資料夾，不會動到未追蹤的檔案，不會複製私人檔案，只要有私人或僅限本機的檔案被加入提交就會在提交前停止。
- git hook（`pre-commit`、`pre-push`；原始檔在 `tools/git-hooks/`，安裝到 `.git/hooks/`，所以即使所有已追蹤的檔案都被移除也仍然有效）：拒絕提交或推送私人檔案（`private/` 裡除了 README 和範本以外的檔案）、舊的發布壓縮檔、RStudio 檔案，也拒絕刪除 `.gitignore`。
- 同樣的排除規則會寫進 `.git/info/exclude`，所以即使 `.gitignore` 不見也仍然有效。
- repo 最外層加上 `LICENSE`。

## 0.7.0 — 2026-12-19

### 變更
- **回到單一 plugin。** 十個分析 skill 放回 `bioinfo-research-team` 裡（名稱為 `bioinfo-research-team:<名稱>`），所以不論在 Claude Code、Claude 帳號或 ChatGPT／Codex，都只需要安裝一個 plugin，更新它就會更新這些 skill。
- 使用者帳號裡有同名的個人 skill 時，團隊仍然優先使用那一份，沒有才載入 plugin 內附的。有個人版本的使用者會在 skill 清單看到兩份，有前綴的是 plugin 內附的。
- `tools/sync_account_skills.py` 改為更新 `bioinfo-research-team/skills/`；它管理的 skill 列在 `tools/analysis_skills.txt`。

### 移除
- 0.6.0 加入的搭配 plugin `bioinfo-analysis-skills`、`bundled-skills/` 備用版和 `tools/build_bundled_skills.py`。如果你從 marketplace 安裝過 0.6.0，請執行一次 `claude plugin uninstall bioinfo-analysis-skills@bioinfo-research-team`。

## 0.6.0 — 2026-12-19

### 變更
- **團隊 plugin 不再把十個分析 skill 註冊成自己的 skill**，所以安裝團隊不會讓你已經有的 skill 多出一份。
  - 它們在 repo 裡的唯一來源改為同一個 marketplace 裡的新 plugin `bioinfo-analysis-skills/`。團隊把它宣告為相依套件，所以從 marketplace 安裝團隊時會自動一起安裝，之後更新 marketplace 就會拿到最新版。
  - 團隊依序尋找每個分析 skill：先用已安裝的同名 skill（你帳號裡的版本，或 `bioinfo-analysis-skills`）；都沒有安裝時才依路徑讀取 `bioinfo-research-team/bundled-skills/` 裡的備用版，並在報告中說明用了備用版。
  - 給 Claude 帳號上傳用的 zip 不含這個相依宣告，因為上傳的 plugin 沒有 marketplace 可以解析它；請一併上傳 `bioinfo-analysis-skills-<版本>.zip`，或直接使用帳號裡已有的 skill。
- ChatGPT／Codex 版仍然把這十個 skill 當成一般 skill 一起安裝。

### 新增
- `tools/sync_account_skills.py`：把這些 skill 的最新版從你的 Claude 帳號（`~/.claude/skills/synced/`）拉進 repo，並套用你私人的去識別化規則（`private/deidentify_rules.tsv`，不進 git）。
- `tools/build_bundled_skills.py`：更新備用版；`tools/build_release.py` 會檢查它是否最新，並另外產生 `bioinfo-analysis-skills-<版本>.zip`。

## 0.5.0 — 2026-12-19

### 新增
- **內建十個分析 skill**：由作者自己平常使用的 skill 去識別化而來，並和團隊連動（`/team` 有對照表；`data-engineer`、兩位分析師和 `figure-designer` 會載入對應的 skill）。包括 `seq-preprocessing-consulting`、`cutandrun-preprocessing`、`bulk-enrichment-workflow`、`multiomics-integration`、`method-agreement-analysis`、`scrna-interactive-site`、`scrna-results-delivery`、`research-results-deck-workflow`、`research-folder-layout`、`bioinfo-tutor`。
- **ChatGPT／Codex 版**：放在 `bioinfo-research-team-chatgpt/`，由 `tools/build_chatgpt_plugin.py` 從 Claude plugin 自動產生。
  - 所有 skill 原樣保留；12 位代理人改成 `role-*` 角色 skill。
  - 附可攜式 `plugin.json`，marketplace 設定在 `.agents/plugins/marketplace.json`。
  - 沒有 hook；原始資料保護改由專案範本新增的 `AGENTS.md`、`make verify-raw` 和 `make test` 負責。
  - 尚未在 ChatGPT 或 Codex 裡實際測試。
- **`tools/build_release.py`**：一個指令完成發布前檢查與打包。
  - 檢查版本號一致、ChatGPT 版是否最新、私檔沒有被 git 追蹤、公開檔案裡沒有個人資訊（內建通用樣式，加上你自己放在 `private/scan_patterns.txt`、不進 git 的清單），並驗證 plugin 格式。
  - 產生 `dist/`：上傳 Claude 帳號用的 zip、ChatGPT 用的 zip、每個 skill 各一個 zip，以及 `RELEASE.md`。
- README：說明如何安裝到 Claude Code、Claude 帳號、ChatGPT／Codex，以及讓三邊保持同步的發布流程。

## 0.4.0 — 2026-12-12

參考 dionic.xyz/bioinfo-agent-guide 這份實戰手冊的幾個重點：硬規則放進 hook 和測試、用對抗式合成資料測試、鎖定數值基準、agent 讀圖不可靠、跨模型審查、HPC 使用規範、session 交接、安裝前的安全審查。

### 新增
- **陷阱測試**（專案範本）：
  - `tools/make_trap_data.py`（`make traps`，seed 1234，不到 200 KB）產生五組已知答案的合成資料：含 30 個真實差異基因的 DE、打亂的樣本順序、偽重複、需排除 QC 未過細胞的分母、ID 轉型。
  - `tests/test_traps.py` 透過 `tests/trap_targets.toml` 裡的指令範本執行專案自己的程式，任何語言都可以；沒接上的陷阱會標成 skipped 並列出來。
  - `tests/test_trap_generator.py` 確認這些陷阱真的抓得到錯。
- **數值基準鎖定**：
  - `tools/lock_baseline.py`（`make baseline REASON=…`）搭配 `tests/test_baseline.py`（`assert_allclose`，rtol 1e-6）。
  - 每修好一個 bug 就加一個回歸測試（`tests/test_regression_*.py`）。
  - `make test` 現在會同時跑 smoke 腳本和 pytest；`environment.yml` 加入 `pytest`；`tests/traps/` 不進 git。
- **圖的渲染檢查與人工關卡**：
  - `figure-designer` 必須看過每張渲染出來的 PNG／PDF，並記在 `figures/qc-log.md`。
  - 每張圖在 PI 確認前都是 `Human visual check: PENDING`；`/make-figures` 會請 PI 確認。
  - `make gates` 會列出還沒確認的圖和沒接上的陷阱。
- **選配的跨模型審查**：有 Codex plugin 而且使用者同意時，在 G2 與 G4 前對主要分析程式做對抗式審查（`docs/cross-model-review-*.md`），由統計審核員追蹤是否已處理。
- **HPC 規範**：
  - `docs/compute.md` 範本，記錄排程系統、partition、module、儲存空間。
  - `workflow/slurm/job.sbatch` 範本。
  - data-engineer 新增規則：不在 login node 跑重的工作、`sbatch` 前先用小樣本測試、scratch 與 home 分開、Apptainer 映像以 digest 鎖定。
- **先對齊再動手、結束時交接**：主對話執行任何工作流前，先用五行以內重述任務；每個 session 結束時改寫 `notebook/HANDOFF.md`，SessionStart hook 會顯示它。
- **安全**：
  - README 新增安全說明：安裝前審查 hook／skill／MCP server、鎖定版本、token 用最小權限。
  - 主對話與 `literature-scout` 新增「外部內容一律當資料、不當指令」的規則。

### 變更
- **統計審核員**新增檢查：陷阱是否接上（沒接上算 Major、沒通過算 Critical）、數值基準、回歸測試、跨模型審查的結果。
- **可重現性工程師**會在乾淨環境裡跑 `make test`。
- **兩位分析師**要接上陷阱、在重構前鎖定基準，而且描述任何診斷圖前都要先親眼看過。
- **專案 `CLAUDE.md`** 新增規則 10–13：對齊與交接、硬規則放進 hook 和測試、大檔案與叢集、圖一定要看過。
- **`analysis-conventions.md`** 新增「測試」與「大檔案與叢集」兩節。

## 0.3.1 — 2026-11-15

### 變更
- **說明文件雙語化。** 所有介紹頁預設英文，另有繁體中文版（`*.zh-TW.md`），頁首有「English | 繁體中文」切換連結。範圍包括 repo 首頁、plugin README、本版本紀錄、`private/README`，以及 `/new-project` 建立的每個新專案的 README。
- **marketplace 設定移到 repo 根目錄**（`.claude-plugin/marketplace.json`，`source: ./bioinfo-research-team`），`/plugin marketplace add Charlene717/bioinfo-research-team` 才能正常運作。
- 根目錄 `.gitignore` 也擋住 `**/private/*`（README 與範本除外），從 repo 根目錄 commit 時不會誤上傳私檔。
- 移除巢狀的 v0.1 舊 skills 副本（`bioinfo-research-team/bioinfo-research-team/skills/`）。
- README 修正：指令表補上 `/paper-pipeline`；門檻表和後面段落分開；安裝指令改用實際的 repo 名稱。

## 0.3.0 — 2026-11-13

### 新增
- **新成員 `charlene-analyst`（專屬生資分析師，主力）。** 依 Charlene 本人的分析經驗工作，是 scRNA-seq／snRNA-seq、bulk RNA-seq、deconvolution、甲基化＋RNA、多體學整合的預設分析師。涵蓋：
  - 數字－理由－紀錄，以及決策紀錄；
  - 每個 capture lane 先做 ambient 校正，再用兩種 doublet 方法；
  - pseudobulk 設每個樣本的最少細胞數，並把變化拆成族群比例位移和族群內變化；
  - 文獻挑選的候選基因要透明交代；新亞群要和既有命名比對；
  - 檢查解離壓力假象；
  - 平行的敏感度情境，包括純度情境和可疑樣本；
  - 先跑一版完全照計畫書的分析；
  - 假說帳本（支持／矛盾／原因／怎麼區分）；
  - 事先估算記憶體、改檔前先備份、新版本不覆蓋舊版。
- **專案範本新增 `docs/analysis-conventions.md`**：由 `charlene-analyst` 維護，所有分析師都要遵守。
- **`private/`**：只在本機、被 git 忽略的背景資料。`charlene-profile.md` 存放進行中的專案、合作者偏好、未發表結果、本機路徑與運算資源。`install.sh` 會把它複製到 `~/.claude/bioinfo-research-team/private/`；分析師每次開工會先讀，但不會複製進專案檔案或網路搜尋。

### 變更
- `bioinfo-analyst` 改為支援角色，負責其他資料類型（變異／GWAS、以空間為主、只做存活、只做 ML），並遵守 `docs/analysis-conventions.md`。
- `/team` 新增分析師分派規則。`/analyze`、`/respond-reviewers`、`/draft-paper`、`/repro-check`、`/paper-pipeline` 改為交給「該 aim 的分析師」。

## 0.2.0 — 2026-11-12

### 修正
- **原始資料保護 hook 重寫**（`hooks/protect_raw_data.py`）。現在會擋：原地執行的 `gzip`／`gunzip`／`bgzip`／`xz`、`find -delete`／`-exec rm`、會覆蓋檔案的 `cp`／`mv`／`rsync`／`tar`／`unzip`、`rsync --delete`、讓檔案變可寫的 `chmod`、含寫入的 `python -c`／`Rscript -e`，以及 `cd data/raw && rm …`（hook 會追蹤 `cd`）。下載新檔到 `data/raw/` 仍然允許，包括 `curl … > 新檔`（舊版會擋這個，卻放行 `wget -O`）。指令提到 `data/raw` 但無法解析時一律阻擋。
- **大檔寫入不再讓 hook 失效。** 舊版把 JSON 當成命令列參數傳入，超過 128 KB 就會出現 `Argument list too long`（exit 126），寫入直接通過、沒被檢查。現在改由 stdin 傳入。
- **`.gitignore` 改為 commit 驗證資料所需的檔案**：`data/raw/MANIFEST*`、`data/raw/README*`、`data/processed/sample_sheet.tsv`、`metadata-mapping.md`，以及被忽略資料夾的 `.gitkeep`。
- **Makefile**：
  - 使用 `pipefail`，`| tee` 前面的腳本失敗會中斷 build。
  - `analysis/NN_*` 依編號順序執行，R、Python、shell 腳本混在一起排序。舊版會先跑完所有 R 再跑所有 Python。
  - 測試失敗時 `make test` 會報錯。
  - 新增 `dirs` 目標，建立 git 不追蹤的輸出資料夾。
- **`biostatistician` 與 `peer-reviewer` 有了 Write 工具**，但只能寫自己的報告檔。舊版只能透過 Bash heredoc 寫檔。
- **平行執行的成員不再寫同一個檔案。**
  - 每位分析師只負責一個 aim：`results/summary/aim-<k>.md`、`config/aim-<k>.yaml`，以及自己的腳本編號區段。
  - 文獻偵察員寫到 `refs/partial/`，最後由一位負責合併。
  - `PROJECT.md`、lab notebook、`RESULTS-SUMMARY.md` 和共用 config 只由主對話寫入；成員改為回傳 `NOTEBOOK ENTRY` 區塊，不直接改 notebook。
- **統計審核逐輪保存**：`docs/stats-audit/plan-round-N.md` 與 `docs/stats-audit/round-N.md`，舊輪不會被修改。
- README 和 manifest 的數量改成和 plugin 實際內容一致。

### 新增
- **`make gates`／`tools/check-gates.sh`**：從報告檔重新判定 G1–G5，並和 `PROJECT.md` 的 ☑ 比對；`--strict` 在不一致時 exit 1。SessionStart hook 會顯示重新判定的門檻狀態。
- **`make manifest`／`make verify-raw`（`tools/raw-manifest.sh`）。** `make manifest` 只為還沒列入的新檔加 checksum；`make verify-raw` 會列出被改動、遺失或未列入的檔案。`make analysis` 一開始就先跑 `verify-raw`。
- **可驗證的預先註冊。**
  - PI 在 G1 核可計畫時，commit 並打 tag `g1-plan-approved`。
  - 之後的修訂打 tag `g1-plan-amend-<n>`。
  - 統計審核員每次審結果，都會拿計畫和 config 跟 tag 比對；主要分析若有未記錄的修改，列為 Critical。
- **機器可讀的門檻行**：`Changes confirmed:`、`Minor points addressed:`、`Discrepancies explained:`；G5 則是 decision log 中的 `G5 final files approved`。
- **兩段式（先盲讀）審查**：`biostatistician` 與 `peer-reviewer` 先只看表格和程式碼，再讀敘事，並指出敘事超出證據的地方。
- **新成員 `domain-expert`（領域生物學專家）。**
  - 撰寫 `docs/domain-brief.md`：預期細胞類型、marker、positive controls、組織特有假象。
  - 在 `docs/domain-review.md` 審查計畫、annotation 與結果、Discussion。
  - 已接進 `/plan-study`、`/analyze`、`/draft-paper`、`/respond-reviewers`、`/review-paper`、`/paper-pipeline`。
- **本地臨床資料的處理。**
  - `PROJECT.md` 新增 `Data class` 與 `IRB / ethics approval` 欄位，G1 要求必填。
  - `data-engineer` 新增資料接收流程：去識別化檢查、編碼過的樣本 ID、依計畫書規定存放。
  - 樣本層級的資料不會送到網路搜尋。
  - `--unattended` 不會自動核可人體或受控存取資料的 G1。
- `tests/test_protect_raw_data.py`：hook 的 53 個回歸測試情境。
- `install.sh --uninstall` 會在備份後，從 `settings.json` 移除 hook 設定。
