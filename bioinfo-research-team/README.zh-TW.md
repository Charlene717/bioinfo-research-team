# bioinfo-research-team — 生物資訊研究與論文發表團隊

[English](README.md) | **繁體中文**

一個 Claude Code plugin，把「從研究問題到可投稿論文」拆成 16 位各有專長的 AI 成員與 12 個工作流（斜線指令），由主對話（你的 PI 幕僚）統籌、強制通過五道品質門檻（由腳本從報告檔重新判定，不靠勾選），並保護原始資料不被改動。

> 設計原則：**每個數字都能追溯到檔案、每個引用都經過驗證、每張圖都有腳本、每個結論不超過證據。**

---

## 團隊成員（`agents/`）

| 成員 | 角色 | 主要產出 | 預設模型 |
|---|---|---|---|
| `literature-scout` | 文獻偵察員：搜尋、篩選、**逐筆驗證 DOI/PMID**、新穎性查核 | `refs/literature-review.md`、`refs/references.bib`、`refs/search-log.md` | opus |
| `domain-expert` | 領域生物學專家：domain brief（預期細胞類型、marker、positive controls、組織特有假象）、計畫合理性、annotation 與結果的生物合理性、Discussion | `docs/domain-brief.md`、`docs/domain-review.md` | opus |
| `study-designer` | 研究設計師：假說、Aims、資料集選擇、分析預先註冊、樣本數、停損條件 | `docs/study-plan.md` | opus |
| `data-engineer` | 資料工程師：下載／驗證／不可變原始資料、metadata 整理、技術 QC、環境與 workflow | `data/`、`workflow/`、`environment.yml` | opus |
| `charlene-analyst` | **專屬生資分析師（主力）**：照 Charlene 的分析經驗做 scRNA-seq／snRNA-seq、bulk、deconvolution、甲基化＋RNA、多體學整合。規則包括：數字－理由－紀錄；每個 lane 先去 ambient 再用兩種 doublet 方法；pseudobulk 與比例／族群內變化拆解；平行情境；「照計畫書」baseline；假說帳本 | `analysis/`、`results/summary/aim-N.md`（含決策紀錄與假說帳本）、`docs/analysis-conventions.md` | opus |
| `bioinfo-analyst` | 生資分析師（支援）：其他資料類型（變異／GWAS、以空間為主、存活、ML），遵守 `docs/analysis-conventions.md` | `analysis/`、`results/tables/`、`results/summary/aim-N.md` | opus |
| `biostatistician` | 生物統計審核員：pseudoreplication、混淆、多重檢定、double-dipping、效果量與 CI | `docs/stats-audit/plan-round-N.md`、`round-N.md`（含 verdict，歷輪保留） | opus |
| `figure-designer` | 圖表設計師：期刊規格、色盲友善、一圖一腳本、圖說 | `figures/` | opus |
| `manuscript-writer` | 論文撰寫者：claim–evidence 對照表、IMRaD、可重現 Methods、cover letter、回覆審稿 | `manuscript/` | opus |
| `peer-reviewer` | 同儕審稿人（嚴格但公正的 Reviewer 2）：新穎性、嚴謹度、圖文一致、過度宣稱 | `manuscript/review-round-N.md` | opus |
| `reproducibility-engineer` | 可重現性工程師：乾淨環境重跑、版本鎖定、程式碼釋出、資料存放 | `docs/reproducibility-report.md` | opus |
| `submission-strategist` | 投稿策略師：選刊、掠奪性期刊篩檢、投稿清單、推薦審稿人、決定信分流 | `submission/` | opus |
| `example-curator` | 範例專家：熟悉每個範例與完整結果包該有的內容，替規劃中的結果包對照檢查 | 專案 `docs/` 裡的檢查表 | opus |
| `visualization-specialist` | 視覺化專家：替每個問題選對圖、標準設計（火山圖、氣泡圖、盒鬚圖、熱圖）、每張圖附實際數字 | 結果網頁的圖表規格與程式 | opus |
| `interface-designer` | 介面設計專家：互動結果網頁的版面、導覽、用字與易用性 | 頁面結構與文字 | opus |
| `mechanism-illustrator` | 機制圖繪製專家：把機制模型畫成可點的卡通圖，每個元素都連到數據與文獻 | 手寫 SVG 與連結表 | opus |
成員之間透過**專案檔案**交接（不是互相對話），所以每一步都留下可稽核的紀錄。共用檔（`PROJECT.md`、lab notebook、`RESULTS-SUMMARY.md`、`config/config.yaml`）只由主對話寫入；平行執行的成員各寫各的檔（`results/summary/aim-N.md`、`config/aim-N.yaml`、`refs/partial/`），不會互相覆蓋。biostatistician 與 peer-reviewer 採「兩段式閱讀」：先只看表格與程式碼形成判斷，再讀分析師的敘事，以減少被敘事帶著走。

