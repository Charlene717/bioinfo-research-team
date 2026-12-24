# Changelog

**English** | [繁體中文](CHANGELOG.zh-TW.md)

## 0.9.1 — 2026-12-24

- Pace (team rule 1f): the user chooses quick result / standard / rigorous before multi-agent work, with an elapsed-time estimate for each; results are shown as soon as they exist, wording-only changes do not re-enter the full chain, and the orchestrator stops to ask when the time estimate is exceeded by half.
- Models: every agent now ships with `model: opus` (9 of 16 were pinned to `sonnet`), a floor that does not depend on the conversation's model. New team rule 1e: the default configuration is full strength (Opus, or the conversation's model when that is stronger); the orchestrator explains the three configurations (full strength; balanced; economy), asks once per project, records the choice, applies it per launch, and never downgrades silently.
- Team rule 12b: the orchestrator never goes quiet — when work stops it says so and asks what comes next with a choice question, and every report ends with what is still running.
- Docs: the Claude account copy is an uploaded plugin and is updated with a `.plugin` file, independently of GitHub.

## 0.9.0 — 2026-12-23

- New skill `project-cost-estimate` and team rules 1c–1d: the orchestrator sizes each request (lightweight path vs. full gated chain), offers quick / standard / full plans with token ranges and trimmable items before delegating, logs usage, stops to ask on overrun, and caps audit–revise loops at two rounds. Includes a table mapping the five collaboration patterns (routing, parallel, evaluate-iterate, relay, dynamic orchestration) to the team.

- New skill `scrna-preprocessing-qc`: the team's default single-cell preprocessing and QC flow. Doublets are found with two independent tools per sample and only consensus calls are removed; the intersection, union and expected counts are always printed; parameters are fixed before the first fit; the cell set is versioned. `charlene-analyst`, `bioinfo-analyst`, `data-engineer` and `biostatistician` now follow it.

### Added
- **`geneset-library` skill.** Bundles the MSigDB 2026.2 human core gene sets (11 collections, 14,179 sets, CC BY 4.0, gzipped and sorted) with a fixed resolution order (your file, fresh download, extended pack, bundled core), a provenance row for every analysis, `resolve_genesets.py` (writes GMTs, symbols or Entrez), `annotate_themes.py` and a precomputed fixed theme layer (Hallmark process categories, GO generic slim, collection layer; the Reactome layer is not shipped yet because the Reactome files could not be fetched when it was built). Everything is rebuilt by `build_library.py`, so the mouse release is one more run. KEGG Legacy and BioCarta are not redistributed; KEGG MEDICUS (CC BY-SA 4.0 per the MSigDB licence page) is kept out of the core and goes only in the separately published extended pack. `bulk-enrichment-workflow` M1 and M5 now use it, and M5 frames themes as a fixed layer plus an optional project layer written before the results are seen.
- **Four new members for results packages.** `example-curator` (範例專家) keeps a package checklist against the worked examples and says what is missing or thin; `visualization-specialist` (視覺化專家) owns the interactive charts and the links between them (any gene name opens its box plot; standard volcano design); `interface-designer` (介面設計專家) owns layout, navigation, search, and Materials and Methods and References as navigable pages; `mechanism-illustrator` (機制圖繪製專家) draws the working model as a generated SVG cartoon whose cells and arrows open the data behind them. The `/team` roster and the analysis-skill table route page work to them; `figure-designer` keeps static figures.
- **Team minutes** (`/team` rule 15). The members report to the orchestrator and never talk to each other, so how a decision came about used to be spread over the lab notebook, the audit files and the chat. The orchestrator now keeps `notebook/MEETING-MINUTES.md` and updates it at the end of every phase and before each stop: a decisions table (who decided, when, where it is recorded — including decisions taken without the PI and provisional ones), one section per topic (who raised it, what each member said, decision, owner, what is open, sources), action items, and what the minutes leave out. A translated copy can sit beside it. New project files: the minutes template, `tools/minutes_to_docx.py` and `make minutes` (Word copies from the Markdown; needs `python-docx`). `CLAUDE.md`, `AGENTS.md` and the one-writer rule name the new file.

## 0.8.1 — 2026-12-21

