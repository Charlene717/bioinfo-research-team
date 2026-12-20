# Proposed deviations and implementation choices — Aims 1 and 2

> **Resolved by amendment 2 (2026-12-19, tag `g1-plan-amend-2`).** Every item below (D1-D12, the five
> missing config keys and the two risks) was decided in `docs/stats-audit/plan-amendment-2.md` §1, together
> with new items D13-D18; the completed rules are in `docs/study-plan.md` and the frozen keys in
> `config/config.yaml`. The code defects of that audit's §4 (M-1 ... M-9, m-1 ... m-11) were fixed on
> 2026-12-19, each with a test in `tests/test_amendment2.py` (trap-gate tests in `tests/test_aim_helpers.py`),
> and the duplicated keys were removed from `config/aim-*.yaml`. The text below is the original proposal,
> kept unchanged as the record of what was proposed before the decision.

> **Resolved by the results audit, round 1 (2026-12-19, `docs/stats-audit/round-1.md`).** The six Major and
> ten Minor findings of that audit were fixed on 2026-12-19 in the code, not in the plan: the pre-registered
> deliverable `results/tables/reproduction_scorecard.tsv` now holds only `not issued (C6 STOP)` and the
> deviation verdicts live under `*_deviation_A3` column names (Major 1); the co-primary count model's
> quasi-binomial scale was corrected, which changes only `ci_low_count` / `ci_high_count` and the
> count-model p and no verdict (Major 2, pinned by `tests/test_regression_count_model_scale.py`); and every
> row now prints its own caveats, evaluability counts and patient-level evidence (Majors 3-6, Minors 1-9).
> The three questions the audit put to the PI were decided before the fixes: the pre-registered file is
> written but blanked (Q1), the `SPP1+`-excluded check is shown as a post-hoc nominal annex (Q2), and the
> count-model fix needs no plan amendment (Q3). The reporting requests of the G2 domain review
> (`docs/domain-review.md`) were implemented in the same pass, together with the post-hoc annex
> `analysis/16_aim1_posthoc_annex.py` / `analysis/26_aim2_posthoc_annex.py`, whose every row is labelled
> `evidence_level = post hoc (requested by reviewers after results were seen; nominal; changes no verdict)`.
> **No frozen rule, threshold, gene set or verdict label was changed.**


Written 2026-12-19 by `charlene-analyst` while implementing scripts `10-29`. **Nothing here has been
decided.** Each row is a place where `docs/study-plan.md` (frozen at `g1-plan-approved`, amended at
`g1-plan-amend-1`) is silent, ambiguous, or cannot be implemented literally. For each one the scripts
implement **the most literal reading**, the choice is recorded in `results/tables/aim<k>_decision_log.tsv`
and rendered into `results/summary/aim-<k>.md`, and the constant lives in `config/aim-1.yaml` /
`config/aim-2.yaml` (never in a script, never in the frozen config).

**No result had been read when this file was written**: the scripts had been run on synthetic test data
only (`pytest tests/`). Please decide D1-D12 (and the two missing-config-key items) **before the tables
are read**; an item that changes a number after results are seen needs a plan amendment and a new tag.