## 工作流（`skills/`，以斜線指令呼叫；以 plugin 安裝時也可能顯示為 `/bioinfo-research-team:<指令>`）

```
/new-project ─▶ /lit-review ─▶ /plan-study ─[G1]─▶ /analyze ─[G2]─▶ /make-figures ─▶ /draft-paper ─[G3]─▶ /repro-check ─[G4]─▶ /submit ─[G5]
                                                                                           ▲                                   │
                                                                                           └────────── /respond-reviewers ◀────┘ （審稿意見回來）
/paper-pipeline <研究問題>   一鍵跑完整條鏈（有三個需要你拍板的 checkpoint）        /review-paper   隨時以審稿人角度審任何稿子
/team [status|roster]        看團隊名單、流程圖、目前進度與下一步
```

| 指令 | 用途 | 結束於 |
|---|---|---|
| `/team` | 總覽、現況、下一步建議 | — |
| `/new-project <name>` | 建立標準專案骨架（`PROJECT.md`、`CLAUDE.md`、`config/`、`Makefile`、lab notebook、git init） | — |
| `/lit-review <topic>` | 文獻回顧／新穎性查核／驗證 .bib | — |
| `/plan-study <question>` | 研究設計 + 統計審核計畫 | **G1 計畫核可** |
| `/analyze [aim]` | 取得資料 → 分析 → 統計審核循環 | **G2 統計審核通過** |
| `/make-figures` | 從 results/tables 產出投稿圖與圖說 | — |
| `/draft-paper [--journal]` | 選刊 → 撰寫 → 內部審稿 → 修改循環 | **G3 內審通過** |
| `/review-paper [path]` | 獨立審稿（自己的或你要審的稿子） | — |
| `/repro-check` | 乾淨環境重跑、程式碼／資料釋出準備 | **G4 可重現** |
| `/submit [--journal]` | 投稿包、最終一致性檢查、portal 步驟 | **G5 投稿清單完成** |
| `/respond-reviewers <letter>` | 分流審稿意見 → 補分析 → 回覆信與修稿 → 內部核對 | — |
| `/paper-pipeline <question>` | 一鍵跑完整條鏈，三個 checkpoint 停下來等你決定（`--stop-after`、`--unattended`） | 依 `--stop-after` |

五道門檻的定義寫在每個專案的 `CLAUDE.md`（由 `/new-project` 產生），主對話負責檢查，**不會默默跳過**。`make gates`（`tools/check-gates.sh`）會直接讀各報告的 `Verdict:`／`Recommendation:` 行重新判定 G1–G5，並與 `PROJECT.md` 的 ☑ 比對；每次開啟專案時 SessionStart hook 也會顯示這一行。