### Added
- The worked example now has a presentation: `examples/crc-lee2020/slides/` holds a 26-slide walkthrough in English and Traditional Chinese (PowerPoint with speaker notes, PDF, and a Markdown page that shows every slide with its notes on GitHub), built by `make slides`. The repository README links to it. The plugin itself is unchanged.

### Fixed (packaging)
- Release zips no longer carry read-only files. The example's write-protected `data/raw/.gitkeep` was packed read-only in 0.8.0, which made the next `git update-from-zip` stop with "Permission denied" on Windows.

## 0.8.0 — 2026-12-19

### Added
- **Worked example `examples/crc-lee2020/`.** The team re-analysed a public colorectal-cancer single-cell study (two GEO cohorts) at patient level from the authors' annotations, end to end: frozen plan, three audited plan amendments, controls, a deviation analysis, an exploratory hypothesis ledger, five figures, an interactive results page and a bilingual report. Its pre-registered result is "stopped at a positive control — no verdict issued"; everything after that is labelled as a post-data deviation analysis. The example keeps the code, small result tables, numerical baseline, audits and lab notebook, and no raw data (`make data` downloads it).
- **Full-text rule for the literature step.** New project tool `tools/fetch_fulltext.py` looks up open-access full text for the keys in `refs/references.bib` (Europe PMC; Unpaywall if you pass your own e-mail), downloads what is open, and writes `refs/fulltext/NEEDED.md` for the rest. `literature-scout`, `/lit-review` and `/team` now stop and ask the PI to supply a key paper that cannot be reached, and label anything read from an abstract only as `abstract-level`, instead of silently relying on the abstract.

### Changed
- **Report length is the user's choice** (`/team` rule 14, `manuscript-writer`): the team no longer sets a word limit on reports and write-ups by itself. It asks the user to choose when length could matter and, without an answer, writes the complete version. Journal limits still apply to manuscripts.
- `scrna-interactive-site` engine: the two condition colours and their string key use neutral names (`--case` / `--ctl`, `t('case')`); which group labels count as the case group is one editable pattern (`CASE_RE` in `charts.js`). A page built with an earlier engine keeps working with its own copy; to move it to the new engine, rename the old case-colour variable and string key in its `views.js` to `--case` / `case`.

## 0.7.2 — 2026-12-19

### Fixed
- The `submit` skill's description contained `<journal>`, which a Claude account rejects when the plugin is saved ("description cannot contain XML tags"). Claude Code's own validator accepts it, so `tools/build_release.py` now checks every skill and agent description for angle-bracket tags.

## 0.7.1 — 2026-12-19

### Added (maintainer tooling; the plugin itself is unchanged)
- `tools/update_repo.sh` (`git update-from-zip`): updates the repository from a release zip in one step. It unpacks into a temporary folder, never touches untracked files, never copies private files, and stops before committing if anything private or local-only is staged.
- Git hooks (`pre-commit`, `pre-push`; sources in `tools/git-hooks/`, installed into `.git/hooks/` so they survive even if every tracked file is removed): refuse to commit or push private files (`private/` other than its README and template), old release archives, RStudio files, or the deletion of `.gitignore`.
- The same exclusions are written to `.git/info/exclude`, so they hold even if `.gitignore` is missing.
- `LICENSE` at the repository root.

## 0.7.0 — 2026-12-19

### Changed
- **One plugin again.** The ten analysis skills are back inside `bioinfo-research-team` (as `bioinfo-research-team:<name>`), so everyone installs a single plugin on Claude Code, in a Claude account and on ChatGPT / Codex, and updating it updates the skills.
- The team still prefers a personal skill of the same name when the user has one in their account, and otherwise loads the plugin's copy. A user with personal copies sees both in the skill list; the plugin's are the prefixed ones.
- `tools/sync_account_skills.py` now updates `bioinfo-research-team/skills/`; the skills it manages are listed in `tools/analysis_skills.txt`.

### Removed
- The companion plugin `bioinfo-analysis-skills`, the `bundled-skills/` snapshot and `tools/build_bundled_skills.py` (all from 0.6.0). If you installed 0.6.0 from the marketplace, run `claude plugin uninstall bioinfo-analysis-skills@bioinfo-research-team` once.

