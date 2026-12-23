# bioinfo-research-team

[English](README.md) | **繁體中文**

一個 Claude Code plugin，讓 Claude 變成一支生物資訊研究與論文發表團隊。16 位專職 AI 成員透過 12 個斜線指令工作流，從研究問題一路走到可投稿的論文。途中必須通過五道品質門檻，門檻由腳本從報告檔重新判定；原始資料則有保護機制，不會被改動。

> 每個數字都能追溯到檔案、每個引用都經過驗證、每張圖都有腳本、每個結論不超過證據。

## 內容

- **16 位成員**：文獻偵察員、領域生物學專家、研究設計師、資料工程師、以作者本人單細胞／多體學經驗打造的主力分析師、支援分析師、生物統計審核員、圖表設計師、論文撰寫者、內部審稿人、可重現性工程師、投稿策略師，以及四位呈現專家（範例專家、視覺化專家、介面設計專家、機制圖繪製專家）。
- **13 個分析與團隊 skill**：包含在同一個 plugin 裡（0.9.0 新增：可離線使用的內建基因集合資料庫、以兩個工具共識刪除雙聯體為預設的單細胞前處理與品質管制流程、提供快速／標準／完整方案的用量與費用估算），包括定序公司資料驗收與 nf-core 前處理、CUT&RUN、差異表現後的富集分析、兩層多體學整合、方法一致性比較、單細胞結果互動網頁、結果交付、中英結果簡報、研究資料夾編排，以及生資家教。
- **12 個工作流**：`/new-project`、`/lit-review`、`/plan-study`、`/analyze`、`/make-figures`、`/draft-paper`、`/review-paper`、`/repro-check`、`/submit`、`/respond-reviewers`、`/paper-pipeline`、`/team`。
- **品質門檻 G1–G5**：涵蓋計畫核可、統計審核、內部審稿、可重現、投稿清單。`make gates` 直接比對各報告檔，不靠勾選。
- **抓「默默出錯」的測試**：用已知答案的合成陷阱資料，抓出偽重複、樣本錯位、分母錯誤與 ID 被轉型；數值基準會抓出改變結果的重構。每張圖都要經過渲染後檢查與人工確認。
- **原始資料保護與 checksum 清單**：`data/raw/` 只能新增、不能改動；每次分析前都會先跑 `make verify-raw` 檢查。
- **一個實際跑完的範例：**[`examples/crc-lee2020/`](examples/crc-lee2020/) 以病人為單位重新分析一份公開的大腸直腸癌單細胞研究。它的事先登記結果是「在陽性對照關卡停止、未發出判定」；其餘內容是有標註的事後偏離分析，以及一份待驗證的假說清單。請從它的[報告](examples/crc-lee2020/REPORT.zh-TW.md)（[English](examples/crc-lee2020/REPORT.md)）讀起，可以看到關卡、審核與計畫修訂在出狀況時實際長什麼樣子。
  - **看範例呈現：**[逐張簡報導覽](examples/crc-lee2020/slides/README.zh-TW.md)（[English](examples/crc-lee2020/slides/README.md)）——26 張投影片與講稿，直接在 GitHub 上顯示；另有 [PDF](examples/crc-lee2020/slides/crc-lee2020_walkthrough.zh-TW.pdf) 與 [PowerPoint](examples/crc-lee2020/slides/crc-lee2020_walkthrough.zh-TW.pptx)。

完整說明：[`bioinfo-research-team/README.zh-TW.md`](bioinfo-research-team/README.zh-TW.md) · 版本紀錄：[`CHANGELOG.zh-TW.md`](bioinfo-research-team/CHANGELOG.zh-TW.md)

## 安裝

**Claude Code**（終端機或桌面版的 Code 分頁）：
```
/plugin marketplace add Charlene717/bioinfo-research-team
/plugin install bioinfo-research-team@bioinfo-research-team
```

這一個 plugin 就包含全部內容：團隊、工作流和分析 skill。更新它，全部一起更新。

**Claude 帳號**（對話、Cowork、雲端 session 都能用，也會往下同步到 Claude Code）：打開 Plugins 頁，選「Add」，再選「Add marketplace」填入這個 repo，或選「Upload plugin」上傳發布檔 `bioinfo-research-team-claude-<版本>.zip`（由 `tools/build_release.py` 產生）。