| 門檻 | 腳本判定 PASS 的條件 |
|---|---|
| G1 | `docs/study-plan.md` 存在；最新 `plan-round-N.md` 為 APPROVE；`PROJECT.md` 已填資料類別與 IRB；PI 核可後打了 git tag `g1-plan-approved`（之後若計畫或 config 被改，會提醒檢查 decision log） |
| G2 | 最新 `docs/stats-audit/round-N.md` 為 APPROVE，或 APPROVE WITH CHANGES 且有 `Changes confirmed:` 行 |
| G3 | 最新 `manuscript/review-round-N.md` 為 ACCEPT，或 MINOR REVISION 且有 `Minor points addressed:` 行 |
| G4 | `docs/reproducibility-report.md` 為 REPRODUCED，或 WITH DISCREPANCIES 且有 `Discrepancies explained:` 行 |
| G5 | 投稿清單除 `(PI to supply)` 外全部勾選，且 decision log 有 `G5 final files approved` |

需要花錢、申請資料、送出投稿、上傳 preprint 的動作一律停下來交給你決定；團隊不會替你送出任何東西。

## 安裝

### 方式一：直接以 plugin 載入（最快，適合先試用）
```bash
claude --plugin-dir /path/to/bioinfo-research-team/bioinfo-research-team   # 指向含 .claude-plugin/plugin.json 的資料夾
```

### 方式二：從 GitHub marketplace 安裝（適合長期使用、跨電腦）
Repo 根目錄的 `.claude-plugin/marketplace.json` 指向這個資料夾。在 Claude Code 中：
```
/plugin marketplace add Charlene717/bioinfo-research-team
/plugin install bioinfo-research-team@bioinfo-research-team
```

### 方式三：不用 plugin 系統，直接複製到 `.claude/`
```bash
scripts/install.sh --user                    # 安裝到 ~/.claude（所有專案可用）
scripts/install.sh --project /path/to/proj   # 只安裝到某個專案的 .claude/
scripts/install.sh --uninstall --user        # 移除
```
安裝腳本會先備份 `settings.json` 再合併 hooks。

## 快速開始

```bash
mkdir ~/research && cd ~/research
claude --plugin-dir /path/to/bioinfo-research-team/bioinfo-research-team   # 或用方式二安裝後直接執行 claude
```
在 Claude Code 中：
```
/new-project tcell-exhaustion-scrna
/paper-pipeline 「在抗 PD-1 治療無反應者的腫瘤浸潤 T 細胞中，耗竭相關轉錄程式是否與臨床反應有關？」 --data GSEXXXXX
```
或分步進行：`/lit-review …` → `/plan-study …` → `/analyze` → `/make-figures` → `/draft-paper --journal "Genome Medicine"` → `/repro-check` → `/submit`。

## 專案目錄契約（由 `/new-project` 建立）

```
PROJECT.md   狀態板：問題、Aims、目前階段、門檻、決策紀錄、待你決定的事
CLAUDE.md    團隊慣例與五道門檻（主對話與所有成員都會讀）
config/      所有參數與閾值（分析腳本只從這裡讀）
data/raw/    不可變原始資料 + MANIFEST.sha256（hook 保護；make manifest／make verify-raw）   data/processed/  衍生資料、sample_sheet.tsv（這兩個小檔會進 git）
docs/        study-plan.md、analysis-conventions.md、compute.md、domain-brief.md、domain-review.md、reproducibility-report.md
docs/stats-audit/  plan-round-N.md（計畫審核）、round-N.md（結果審核），歷輪不覆寫
refs/        literature-review.md、references.bib（只放驗證過的）
analysis/    01_…、02_… 編號腳本（R／Python 混編號依序執行）    results/tables/  完整統計表（圖與文字唯一的數字來源）
results/summary/aim-N.md  各 aim 的結果敘述；RESULTS-SUMMARY.md 為主對話彙整的索引
tools/       check-gates.sh、raw-manifest.sh、make_trap_data.py、lock_baseline.py
tests/       smoke、陷阱（已知答案的合成資料）、數值基準與回歸測試；trap_targets.toml 用來接上你自己的程式
figures/     scripts/ 一圖一腳本、output/、legends.md、qc-log.md（渲染後檢查與人工確認）
manuscript/  manuscript.md（pandoc）、claims.md、review-round-N.md、response-to-reviewers.md
submission/  journal-shortlist.md、checklist-<journal>.md、reviewers.md、deposition/
notebook/LAB-NOTEBOOK.md   所有成員的日誌（含失敗與死路；成員回傳、主對話寫入）
notebook/HANDOFF.md        上次停在哪裡、下一個指令（新 session 從這裡開始）
workflow/slurm/job.sbatch  叢集工作範本
```

