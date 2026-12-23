# bioinfo-research-team

**English** | [繁體中文](README.zh-TW.md)

A Claude Code plugin that turns Claude into a bioinformatics research and publication team. Twelve specialist agents work from a research question to a submittable paper through twelve slash-command workflows, under five quality gates that a script recomputes from the report files. A guard keeps raw data immutable.

> Every number traces back to a file, every citation is verified, every figure has a script, and no conclusion goes beyond the evidence.

## What is inside

- **16 agents.** Literature scout, domain biologist, study designer, data engineer, a lead analyst built on the author's own single-cell / multi-omics experience, a supporting analyst, statistical auditor, figure designer, manuscript writer, internal peer reviewer, reproducibility engineer, submission strategist, plus four presentation specialists (example curator, visualization specialist, interface designer, mechanism illustrator).
- **13 analysis and team skills**, included in the same plugin (new in 0.9.0: a bundled gene-set library for offline use, the default single-cell preprocessing and QC flow with two-tool consensus doublet removal, and a token / cost estimate with quick, standard and full plans): sequencing-provider data intake and nf-core preprocessing, CUT&RUN, enrichment after DE, two-layer multi-omics integration, method agreement, interactive single-cell results pages, results hand-over, bilingual results decks, research folder layout, and a bioinformatics tutor.
- **12 workflows**: `/new-project`, `/lit-review`, `/plan-study`, `/analyze`, `/make-figures`, `/draft-paper`, `/review-paper`, `/repro-check`, `/submit`, `/respond-reviewers`, `/paper-pipeline`, `/team`.
- **Quality gates G1–G5.** These cover plan approval, statistical audit, internal review, reproducibility and submission checklist. `make gates` checks them against the reports instead of ticked boxes.
- **Tests for silent statistical errors.** Synthetic known-answer traps catch pseudoreplication, sample misalignment, wrong denominators and ID coercion; a numerical baseline catches refactors that change results. Figures need a rendered-image check and a human sign-off.
- **Raw-data guard and checksum manifest.** Files can be added to `data/raw/` but never changed, and `make verify-raw` checks them before every analysis.
- **A worked example, run end to end:** [`examples/crc-lee2020/`](examples/crc-lee2020/) re-analyses a public colorectal-cancer single-cell study at patient level. Its pre-registered result is "stopped at a positive control — no verdict issued"; the rest is a labelled post-data deviation analysis and a ledger of hypotheses to test. Start with its [report](examples/crc-lee2020/REPORT.md) ([繁體中文](examples/crc-lee2020/REPORT.zh-TW.md)); it shows what the gates, audits and amendments look like when something goes wrong.
  - **See it presented:** [slide-by-slide walkthrough](examples/crc-lee2020/slides/README.md) ([繁體中文](examples/crc-lee2020/slides/README.zh-TW.md)) — 26 slides with speaker notes, shown directly on GitHub; also as [PDF](examples/crc-lee2020/slides/crc-lee2020_walkthrough.en.pdf) and [PowerPoint](examples/crc-lee2020/slides/crc-lee2020_walkthrough.en.pptx).

Full documentation: [`bioinfo-research-team/README.md`](bioinfo-research-team/README.md) · Changes: [`CHANGELOG.md`](bioinfo-research-team/CHANGELOG.md)

## Install

**Claude Code** (terminal or desktop Code tab):
```
/plugin marketplace add Charlene717/bioinfo-research-team
/plugin install bioinfo-research-team@bioinfo-research-team
```

That one plugin contains everything: the team, the workflows and the analysis skills. Updating it updates all of them.

**Claude account** (chat, Cowork and cloud sessions; also syncs down to Claude Code): open the Plugins page, choose "Add", then either "Add marketplace" with this repository, or "Upload plugin" with `bioinfo-research-team-claude-<version>.zip` from a release (built by `tools/build_release.py`).

**ChatGPT / Codex** (the generated edition in [`bioinfo-research-team-chatgpt/`](bioinfo-research-team-chatgpt/README.md); the team members are `role-*` skills and there are no hooks):
```
codex plugin marketplace add Charlene717/bioinfo-research-team
```
Then restart the ChatGPT desktop app, open the Plugins Directory, pick this marketplace and install. To use only the skills, copy folders from `bioinfo-research-team-chatgpt/skills/` into `~/.agents/skills/`. This edition is generated automatically and has not yet been tested inside ChatGPT or Codex; please report problems.

Then open a project folder and type `/team` (Claude) or `@team` (ChatGPT).

Other options, such as loading with `--plugin-dir` or copying into `~/.claude` with `scripts/install.sh`, are described in the [full documentation](bioinfo-research-team/README.md#installation).

## Keeping GitHub, the Claude account and ChatGPT in step (maintainers)

GitHub is the single source of truth. Edit only `bioinfo-research-team/`; `bioinfo-research-team-chatgpt/` is generated. The analysis skills (listed in `tools/analysis_skills.txt`) live in `bioinfo-research-team/skills/` next to the workflows.
0. If you changed an analysis skill in your Claude account: `python tools/sync_account_skills.py` pulls the latest versions into the repository and de-identifies them.
1. Bump `version` in `bioinfo-research-team/.claude-plugin/plugin.json` and add a changelog entry in both languages.
2. `python tools/build_chatgpt_plugin.py` regenerates the ChatGPT edition.
3. `python tools/build_release.py` runs the checks (versions, ChatGPT edition current, no private file tracked, no personal patterns, plugin valid) and builds `dist/`.
4. `git add -A && git commit && git push`.
5. Claude account: refresh the marketplace on the Plugins page, or upload `dist/bioinfo-research-team-claude-<version>.zip`. `dist/RELEASE.md` lists what goes where.

### Updating the repository from a release zip (safe path)

Private files live next to the plugin in `bioinfo-research-team/private/` and are kept out of git by three independent layers: `.gitignore`, `.git/info/exclude`, and git hooks (kept in `tools/git-hooks/`, installed into `.git/hooks/`). To update the repository from a zip, do not unpack it by hand; run, in the repository folder:

```
git update-from-zip            # highest-version bioinfo-research-team_repo_v*.zip in Code_Old_Version/ (a local folder that is never published)
```

It checks the zip, replaces the tracked files, refuses to continue if a private or local-only file is staged, shows a summary, and commits and pushes after you answer `y`. On a fresh clone, turn the protections on once with `cp tools/git-hooks/* .git/hooks/` and `git config alias.update-from-zip '!sh tools/update_repo.sh'`.

## Repository layout

```
.
├── .claude-plugin/marketplace.json   marketplace entry (points to ./bioinfo-research-team)
├── .agents/plugins/marketplace.json  ChatGPT / Codex marketplace entry
├── bioinfo-research-team/            the Claude plugin (source of truth): agents/, skills/, hooks/, scripts/, tests/
├── bioinfo-research-team-chatgpt/    ChatGPT / Codex edition (generated; do not edit)
├── examples/crc-lee2020/             worked example: code, small result tables, figures, interactive page, bilingual report, team records (no raw data)
├── tools/                            sync_account_skills.py, build_chatgpt_plugin.py, build_release.py, update_repo.sh, git-hooks/
├── README.md · README.zh-TW.md       this page
└── .gitignore                        keeps private/ and local R files out of the repository
```

## License

MIT, © Chia-Jung (Charlene) Chang. See [`LICENSE`](bioinfo-research-team/LICENSE).