## 0.6.0 — 2026-12-19

### Changed
- **The ten analysis skills are no longer registered by the team plugin**, so installing the team never duplicates skills you already have.
  - Their single source in the repository is the new plugin `bioinfo-analysis-skills/` in the same marketplace. The team declares it as a dependency, so installing the team from the marketplace installs it automatically and marketplace updates deliver its latest version.
  - The team resolves each analysis skill in order: an installed skill of the same name first (your account's version, or `bioinfo-analysis-skills`), then, only when none is installed, the snapshot in `bioinfo-research-team/bundled-skills/`, read by path. It says so when the snapshot was used.
  - The zip for uploading to a Claude account leaves the dependency out, because an uploaded plugin has no marketplace to resolve it from; upload `bioinfo-analysis-skills-<version>.zip` as well, or rely on skills already in the account.
- The ChatGPT / Codex edition still ships the ten skills as ordinary skills.

### Added
- `tools/sync_account_skills.py`: pulls the latest versions of these skills from your Claude account (`~/.claude/skills/synced/`) into the repository, applying your private de-identification rules (`private/deidentify_rules.tsv`, never committed).
- `tools/build_bundled_skills.py`: refreshes the fallback snapshot; `tools/build_release.py` checks it and also builds `bioinfo-analysis-skills-<version>.zip`.

## 0.5.0 — 2026-12-19

### Added
- **Ten bundled analysis skills**, de-identified from the author's own working skills and wired into the team (routing table in `/team`; `data-engineer`, both analysts and `figure-designer` load the matching one): `seq-preprocessing-consulting`, `cutandrun-preprocessing`, `bulk-enrichment-workflow`, `multiomics-integration`, `method-agreement-analysis`, `scrna-interactive-site`, `scrna-results-delivery`, `research-results-deck-workflow`, `research-folder-layout`, `bioinfo-tutor`.
- **ChatGPT / Codex edition** in `bioinfo-research-team-chatgpt/`, generated by `tools/build_chatgpt_plugin.py` from the Claude plugin: all skills as they are, the 12 agents as `role-*` skills, a portable `plugin.json`, and a marketplace file at `.agents/plugins/marketplace.json`. It has no hooks; `AGENTS.md` (new in the project template), `make verify-raw` and `make test` carry the raw-data rule. Not yet tested inside ChatGPT or Codex.
- **`tools/build_release.py`**: one command that checks versions, regenerates-or-verifies the ChatGPT edition, confirms no private file is tracked, scans public files for personal patterns (generic ones plus your own git-ignored `private/scan_patterns.txt`), validates the plugin, and builds `dist/` with the zip for the Claude account, the ChatGPT zip, one zip per skill and `RELEASE.md`.
- README: installing in Claude Code, in a Claude account and in ChatGPT / Codex, and the release routine that keeps them in step.

## 0.4.0 — 2026-12-12

Informed by the practical guide at dionic.xyz/bioinfo-agent-guide (hard rules belong in hooks and tests; adversarial synthetic data; baseline locks; agents misread images; cross-model review; HPC hygiene; handoffs; security vetting).

### Added
- **Trap tests** in the project template: `tools/make_trap_data.py` (`make traps`, seed 1234, < 200 KB) generates five known-answer datasets: DE with 30 true genes, shuffled sample order, pseudoreplication, QC-aware denominators, ID coercion. `tests/test_traps.py` runs the project's own code on them through command templates in `tests/trap_targets.toml` (any language); unconnected traps are skipped and reported. `tests/test_trap_generator.py` checks that the traps really bite.
- **Numerical baseline lock**: `tools/lock_baseline.py` (`make baseline REASON=…`) + `tests/test_baseline.py` (`assert_allclose`, rtol 1e-6). Regression tests per fixed bug (`tests/test_regression_*.py`). `make test` now runs smoke scripts **and** pytest; `pytest` added to `environment.yml`; `tests/traps/` is git-ignored.
- **Rendered-figure check + human gate**: `figure-designer` must look at every rendered PNG/PDF and log it in `figures/qc-log.md`; each figure stays `Human visual check: PENDING` until the PI confirms; `/make-figures` asks the PI; `make gates` lists pending figures and unconnected traps.
- **Optional cross-model review**: with the Codex plugin present and the user's OK, an adversarial review of primary analysis code before G2 and G4 (`docs/cross-model-review-*.md`), checked by the statistician.
- **HPC rules**: `docs/compute.md` template (scheduler, partitions, modules, storage), `workflow/slurm/job.sbatch`, and data-engineer rules (no heavy work on login nodes, subsample test before `sbatch`, scratch vs home, Apptainer pinned by digest).
- **Align-then-act and handoff**: the orchestrator restates every workflow in ≤ 5 lines before acting and rewrites `notebook/HANDOFF.md` at the end of each session; the SessionStart hook shows it.
- **Security**: README section on vetting hooks/skills/MCP servers, pinning versions, least-privilege tokens; untrusted-content rule for the orchestrator and `literature-scout`.

### Changed
- `biostatistician` checks trap connection (unconnected = Major, failing = Critical), baseline locks, regression tests and cross-model findings; `reproducibility-engineer` runs `make test` in the clean environment; both analysts connect traps, lock baselines and look at every diagnostic plot they describe.
- Project `CLAUDE.md`: new rules 10–13 (align/handoff, hard rules in hooks and tests, large files and clusters, figures are looked at); `analysis-conventions.md` gains Tests and Large files/clusters sections.

## 0.3.1 — 2026-11-15

### Changed
- **Bilingual documentation.** Every introduction page defaults to English and has a Traditional Chinese version (`*.zh-TW.md`), with an `English | 繁體中文` switch at the top. This covers the repository front page, the plugin README, this changelog, `private/README`, and the README of every new project created by `/new-project`.
- **Marketplace manifest moved to the repository root** (`.claude-plugin/marketplace.json`, `source: ./bioinfo-research-team`), so `/plugin marketplace add Charlene717/bioinfo-research-team` works.
- The root `.gitignore` also excludes `**/private/*` (except the READMEs and the template), so the private profile cannot be committed from the repository root.
- Removed a stale nested copy of the v0.1 skills (`bioinfo-research-team/bioinfo-research-team/skills/`).
- README fixes: `/paper-pipeline` added to the command table, the gate table is separated from the following paragraph, and the install commands use the real repository name.

## 0.3.0 — 2026-11-13

### Added
- **New agent `charlene-analyst` (lead analyst).** It works from Charlene's own analysis experience and is the default analyst for scRNA-seq / snRNA-seq, bulk RNA-seq, deconvolution, methylation + RNA, and multi-omics integration. It covers:
  - number–reason–record and a decision log;
  - ambient correction, then two doublet methods, per capture lane;
  - pseudobulk with a minimum cell count per sample, and decomposition into proportion shift vs within-population change;
  - transparent handling of literature-driven candidate genes, and comparison of new subtypes with existing nomenclature;
  - checks for dissociation-stress artefacts;
  - parallel sensitivity scenarios, including purity scenarios and suspect samples;
  - a run that follows the proposal exactly;
  - a hypothesis ledger (supports / contradicts / why / what discriminates);
  - memory-aware planning, backups before edits, and new versions that never overwrite.
- **`docs/analysis-conventions.md`** in the project template. `charlene-analyst` owns it and every analyst follows it.
- **`private/`**: local-only context, git-ignored. `charlene-profile.md` holds ongoing projects, collaborators' preferences, unpublished results, local paths and computing resources. `install.sh` copies it to `~/.claude/bioinfo-research-team/private/`, and the agent reads it at the start of each task and never copies it into project files or web searches.

### Changed
- `bioinfo-analyst` is now the supporting analyst for other data types (variants/GWAS, spatial-first, survival-only, ML-only) and follows `docs/analysis-conventions.md`.
- `/team` has an analyst-routing rule. `/analyze`, `/respond-reviewers`, `/draft-paper`, `/repro-check` and `/paper-pipeline` now brief "the aim's analyst".

## 0.2.0 — 2026-11-12

### Fixed
- **Raw-data hook rewritten** (`hooks/protect_raw_data.py`). It now blocks in-place `gzip`/`gunzip`/`bgzip`/`xz`, `find -delete` / `-exec rm`, overwriting `cp`/`mv`/`rsync`/`tar`/`unzip`, `rsync --delete`, `chmod` that grants write, inline `python -c` / `Rscript -e` writes, and `cd data/raw && rm …` (the hook tracks `cd`). New downloads into `data/raw/` are still allowed, including `curl … > new-file` (the old hook blocked this, while `wget -O` was allowed). Commands that mention `data/raw` but cannot be parsed are blocked.
- **The hook no longer fails open on large writes.** The JSON payload used to be passed as a command-line argument, so writes over 128 KB hit `Argument list too long`, exited with 126, and went through unchecked. The payload now goes through stdin.
- **`.gitignore` now commits the files needed to verify the data**: `data/raw/MANIFEST*`, `data/raw/README*`, `data/processed/sample_sheet.tsv`, `metadata-mapping.md`, and the `.gitkeep` files for ignored folders.
- **Makefile**:
  - Uses `pipefail`, so a failing script before `| tee` now stops the build.
  - Runs `analysis/NN_*` scripts in numeric order with R, Python and shell scripts mixed together. Before, all R scripts ran first and then all Python scripts.
  - `make test` now fails when a test fails.
  - New `dirs` target creates the output folders that git does not track.
- **`biostatistician` and `peer-reviewer` have the Write tool**, limited to their own report files. Before, they had to write files through Bash heredocs.
- **Agents running in parallel no longer write to the same files.**
  - Each analyst works on one aim: `results/summary/aim-<k>.md`, `config/aim-<k>.yaml`, and its own script-number block.
  - Scouts write to `refs/partial/`, and a final scout merges the results.
  - The orchestrator is the only writer of `PROJECT.md`, the lab notebook, `RESULTS-SUMMARY.md` and the shared config. Agents return a `NOTEBOOK ENTRY` block instead of editing the notebook.
- **Statistical audits are kept per round**: `docs/stats-audit/plan-round-N.md` and `docs/stats-audit/round-N.md`. Earlier rounds are never edited.
- README and manifest counts now match the plugin contents.

### Added
- **`make gates` / `tools/check-gates.sh`** recomputes G1–G5 from the report files and compares them with the ☑ marks in `PROJECT.md`. The `--strict` flag makes it exit 1 on a mismatch. The SessionStart hook shows the recomputed gate line.
- **`make manifest` / `make verify-raw` (`tools/raw-manifest.sh`).** `make manifest` adds checksums only for files not yet listed. `make verify-raw` reports files that are changed, missing or not listed. `make analysis` runs `verify-raw` first.
- **Enforceable pre-registration.**
  - When the PI approves the plan at G1, it is committed and tagged `g1-plan-approved`.
  - Later amendments get a tag `g1-plan-amend-<n>`.
  - The statistician diffs the plan and config against the tag in every results audit; an undocumented change to the primary analysis is a Critical finding.
- **Machine-readable gate lines**: `Changes confirmed:`, `Minor points addressed:` and `Discrepancies explained:`. For G5, a decision-log row `G5 final files approved`.
- **Two-pass (blind-first) protocol** for `biostatistician` and `peer-reviewer`. They read the tables and code first, then the narrative, and report any place where the narrative goes beyond the evidence.
- **New agent `domain-expert`** (domain biologist).
  - Writes `docs/domain-brief.md`: expected cell types, markers, positive controls and tissue artefacts.
  - Reviews the plan, the annotation and results, and the Discussion, in `docs/domain-review.md`.
  - Wired into `/plan-study`, `/analyze`, `/draft-paper`, `/respond-reviewers`, `/review-paper` and `/paper-pipeline`.
- **Handling local clinical data.**
  - `PROJECT.md` has new `Data class` and `IRB / ethics approval` fields, and G1 requires them.
  - `data-engineer` has a new intake section: de-identification check, coded sample IDs, storage per protocol.
  - No sample-level data goes into web searches.
  - `--unattended` never auto-approves G1 for human or controlled-access data.
- `tests/test_protect_raw_data.py`: 53 regression cases for the hook.
- `install.sh --uninstall` now also removes the hook entries from `settings.json` (after making a backup).