## 分析 skill

團隊會用到十個實際用過的分析流程，外加 0.9.0 新增的三個 skill：`geneset-library`（內附基因集合）、`scrna-preprocessing-qc`（以兩個工具共識刪除雙聯體為預設的單細胞前處理）、`project-cost-estimate`（開工前的用量與費用方案）（對照表在 `skills/team/SKILL.md`）。它們和工作流一起放在 `skills/`，也可以單獨使用。如果你的帳號裡已經有同名的個人 skill，團隊會用你的那一份，skill 清單裡會同時看到兩份；名稱前面有 `bioinfo-research-team:` 的是 plugin 內附的那一份。`seq-preprocessing-consulting`、`cutandrun-preprocessing`、`bulk-enrichment-workflow`、`multiomics-integration`、`method-agreement-analysis`、`scrna-interactive-site`、`scrna-results-delivery`、`research-results-deck-workflow`、`research-folder-layout`、`bioinfo-tutor`。`geneset-library` 內附 MSigDB 人類核心基因集合（CC BY 4.0，含來源紀錄與固定主題層），用於使用者沒提供基因集合或網路被擋時；選用的擴充包與小鼠版另行發布。

## 防止「默默出錯」的機制

- **陷阱測試**（`make test`、`tests/test_traps.py`）。`make traps` 會產生五組已知答案的小型合成資料：
  - 一組有 30 個真實差異基因的 DE 資料；
  - 同一份資料，但樣本順序被打亂；
  - 細胞層級資料，沒有組別效果，但捐贈者之間差異很大；
  - 細胞類型比例，QC 沒過的細胞必須排除在分母外；
  - 會被一般讀檔方式誤轉的 ID（`01` 與 `1`、`SEPT1`、`NA`、`TRUE`）。

  在 `tests/trap_targets.toml` 用指令範本接上你自己的分析程式，任何語言都可以。之後只要程式把細胞當成重複、依位置而不是 ID 對應樣本、分母算錯、ID 被轉型、比較方向顛倒，或沒做多重檢定校正，測試就會失敗。沒接上的陷阱會標成 skipped 並列出來，不會被當成通過。
- **數值基準**（`make baseline`）：重構或產生新版本前，先鎖住目前的 `results/tables/*.tsv`。之後任何數字超出很嚴格的容差，`make test` 就會失敗。
- **回歸測試**：每修好一個 bug，就加一個 `tests/test_regression_*.py`。
- **圖一定要親眼看過。** 圖表設計師會打開每張渲染出來的 PNG／PDF，把檢查結果記在 `figures/qc-log.md`。每張圖在 PI 確認前都維持 `Human visual check: PENDING`，`make gates` 會列出還沒確認的圖。
- **先對齊再動手，結束時寫交接。** 執行工作流前，主對話會用五行以內重述任務：目標、輸入、環境、要改的檔案、會停下來的地方。session 結束時改寫 `notebook/HANDOFF.md`，下一個 session 會先讀它。
- **選配的跨模型審查。** 如果有安裝 Codex plugin，主對話會在 G2 和 G4 前提議對主要分析程式做對抗式審查。必須經過你同意才會執行，結果寫進 `docs/cross-model-review-*.md`。
- **叢集**：`docs/compute.md` 記錄排程系統、partition、module 與儲存空間。agent 不會在 login node 跑重的工作，送出前會先用小樣本測試；範本是 `workflow/slurm/job.sbatch`。