**ChatGPT／Codex**（使用自動產生的 [`bioinfo-research-team-chatgpt/`](bioinfo-research-team-chatgpt/README.md)；團隊成員是 `role-*` 角色 skill，沒有 hook）：
```
codex plugin marketplace add Charlene717/bioinfo-research-team
```
接著重開 ChatGPT 桌面版，打開 Plugins Directory，選這個 marketplace 安裝。只想用 skill 的話，把 `bioinfo-research-team-chatgpt/skills/` 裡的資料夾複製到 `~/.agents/skills/`。這一版是自動產生的，還沒有在 ChatGPT 或 Codex 裡實際測試過，有問題歡迎回報。

裝好後打開專案資料夾，輸入 `/team`（Claude）或 `@team`（ChatGPT）。

其他安裝方式（用 `--plugin-dir` 直接載入，或用 `scripts/install.sh` 複製到 `~/.claude`）見[完整說明](bioinfo-research-team/README.zh-TW.md#安裝)。

## 讓 GitHub、Claude 帳號、ChatGPT 保持同步（維護者）

GitHub 是唯一來源。只修改 `bioinfo-research-team/`；`bioinfo-research-team-chatgpt/` 是自動產生的。分析 skill（清單在 `tools/analysis_skills.txt`）和工作流一起放在 `bioinfo-research-team/skills/`。
0. 如果你在 Claude 帳號裡改過分析 skill：執行 `python tools/sync_account_skills.py`，把最新版拉進 repo 並去識別化。
1. 更新 `bioinfo-research-team/.claude-plugin/plugin.json` 的 `version`，在中英兩份 CHANGELOG 各加一段。
2. 執行 `python tools/build_chatgpt_plugin.py`，重新產生 ChatGPT 版。
3. 執行 `python tools/build_release.py`：檢查版本一致、ChatGPT 版是最新、私檔沒被追蹤、沒有個人資訊、plugin 格式正確，然後產生 `dist/`。
4. `git add -A && git commit && git push`。
5. Claude 帳號：在 Plugins 頁重新整理 marketplace，或上傳 `dist/bioinfo-research-team-claude-<版本>.zip`。`dist/RELEASE.md` 會列出每個檔案該放哪裡。

### 用發布壓縮檔更新 repo（安全流程）

私人檔案放在 plugin 旁邊的 `bioinfo-research-team/private/`，由三層互相獨立的保護擋在 git 之外：`.gitignore`、`.git/info/exclude`，以及 git hook（原始檔在 `tools/git-hooks/`，安裝到 `.git/hooks/`）。要用壓縮檔更新 repo 時，不要手動解壓縮；在 repo 資料夾執行：

```
git update-from-zip            # 使用 Code_Old_Version/ 裡版本最高的 bioinfo-research-team_repo_v*.zip（這個本機資料夾不會被發布）
```

它會檢查壓縮檔、替換已追蹤的檔案，只要有私人或僅限本機的檔案被加入提交就拒絕繼續；通過後顯示摘要，你回答 `y` 才提交並推送。剛 clone 下來的 repo 要先執行一次 `cp tools/git-hooks/* .git/hooks/` 和 `git config alias.update-from-zip '!sh tools/update_repo.sh'` 開啟保護。

## Repo 結構

```
.
├── .claude-plugin/marketplace.json   marketplace 設定（指向 ./bioinfo-research-team）
├── .agents/plugins/marketplace.json  ChatGPT／Codex 的 marketplace 設定
├── bioinfo-research-team/            Claude plugin 本體（唯一來源）：agents/、skills/、hooks/、scripts/、tests/
├── bioinfo-research-team-chatgpt/    ChatGPT／Codex 版（自動產生，不要直接改）
├── examples/crc-lee2020/             實際跑完的範例：程式、小型結果表、圖、互動網頁、中英文報告、團隊紀錄（不含原始資料）
├── tools/                            sync_account_skills.py、build_chatgpt_plugin.py、build_release.py、update_repo.sh、git-hooks/
├── README.md · README.zh-TW.md       本頁（英文／中文）
└── .gitignore                        擋住 private/ 與本機 R 檔案，不讓它們進 repo
```

## 授權

MIT，© 張嘉容（Chia-Jung "Charlene" Chang）。見 [`LICENSE`](bioinfo-research-team/LICENSE)。