| # | Plan section | Problem | Literal reading implemented | Proposal / what a decision would change |
|---|---|---|---|---|
| **D1** | §7.0 C2 | The pass rule names `CD3D` (T cells) and `LYZ` (Myeloids) and says "`marker_rank <= 2` for Stromal and Epithelial", but **no gene list exists in `config/config.yaml`** — only the two rank thresholds. The "should be absent" markers are likewise unnamed. | The decisive markers (`COL1A1` for Stromal, `EPCAM` for Epithelial) and the "should be absent" lists are taken from the compartment table of `docs/domain-brief.md` and stored in `config/aim-<k>.yaml: controls.C2`. | Either confirm these lists, or add a frozen key `controls.C2_markers` by amendment. A different list could change whether a compartment passes C2, and a C2 failure makes that compartment's targets *inconclusive (control failed)*. |
| **D2** | §7.0 C2 | `marker_rank` is not defined at a level of aggregation (per sample, pooled, median of per-sample ranks). | Rank of the compartment among compartments in the **cohort-pooled** `Cell_type` pseudobulk (CP10K from summed raw UMI); the number of samples passing the same rule per gene is reported beside it. | Confirm, or switch the decisive rank to the per-sample median. Only an edge case (rank 1 vs 2) could differ. |
| **D3** | §7.1, §7.0 C3 | The frozen scoring rule is "mean of per-gene z-scores **across the samples being compared**, within compartment", but C3 compares *subtypes within one sample*. | z-scores computed across **all subtype pseudobulks of that parent compartment in the cohort**; the sibling comparison (`ambient_epi > max(sibling)`, `support_gene_mean < median(sibling)`) is then made within each sample. | Confirm. The alternative (z within each sample) changes the scale but not the within-sample ordering, so a C3 pass/fail flip is unlikely but possible when a sibling set is tiny. |
| **D4** | §7.0 C7 | C7 has **no numeric definition** of "deviating arm" (no threshold, no minimum genes per arm), and its reference — "the pooled normal-mucosa epithelial reference" — is applied to the immune and stromal compartments too, where every arm would deviate for reasons of cell identity, not copy number. | `median centred log2 ratio` per arm over `>= 20` mapped genes, "deviating" iff `|median| >= 0.2`; computed against **both** the plan's literal epithelial reference **and** a same-compartment normal reference, each reported in its own rows. | C7 is descriptive and non-gating, so this needs no amendment — but the summary sentence ("no transcriptomic evidence of aneuploidy …") depends on the threshold, so please confirm 0.2, or declare C7 dropped. |
| **D5** | §7.2 secondary contrast | "Mann-Whitney with Hodges-Lehmann shift and **exact CI**" does not state a level rule (the paired estimand's "smallest attainable level >= 0.95" is written for the signed-rank interval). | The exact Moses interval at the smallest attainable level `>= 0.95` (maximum attainable if none reaches it), printed in `ci_level_exact`. | Confirm. This row is descriptive and never a verdict. |
| **D6** | §7.0 C6, C7; §7.5 | C6 is written as "`n_pairs_down >= 8` of 10 **SMC** pairs" and C7 against the discovery cohort's pooled normal mucosa; neither has a KUL3 form. | C6 and C7 are **not run in KUL3** (`config/aim-2.yaml`); KUL3 issues no verdict, so a STOP gate there would gate nothing. | Alternative: run C6 in KUL3 as a descriptive 4-of-5 check. Would add a reported number, change no label. |
| **D7** | §6 "Unannotated cells" | The annotation-completeness flag ("excluded-label percentage differs between tumour and normal by more than 5 percentage points within a parent compartment") does not say whether the comparison is per pair or at compartment level. | Flag iff `|mean tumour % − mean normal %| > 5 pp` over the included pairs; the number of pairs whose own gap exceeds 5 pp is reported beside it. | Confirm. The flag is a caveat column, not a verdict input. |
| **D8** | §7.2 R2/R5a vs §7.3 item 2 | §7.2 gives R2 and R5a the design `~ patient + population`, while §7.3 item 2 says they "decide by per-patient counts and **produce no p at all**". | The per-patient counts decide; the paired PyDESeq2 per-gene table is reported as an **annex** for R2 (and the per-sample per-gene values for R5a), contributing no p and no q. No DE annex exists for R5a because its comparator ("the other myeloid subtypes") has no pooled pseudobulk group. | Confirm. Alternatively build a pooled "myeloid minus SPP1+" pseudobulk (raw UMI sums are additive) so that R5a gets the same annex. |
| **D9** | §7.2, §7.4.2 row 5 | "the stress-adjusted model … **reverses sign**" needs an operand. The gene-set score is computed from pseudobulk expression and is identical under both models, so it cannot reverse. | Evaluated on the **adjusted log2FCs**: the adjusted set rule plus a positive sum of signs over the set. | Confirm, or define the clause on a named per-gene quantity. This can only move a row between *reproduced* and *inconclusive (stress-sensitive)*. |
| **D10** | §7.5 | The consistency rule ("same sign **and** overlapping exact intervals") is written for the composition estimand; the expression targets' scorecard effect is a gene-set score HL (R3/R9) or the *SPP1* log2FC with a **Wald** interval (R5b). | The consistency label is computed on exactly those scorecard effect / interval columns, with the interval type named in `effect_measure`. | Confirm, or restrict §7.5 labels to the composition targets and report the expression rows descriptively. |
| **D11** | §7.0 C2 vs §7.4.1 row 3 | C2's failure action is "**STOP** for the affected compartment", while §7.4.1 row 3 requires that compartment's targets to receive *inconclusive (control failed)* — which presupposes that they were computed. | Targets are computed and written as usual; the verdict is set by row 3 and `gating_controls_passed` names the failed control. Nothing downstream of a failed compartment is interpreted. | Confirm (this is the audit's reading in round-3 C3/C4, applied to C2). |
| **D12** | §11 task 10 | The task asks for "one trap case for the count model" inside the trap tests, but `tests/trap_targets.toml` has a fixed set of placeholders (`proportions`, `de`, `de_from_cells`, `roundtrip`) with fixed input contracts; a count-model trap does not fit any of them. | Implemented as a unit test instead: `tests/test_stats.py::test_count_model_falls_back_to_mantel_haenszel_when_all_normals_are_zero` (k_normal = 0 in every pair -> MH fallback, positive sign, no crash), plus `test_count_model_drops_zero_in_both_pairs`. | Confirm, or extend `tools/make_trap_data.py` with a `count_model` trap folder and add the placeholder to the toml (a change to a shared test tool). |

## Missing / proposed config keys (frozen config would need an amendment)

| Key | Why it is needed | Where it currently lives |
|---|---|---|
| `controls.C2_markers` (decisive + should-be-absent gene lists per compartment) | C2's pass rule cannot be evaluated without a gene list (D1) | `config/aim-1.yaml`, `config/aim-2.yaml` (`controls.C2`, marked `todo_missing_config_key`) |
| `controls.C7_min_genes_per_arm`, `controls.C7_arm_deviation_abs_log2`, `controls.C7_reference` | C7 has no numeric rule (D4) | `config/aim-*.yaml` (`controls.C7`) |
| `tests.trap_status_file` | the trap gate needs a named artefact to read; the config names the required traps but not the file | `config/aim-*.yaml` (`trap_gate.status_file` = `results/logs/trap_status.tsv`) |
| `reporting.confidence_from_targets_doc` | the scorecard column `confidence_from_targets_doc` is required by §10 but the high/medium/low labels live only in `docs/reproduction-targets.md` | `config/aim-*.yaml` (`confidence_from_targets_doc`) |
| `stats.unpaired_interval_level_rule` | the secondary contrast's exact CI has no level rule (D5) | `config/aim-*.yaml` (`estimation.unpaired_ci_target_level`) |

## Risks found while implementing (not deviations — consequences of the frozen rules)

* **The frozen low-count filter can empty a matrix when few pairs are complete.** `counts >= 10 in >= 5
  samples` is evaluated on the pseudobulks entering that model; a target with, say, 2 complete pairs has
  only 4 columns, so no gene can pass in 5 samples and no model can be fitted. The scripts then write
  `no gene passes the frozen low-count filter (…) with N pseudobulk columns` and the §7.4.2 / §7.4.4
  precedence lists return *inconclusive (underpowered)* / *not testable* — never a crash and never a
  silent drop. If a target lands there, the honest statement is "not testable with the frozen filter",
  and changing the filter afterwards would be a post-hoc choice.
* **`<sample>::<level>::<population>` is not a unique key.** A `Cell_subtype` label that occurs under
  several compartments — `Unknown` exists in every compartment — produces several pseudobulk groups with
  the same id, and the matrix columns are mangled by pandas to `id`, `id.1`, … The loader now uses the
  mangled matrix column key as `group_id` (the original stays in `group_id_raw`) and verifies that the
  group table and the matrix columns are in the same order; a mismatch exits with a clear message
  instead of silently addressing the wrong pseudobulk.
* **The whole 10-29 chain was dry-run end to end on synthetic inputs** with the same file names, columns
  and group-id format as the real tables (`/tmp/dryrun/`, not committed), to catch runtime errors before
  the real data are touched. Three code bugs were found and fixed that way (duplicate group ids, an
  empty C7 arm table, an unguarded PyDESeq2 call), and the pseudobulk matrix is now cached in memory per
  cohort (int32, ~0.19 GB for SMC) so each script reads the `.tsv.gz` once instead of ~15 times.

## Not a deviation, recorded for completeness

* The IG/TR exclusion of `config: scoring.exclude_gene_families` is applied to every scored gene set except
  `AMBIENT_IG`, which *is* the immunoglobulin question (plan §7.1 exempts plasma-cell questions). Dropped
  genes are reported per score.
* `tests/conftest.py` and `tests/trap_targets.toml` were edited in place to connect the project's own code
  to the traps and to write the trap-status gate file; the originals are in
  `_backup/20261219-1200_connect-traps/` (`_backup/INDEX.md`).
* Scripts are idempotent and skip when their output exists; `make analysis FORCE=1` recomputes.