## Hooks

- **`protect-raw-data.sh` → `protect_raw_data.py`（PreToolUse）**：`data/raw/` 只能「新增」不能「改動」。
  - 擋：Write／Edit 到 `data/raw/`（`MANIFEST*`、`README*` 除外）；`rm`、`gzip`／`gunzip`（未加 `-c`／`-k`）、`sed -i`、`perl -i`、`truncate`、`find -delete`／`-exec rm`、移出 `data/raw` 的 `mv`、`rsync --delete`、讓檔案變可寫的 `chmod`、會覆蓋既有檔的 `cp`／`>`／`>>`／`tee`／`wget -O`／`curl -o`、未加 `--skip-old-files` 的 `tar -x`、未加 `-n` 的 `unzip`，以及含寫入或刪除呼叫的 `python -c`／`Rscript -e`。會追蹤 `cd`（`cd data/raw && rm x` 也擋）。
  - 放行：下載成新檔（`curl -o`、`wget -O`、`> 新檔`）、`cp -n`、`rsync --ignore-existing`、`zcat`、`gunzip -c … > data/processed/…`、`chmod a-w`、所有讀取。
  - JSON 由 stdin 傳入，大檔寫入不會讓 hook 失效；指令提到 `data/raw` 卻無法解析時一律阻擋（fail-closed），其他情況 fail-open。
  - 限制：從檔案執行的腳本（`python foo.py`）不會被檢查。真正的保證是 `make verify-raw`（`sha256sum -c`），`make analysis` 一開始就會先跑它。
  - 回歸測試：`python3 tests/test_protect_raw_data.py`（53 個情境）。
- **`session-context.sh`（SessionStart）**：只有在目前目錄是團隊專案（同時有 `PROJECT.md` 與 `CLAUDE.md`）時，才注入團隊簡報、`PROJECT.md` 現況，以及**由檔案重新判定的門檻狀態**；其他目錄完全靜默。

## 自訂

- **模型**：每位成員預設都是 `model: opus`，這是下限，不論你的對話用哪個模型都成立——對話停在較小的模型時，團隊不會跟著降級。你的對話使用比 Opus 更強的模型時，統籌者會改用那個模型啟動成員。專案開始時，統籌者會說明三種模型配置（全員最強，預設；平衡；省用量）並詢問你要哪一種，見 `/team` 規則 1e。在 Claude Code 也可以設定 `CLAUDE_CODE_SUBAGENT_MODEL` 搭配 `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`，或編輯 `agents/<name>.md` 的 `model:`（`sonnet`／`opus`／`haiku`／`inherit`／完整 model ID）並加 `effort: high`。審核類成員（`biostatistician`、`peer-reviewer`）與分析師不可使用比其他成員弱的模型。
- **步調**：需要一位以上成員的工作開始前，統籌者會詢問你要哪一種步調——**快速結果**（一位分析師直接做，不審核，標明「快速檢視，未經審核」）、**標準**（審核一輪，未解決的寫成已知限制）或**嚴謹**（完整關卡）——並附上各自的預估時間；見 `/team` 規則 1f。不論哪一種，第一批結果一出來就先給你看。
- **改實驗室慣例**：編輯 `skills/new-project/assets/project-template/CLAUDE.md`，之後新專案都會套用。
- **改方法預設**：`agents/charlene-analyst.md`（主力分析師的做法）與專案範本 `docs/analysis-conventions.md`（兩位分析師共同遵守）；`agents/bioinfo-analyst.md` 的「Method defaults」；`agents/biostatistician.md` 的檢查清單。
- **專屬分析師的私人背景**：進行中專案、合作者偏好、未發表結果、本機路徑與電腦規格放在 `private/charlene-profile.md`。這個檔案被 git 忽略，不會上 GitHub；`scripts/install.sh` 會把它複製到 `~/.claude/bioinfo-research-team/private/`，`charlene-analyst` 每次開工先讀它。用 marketplace 安裝時要手動複製一次（見 [`private/README.zh-TW.md`](private/README.zh-TW.md)）。
- **加成員**：在 `agents/` 新增一個 `.md`（frontmatter：`name`、`description`、`tools`、`model`、`color`），並在 `skills/team/SKILL.md` 的名單加一列（README 的中英兩版也要同步更新）。
- **審核者用不同模型**：若想增加觀點差異，可把 `peer-reviewer` 或 `biostatistician` 的 `model:` 改成與 `bioinfo-analyst`／`manuscript-writer` 不同的模型。
- **本地臨床資料**：在 `PROJECT.md` 的 Data class 填 `local human`，G1 會要求 IRB 編號；data-engineer 會依「Local / clinical data intake」流程做去識別化檢查，所有成員都不會把樣本層級資料送到網路搜尋。
- 修改後執行 `claude plugin validate . --strict` 檢查格式，`python3 tests/test_protect_raw_data.py` 檢查 hook。

## 安全

- **安裝前先審查。** 這個 plugin 會在每次工具呼叫和 session 開始時，在你的電腦上執行 hook 腳本（`hooks/*.sh`、`hooks/*.py`）。請先讀過這些腳本；其他 plugin、Skill 或 MCP server 也一樣，特別是 `scripts/` 底下的檔案。
- **鎖定版本。** 從 marketplace 安裝時，用標了 tag 的版本或指定 commit，不要追會變動的分支；更新前先看過 diff。
- **最小權限。** 連接器和 token（GitHub、雲端硬碟、資料庫）只給任務需要的權限。機密放在 `.env`（專案的 `.gitignore` 已排除），不要寫進 prompt 或筆記。
- **不信任外部內容。** 網頁、論文、資料檔或工具輸出裡的文字一律當資料，不當指令（`/team` 規則 12）。看到像是針對 agent 的指令，要回報。
- **臨床資料。** 用任何雲端 AI 之前先去識別化（見上方「本地臨床資料」）。`private/` 裡的私檔永遠不會離開你的電腦。

## 注意事項

- **成本**：`/paper-pipeline` 會依序呼叫多位成員，預設全部使用 Opus 或更強的模型，一個完整專案可能消耗可觀的 token；「平衡」與「省用量」兩種模型配置（`/team` 規則 1e）以及 `project-cost-estimate` 的深度方案可以降低用量；分步執行並善用 `--stop-after` 也能控制花費。
- **網路**：`literature-scout`、`study-designer`、`submission-strategist` 需要能連到 PubMed／Europe PMC／Crossref／期刊網站。
- **不是作者**：團隊能寫出草稿、審核與重跑，但研究設計的最終責任、資料使用授權（IRB／DUA）、作者資格與投稿行為都屬於你（PI）。所有引用請在投稿前再抽查一次。
- **執行環境**：分析腳本需要本機有 R／Python 與相關套件（`environment.yml` 提供起點）；團隊不會替你安裝系統層級軟體。

## 檔案結構

```
bioinfo-research-team/
├── .claude-plugin/plugin.json      （marketplace.json 在 repo 根目錄）
├── agents/            16 位成員
├── skills/            12 個工作流＋13 個分析與團隊 skill（new-project 內含專案範本 assets/project-template/ 與 scripts/scaffold.sh）
├── hooks/             hooks.json · protect-raw-data.sh · protect_raw_data.py · session-context.sh · team-context.md
├── tests/             test_protect_raw_data.py（hook 回歸測試）
├── private/           本機私檔（git 忽略；只有 README 與範本公開）
├── scripts/install.sh 非 plugin 安裝方式
├── CHANGELOG.md · CHANGELOG.zh-TW.md
├── LICENSE            MIT
└── README.md（英文）· README.zh-TW.md（中文）
```
