# Statistical audit — 2026-12-19 — plan amendment 2 (Aims 1–2: gaps D1–D12, five config keys, two risks; code review before the first run)

Scope: `docs/deviations-proposed.md` (all), `docs/study-plan.md` (§3, §6, §7.0–§7.5, §11, §14), `config/config.yaml`,
`config/aim-1.yaml`, `config/aim-2.yaml`, `docs/domain-brief.md` (compartment marker table, lines 100–115),
`docs/reproduction-targets.md` (confidence column), `data/processed/metadata-mapping.md`,
`docs/stats-audit/plan-round-3.md`, `docs/stats-audit/plan-amendment-1.md`; code read: `analysis/lib/verdicts.py`,
`stats.py`, `scorecard.py`, `aim.py`, `tableio.py`, `composition.py`, `run_composition.py`, `expression.py`,
`run_expression.py`, `annotation.py`, `controls_bio.py`, `run_controls.py`, `run_correlation.py` (gate),
`proportions_cli.py`, `de_cli.py`, `analysis/10`, `13`, `18`, `28`, `tests/conftest.py`, `tests/trap_targets.toml`,
test names in `tests/test_*.py`. Commit `0a0a96a` (HEAD).
Verification (synthetic only):
`python qc/stats-audit/plan_amend2_c2_fragility.py > qc/stats-audit/plan_amend2_c2_fragility.log` and
`python qc/stats-audit/plan_amend2_code_checks.py > qc/stats-audit/plan_amend2_code_checks.log`;
`python -m pytest -q tests` → 98 passed, 1 skipped (`test_baseline`: no baseline locked).

Verdict: AMENDMENT RECOMMENDED
CODE: FIX REQUIRED BEFORE RUN

## 0. Pre-registration statement (what has and has not been seen)

- **Plan and frozen config unchanged since `g1-plan-amend-1`.** `git diff g1-plan-amend-1 -- docs/study-plan.md
  config/` touches only the two new files `config/aim-1.yaml` and `config/aim-2.yaml` (+146 lines). These are
  implementation constants. Nothing in `config/config.yaml` or the plan changed.
- **No target outcome exists on disk or in git.** `git status` was clean before my test run. Running `pytest`
  then rewrote the tracked `results/logs/trap_status.tsv`; only timestamps changed (see defect M-6).
  `git log --name-only -- results/tables results/summary` lists only data-step files (commits `ea2d8f7`,
  `9a04a96`): `c1_*`, `c8_*`, `cell_counts_by_sample`, `pseudobulk_groups_*`, `qc_*`, `sample_sheet_checks`,
  `stromal_subtype_top_markers_*`, and three build artefacts not on the orchestrator's list: `h5ad_build_{SMC,KUL3}`
  (matrix build statistics) and `gene_to_arm_summary` (gene→arm mapping counts). None of these holds a target
  statistic. There is no `aim*_*`, `controls_status_*`, `c2_*`–`c7_*` or `scorecard*` file, and
  `results/summary/` holds only `data-qc.md`. HEAD `0a0a96a` touches no results table.
- **What I opened.** The `Cell_type` rows of `results/tables/c1_label_counts.tsv`. These are the six compartment
  totals per cohort, the same annotation counts as plan §5.1. I also read the header lines of `c8_summary.tsv`,
  `h5ad_build_SMC.tsv` and `gene_to_arm_summary.tsv`.
- **What I did not open.** `cell_counts_by_sample.tsv`, `pseudobulk_groups_*`, `qc_per_*`,
  `stromal_subtype_top_markers_*`, `results/summary/data-qc.md`, anything under `results/objects/`, and no
  analysis script. No subtype count, gene value or QC depth informed any decision below. The C2 rule (D1) was
  derived from a synthetic model with vague priors, not from the project's QC tables.
- **One caution for the record.** `stromal_subtype_top_markers_*` was produced by the data step (plan §11 task 5).
  It contains expression-derived marker rankings for `Stromal 1/2/3`. If anyone has read it, *FAP* or contractile
  genes may have been seen there, and those bear on R2 and on the R11 gate. None of the decisions here depends on
  that table. The orchestrator should record in the notebook whether it was viewed (Question 3).
- **Count of cell-type compartments** (needed for the C2 rank rule): six in each cohort (Epithelial cells,
  Stromal cells, Myeloids, T cells, B cells, Mast cells). Source: `c1_label_counts.tsv`. Note that
  `metadata-mapping.md` does not state this number explicitly.

Every decision below is therefore a **pre-specification completed before any target outcome, subtype count or
expression value is read**. Where I CHANGE the literal reading, the change completes a rule that the frozen plan
left silent or not implementable. It is not a response to data.

## 1. Decision table

"Verdict impact": whether this decision can change a confirmatory verdict (§7.4.1–7.4.3), an annotation-sanity
label (§7.4.4), a KUL3 consistency label (§7.5), or nothing.

| # | Item | Decision | Reason (short) | Verdict impact |
|---|---|---|---|---|
| D1 | C2 gene lists; "should be absent" rule | **CHANGE.** Lists frozen verbatim from the domain-brief table (decisive *CD3D*, *LYZ*, *COL1A1*, *EPCAM*; should-be-absent lists as given). A should-be-absent marker passes iff `marker_rank >= 3` **or** its pooled CP10K is ≤ 0.1 × the top compartment. The lenient swap is restricted to Stromal↔Epithelial as written. Exact text in §3.1 | The literal rank rule ranks a compartment by contamination **among the non-expressing compartments**, so it fails on ambient RNA and doublets. In synthetic runs with vague priors, T cells fail C2 in 96–97 % of runs without any mislabelling. Under the completed rule the rate is ≤ 0.3 %, and 15 % genuine lineage contamination still fails in ≥ 99.5 % of runs (log) | **Yes.** C2 failure → *inconclusive (control failed)* for every T-cell or Myeloid target |
| D2 | C2 aggregation level | **ACCEPT** cohort-pooled `Cell_type` pseudobulk over all cells and all samples of the cohort. Rank defined as 1 + number of compartments strictly higher. Per-sample ranks descriptive | Pooled CP10K is stable where per-sample compartments are tiny (normal myeloids ≈ 37 cells per sample). A median of per-sample ranks over 6 compartments is noisier and has more ties | Only at a rank 1/2 edge |
| D3 | C3 z-scope | **CHANGE (via D13).** Cohort-wide z is kept, but over eligible pseudobulks only (≥ 20 cells, excluded labels removed) | The analyst's "ordering unchanged" claim is false for multi-gene scores. Per-gene SD weights depend on the scope, and tiny or `Unknown` pseudobulks inflate the sibling maximum | **Yes** (C3 → R5b, R5a) |
| D4 | C7 numeric definition | **CHANGE.** Same-compartment pooled-normal reference (for epithelium this is the plan's normal-mucosa epithelial reference). Autosomal arms only, IG/TR excluded. Genes with reference CP10K ≥ 1. log2((x+1)/(ref+1)) centred by the pseudobulk median. ≥ 20 genes per arm; deviating iff \|arm median\| ≥ 0.2. Per-sample comparison; cohort statement by strict majority. Exact text in §3.2 | Without an expression filter the arm median is pinned at ≈ 0 by non-expressed genes. Synthetic 1.5× gain: 0.021 over all genes vs 0.461 over expressed genes. The "no evidence of aneuploidy" sentence would then be produced by construction. The epithelial reference for immune or stromal compartments measures cell identity, not copy number. Sex chromosomes differ by patient sex | None (non-gating); changes a caveat sentence |
| D5 | Unpaired exact CI level | **ACCEPT** exact Moses interval at the smallest attainable level ≥ 0.95 (maximum attainable if none) | Same rule as the paired estimand; descriptive row | None |
| D6 | C6/C7 in KUL3 | **ACCEPT** (not run as gates in KUL3) | KUL3 issues no verdict, so a STOP there gates nothing. A descriptive KUL3 colonocyte row may be added without amendment | None |
| D7 | Annotation-completeness flag | **ACCEPT** \|mean tumour % − mean normal %\| > 5 pp over the pairs included in the target, with the per-pair count beside it | Literal and simplest; caveat column only | None |
| D8 | R2/R5a design vs "no p" | **ACCEPT.** Per-patient counts decide; R2's paired DE table is an annex without p or q; no pooled R5a annex | §7.3 item 2 is explicit. An extra R5a pseudobulk adds analysis without decision value | None |
| D9 | Operand of "reverses sign" | **CHANGE.** For R3/R9: the **mean of the stress-adjusted unshrunken log2FCs over the set genes with non-NA statistics** ≤ 0 (0 within tolerance counts as reversed). For R5b: unchanged (adjusted *SPP1* log2FC ≤ 0) | The analyst's "sum of signs > 0" is implied by the set rule (≥ 3/5 up and none down gives a sum ≥ 1), so the clause would be a no-op. The mean log2FC is the natural set direction | Yes, only reproduced → *inconclusive (stress-sensitive)* |
| D10 | §7.5 label for expression targets | **ACCEPT** labels on the scorecard columns: R3/R9 use the gene-set score HL with exact Walsh interval; R5b uses the *SPP1* log2FC with Wald 95 % interval (named in `effect_measure`). A label requires **all 5 core / all 6 border complete pairs**, else *not testable* | §4 Aim-2 criterion asks for a label for every SMC-testable target. The R3/R9 score is in cohort-specific z units, so overlap is a heuristic; the report must say so | KUL3 labels only |
| D11 | C2 "STOP" vs row 3 | **ACCEPT.** Compute; verdict by row 3; nothing downstream interpreted | Same resolution as round-3 C3/C4 | None beyond the plan |
| D12 | Count-model trap | **CHANGE (gate wiring).** Unit tests accepted as the trap, but they must gate: add trap `count_model` (the two `test_stats.py` count-model tests) to `tests.required_connected_traps`, and the gate must require `pytest_exitstatus == 0` | §11 task 10 says this trap must PASS before any verdict. At present a failing count-model test would not block | None if the code is right; blocks verdicts if not |
| D13 | (new) Sibling sets and z-scope for all scored comparisons | **CHANGE.** Siblings and comparators = other `Cell_subtype` labels of the parent minus the excluded labels and the population's own labels, with pseudobulk ≥ 20 cells in that sample. z across exactly the eligible pseudobulks entering the comparison. Exact text in §3.3 | The plan's 20-cell pseudobulk minimum and the excluded-label rule apply to every pseudobulk; the code ignores both in C3, C4, C6 and R2 | **Yes** (C6 STOP, C3, R2) |
| D14 | (new) R11 gate eligibility | **CHANGE.** "Tumours having both pseudobulks" = both groups ≥ 20 cells, in tumours with ≥ 200 cells | A 2-cell "pseudobulk" is not a pseudobulk under §7.2. The code counts any group | **Yes** (R11 gate → p = 1) |
| D15 | (new) Blocking factor for `~ patient + population` (R8, R2 annex) | **CHANGE.** The block is the **sample** (`~ sample + population`), the pairing unit defined in §7.4.4(c) | With both tumour and normal samples per patient, a patient block leaves tissue-level baselines in the residual | R8 label only (annotation sanity) |
| D16 | (new) R5b "significantly down" | **CHANGE (clarification).** R5b's set is {*SPP1*}: down iff *SPP1* log2FC < 0 and raw Wald p < 0.05 (BH of one gene = p) | The code applies BH over the 4-gene `SPP1_TAM_CORE` | Yes, R5b row 6 vs 7 |
| D17 | (new) Zero tolerance; `n_used` | **CHANGE.** \|estimate\| ≤ 1e-8 has no sign. `n_used` = number of non-zero paired differences (the realised signed-rank n). Count model and weighted estimate drop zero-in-both pairs only | A GLM on symmetric data returned −2.2e-16 and acquired a sign (log). An exact non-zero-count tie is dropped by the rank test but informative for the count model | Edge cases only |
| D18 | (new) R12 row | **CHANGE.** R12 = "k of 3 of R1/R4/R7 with §7.5 label *directionally consistent* (primary contrast)", with the three labels listed. No label of its own | The code invents a sign-only label (all three agree / some / none) that ignores intervals and *not testable* | None (descriptive) |
| Key | `controls.C2_markers` (+ C2 rule keys) | **ADD to frozen config** (§3.6) | Required by D1 | — |
| Key | `controls.C7_*` | **ADD** (§3.6) | Required by D4 | — |
| Key | `tests.trap_status_file` | **ADD**, with `trap_gate_requires` (content hash, exit status) | D12, defect M-6 | — |
| Key | `reporting.confidence_from_targets_doc` | **ADD.** Values checked against `docs/reproduction-targets.md` and identical to the aim configs | §10 column; freezes the labels | — |
| Key | `stats.unpaired_interval_level_rule` | **ADD** | D5 | — |
| Risk 1 | Low-count filter with < 5 pseudobulk columns | **CONFIRMED, no filter change.** See §2.6 for the labels | Changing the filter after seeing it bite would be post hoc | Label only as stated |
| Risk 2 | Duplicate `group_id` | **ACCEPTED: the loader is sound.** It reproduces pandas mangling exactly for real ids, and the order check fails closed in the one adversarial case where it does not (log §4). `group_id()` is used nowhere | — | None |

## 2. Reasoning on the items to scrutinise

### 2.1 D1/D2 — C2 is a STOP gate, so its should-be-absent half must not fail on artefacts

The frozen pass rule says "should be absent markers have `marker_rank >= 3`" among the cohort's **six**
compartments. For a marker expressed by one compartment (e.g. *MS4A1* in B cells), rank ≥ 3 for T cells requires
that **at least one other non-expressing compartment carries more of that transcript than T cells do**. That
compares ambient and doublet loads. It says nothing about the label. T cells are the lowest-UMI compartment, so per
CP10K they carry the largest ambient share. They are also the commonest doublet partner. The analyst's lists
therefore fail most easily exactly for T cells. Results of `plan_amend2_c2_fragility.py` (synthetic; compartment
sizes from §5.1; vague priors on depth, marker CP10K, doublet rate 2–10 %, ambient 1–10 % scaled by 1/UMI):

| Compartment, marker | P(literal rule fails) SMC / KUL3 | P(completed rule fails) | Median fold below top (5th pct) |
|---|---|---|---|
| T cells, *MS4A1* | 0.967 / 0.960 | 0.000 / 0.000 | 45 (20) / 40 (19) |
| T cells, *EPCAM* | 0.843 / 0.834 | 0.003 / 0.000 | 31 (14) / 42 (20) |
| T cells, *LYZ* | 0.207 / 0.167 | 0 / 0 | 85 (38) / 101 (46) |
| Myeloids, *CD3D* | 0.315 / 0.378 | 0 / 0 | 71 (36) / 105 (48) |
| Stromal *PTPRC*, Epithelial *PTPRC* | 0 / 0 | 0 / 0 | passes trivially by rank (four immune compartments outrank) |
| **Any should-be-absent failure: T cells / Myeloids** | **0.967 / 0.316 (SMC)** | ≈ 0 | — |

With 15 % or 30 % of a compartment's UMI genuinely from the marker's lineage, the completed rule fails in
99.5–100 % of runs for every tested pair (T←B *MS4A1*, T←Myeloid *LYZ*, Myeloid←T *CD3D*, Stromal←Epithelial
*EPCAM*, Epithelial←Stromal *COL1A1*). The model is illustrative: its absolute rates depend on the priors. The
direction does not depend on them. The literal rule fails a correctly labelled compartment for reasons that are
not mislabelling. The `domain-brief.md` table says the same in words: "strong, broad expression is a
doublet/ambient warning, not that a few counts are fatal."

**Why "OR 10-fold" rather than replacing the rank or demoting to a flag.** (i) It stays as close to the frozen
wording as possible: every literal pass remains a pass, so the completion can only rescue a literal failure, and
only when the compartment sits at least an order of magnitude below the expressing compartment. (ii) It keeps the
should-be-absent part as a gate, as frozen, rather than demoting it to a flag. (iii) The factor 10 is the same
dominance factor already frozen for C8 (amendment 1). It is a round number set before any C2 value exists, so it
cannot be tuned. (iv) It also removes a tie artefact of the code's `method="min"` ranks. A should-be-absent gene
with zero UMI in the tested compartment and in four others gets rank 2 and fails (log §6, Myeloids/*CD3D*). Under
the completion, 0 ≤ top/10 passes.

**Decisive markers.** *CD3D* and *LYZ* are named by the plan. *COL1A1* and *EPCAM* are the first positive marker
of their rows in the referenced table: a mechanical choice, not a selection, so I accept them. All four are
expected at rank 1 by a wide margin. The frozen lenient rule allows rank 2 **only** behind the swap partner
("may legitimately swap with each other only"). The code accepts rank 2 behind any compartment (log §6: Stromal
*COL1A1* behind Myeloids passes). That is a code defect (M-1).

**D2.** I accept the cohort-pooled pseudobulk over all cells of the compartment, including excluded-label cells,
in all samples. C2 is about the `Cell_type` label, and inclusion thresholds do not apply to it. Per-sample ranks
are reported only.

### 2.2 D4 — C7 needs an expression filter and a same-compartment reference

C7 is non-gating, but its failure text ("no transcriptomic evidence of aneuploidy in the labelled tumour
epithelium") caveats every epithelial statement. As implemented: (a) every mapped gene enters, most of them with
near-zero CP10K, so log2((x+1)/(ref+1)) ≈ 0 for most genes and the arm median stays near 0 (log §7). (b) Immune
and stromal pseudobulks are compared with the epithelial reference, which measures identity and clusters by locus
(HLA on 6p; keratins on 12q and 17q). (c) Xp, Xq and Yq differ between a female or male sample and a mixed-sex
pooled reference. (d) Pseudobulks of any size enter, including 1–19-cell groups. (e) The summary compares a mean
over tumour-epithelial samples with a mean pooled over all other compartment-samples, not "from the same samples".
The exact rule in §3.2 fixes all five. 0.2 and 20 genes are kept from the analyst's proposal, as round values set
before data; the 1-CP10K expression filter is new.

### 2.3 D9 — the analyst's operand is vacuous

If the adjusted set rule is met (R3: ≥ 3 of 5 up at q < 0.05 with none down; R9: ≥ 2 of 3), the sum of signs is at
least 3 − 2 = 1 > 0. The extra clause can therefore never fire, and "or reverses sign" would be dead text. The
mean adjusted log2FC over non-NA set genes can be ≤ 0 while the set rule holds, e.g. when non-significant genes are
strongly negative. It is the natural "direction of the set" in the adjusted model. It can only move a row from
*reproduced* to *inconclusive (stress-sensitive)*.

### 2.4 D10 — expression consistency labels

Accepted, because §4 asks for a label for every SMC-testable target. Two precisions. (i) A label requires all 5
core or all 6 border complete pairs (§6 wording). The code uses `n_complete_pairs >= 2` (m-3). (ii) The R3/R9 HL
is in z units standardised within each cohort's compared pseudobulks. Same sign is comparable. Interval overlap is
a heuristic on similar standardised scales, and the Aim-2 text must say so. R5b compares log2FC Wald intervals on a
common scale.

### 2.5 D8, D11, D15

D8: accepted as the literal §7.3 reading. D11: accepted; round-3 C3/C4 already established "compute, label by
row 3, do not interpret". D15 is new. R8's complete pair is a *sample* (§7.4.4 c), and both the tumour and the
normal sample of each matched patient contribute. `~ patient + population` then puts the two tissues of one patient
into one block. The tissue-level baseline of every gene goes into the residual, which inflates dispersion and
mis-specifies the pairing. `~ sample + population` is the paired design the plan describes in words. This affects
only the annotation-sanity label of R8 and the R2 annex.

### 2.6 Risk 1 — the frozen low-count filter (≥ 10 counts in ≥ 5 pseudobulk columns)

Confirmed, and **no filter change**. Where it can bite:

- **SMC confirmatory R3/R5b/R9.** Fewer than 7 complete pairs → §7.4.2 row 2 (*inconclusive (underpowered)*,
  `7.4.2-2`, family p = 1) fires before the filter matters. With ≥ 7 complete pairs (≥ 14 columns), column count
  cannot empty the filter. If the main model nevertheless returns no results, the set genes are NA → p = 1, set
  rule not met, margin clause impossible → `7.4.2-7`.
- **R8.** Fewer than 7 complete samples → *not testable* (`7.4.4-1`).
- **KUL3.** The consistency label requires all 5 core / 6 border complete pairs (10/12 columns) → otherwise
  *not testable* (§7.5).
- **Elsewhere.** The filter can empty a matrix only in sensitivity rows (50-cell) or descriptive rows. There the
  honest label is "not testable with the frozen filter", as the analyst wrote.

### 2.7 Risk 2 — duplicate group ids

`mangle_duplicates` reproduces pandas' renaming exactly for repeated `<sample>::Cell_subtype::Unknown` ids (log
§4). Every consumer selects groups by `(level, parent_cell_type, population, sample)` and uses the mangled key, and
`group_id()` is never called. `_validate_group_alignment` compares the full mangled header with the group table in
order and exits on any mismatch. The one case where our mangling diverges from pandas (a raw label already ending
in ".1") therefore fails closed. The chunked reader's `usecols` accepts mangled names (checked with pandas 3.0.5).
Sound.

## 3. Exact text for the orchestrator to apply (verbatim)

### 3.1 §7.0 — replace the whole C2 row

```
| **C2** | Compartment marker sanity (`docs/domain-brief.md` compartment table; rule completed 2026-12-19, amendment 2, before any expression value was read) | On the **cohort-pooled** `Cell_type` pseudobulk of each of the cohort's six compartments (all cells of the compartment, all samples of the cohort): `cp10k(g, X)` = Σ raw UMI of gene g ÷ Σ total UMI × 10⁴; `marker_rank(g, X)` = 1 + number of compartments with strictly higher `cp10k(g, ·)`. **Decisive markers** (`config: controls.C2_markers.decisive`): *CD3D* in `T cells` and *LYZ* in `Myeloids` need `marker_rank == 1`; *COL1A1* in `Stromal cells` and *EPCAM* in `Epithelial cells` need `marker_rank == 1`, or `marker_rank == 2` **with the rank-1 compartment being the other of these two** (they may swap with each other only). **Should-be-absent markers** (the domain brief's "should be ~absent" column verbatim: `T cells` *LYZ*, *EPCAM*, *MS4A1*; `Myeloids` *CD3D*, *EPCAM*, *MS4A1*; `Stromal cells` *EPCAM*, *PTPRC*; `Epithelial cells` *PTPRC*, *COL1A1*) pass iff `marker_rank >= 3` **or** `cp10k(g, X) <= 0.1 * max_Y cp10k(g, Y)` (at least 10-fold below the top compartment; the rank alone compares ambient/doublet loads among non-expressing compartments). A decisive marker absent from the matrix fails; a should-be-absent marker with zero UMI in every compartment passes. A compartment passes iff all its rules pass; `B cells` and `Mast cells` carry no rule. Per-sample ranks are reported, never decisive | **STOP for the affected compartment.** If Stromal, Myeloids or T cells fail → stop Aims 1–3 for that compartment; its targets are computed and labelled *inconclusive (control failed)* by §7.4.1/§7.4.2/§7.4.3 row 3 and nothing downstream is interpreted. A top-2 (not top-1) decisive result is itself reported in the results text, as is every should-be-absent marker that passed by the 10-fold clause only |
```

### 3.2 §7.0 — replace the whole C7 row, and append to "C7 feasibility"

```
| **C7** | Pseudobulk **chromosome-arm expression deviation** (descriptive, **non-gating**; numeric rule completed 2026-12-19, amendment 2) | Per pseudobulk of compartment X ∈ {Epithelial cells, Myeloids, T cells, Stromal cells} with ≥ 20 cells, in samples with ≥ 200 cells: reference = mean CP10K over the **same compartment's** pseudobulks (≥ 20 cells) in the cohort's normal samples (for epithelium this is the pooled normal-mucosa epithelial reference). Genes: single-arm autosomal genes of the gene→arm table, IG/TR families excluded, reference CP10K ≥ 1. `lr = log2((cp10k + 1)/(ref + 1))`, centred by subtracting the median `lr` over the pseudobulk's retained genes. An arm with ≥ 20 retained genes **deviates** iff `abs(median lr) >= 0.2`. A tumour sample is evaluable iff its epithelial pseudobulk and at least one of the other three are evaluable; it **shows the expected pattern** iff `n_deviating_arms(Epithelial) > max(n_deviating_arms)` over its evaluable Myeloid, T-cell and Stromal pseudobulks. Cohort statement: pattern as expected iff `2 * n_samples_pattern > n_evaluable_tumour_samples`. Rows against the epithelial reference for non-epithelial compartments are a descriptive annex only | Does not stop and changes no verdict; if the cohort statement is not met, it is reported as "no transcriptomic evidence of aneuploidy in the labelled tumour epithelium" and caveats every epithelial statement |
```

Append to the paragraph "**C7 feasibility.**":

```
 Sex chromosomes are excluded because a mixed-sex pooled reference makes X and Y arms deviate by patient sex; genes
 below 1 CP10K in the reference are excluded because they pin the arm median at 0 (amendment 2,
 `qc/stats-audit/plan_amend2_code_checks.log` §7).
```

### 3.3 §7.1 — append to the bullet "Gene-set scoring method, fixed once here"

```
 **Scope of "the samples being compared" (amendment 2).** The z-scores are computed across exactly the pseudobulks
 that enter the comparison the score is used for, each with ≥ 20 cells and from a sample with ≥ 200 cells:
 (a) paired tumour-vs-normal uses (C4, C6, the R3/R9 score HL, the stress covariate) — the case and control
 pseudobulks of the eligible pairs of that contrast; (b) within-sample population comparisons (C3, R2) — every
 eligible pseudobulk of the population and of its comparator/siblings across the samples in which that rule is
 evaluated (C3: every sample with ≥ 200 cells; R2: the matched samples). **Siblings** (C3, R5a) are the other
 `Cell_subtype` labels of the parent compartment **excluding** the excluded labels (`Unknown`, generic
 `Epithelial cells`, `Unspecified Plasma`) and the population's own constituent labels (KUL3 `SPP1+A`, `SPP1+B`),
 with a pseudobulk of ≥ 20 cells in that sample. A sample is C3-evaluable iff the population pseudobulk has
 ≥ 20 cells and at least one sibling qualifies; half 1 uses the maximum and half 2 the median of the qualifying
 siblings. R5a's "support genes elevated" reads this C3 quantity (§7.4.4 b).
```

### 3.4 §7.2 — four insertions

(a) Secondary (independent-sample) row: after "exact CI" insert:

```
 at the smallest attainable level ≥ 0.95 (the maximum attainable where none reaches it), printed in `ci_level_exact`
```

(b) Stress-adjusted bullet: after "does not meet the set rule, or reverses sign," insert:

```
 where "reverses sign" means, for R3 and R9, that the mean of the stress-adjusted unshrunken log2FCs over the set
 genes with non-NA statistics is ≤ 0, and for R5b that the adjusted *SPP1* log2FC is ≤ 0 (amendment 2),
```

(c) "Numeric gate for R11": after "in **≥ 2/3 of the tumours** having both pseudobulks" insert:

```
 ("having both pseudobulks" = both groups ≥ 20 cells, in tumours with ≥ 200 cells; amendment 2)
```

(d) R8 row and R2 row, "Groups and design": replace `~ patient + population` by:

```
`~ sample + population` (the pairing unit is the sample, because both the tumour and the normal sample of each matched patient contribute; amendment 2)
```

### 3.5 §7.4, §7.4.2, §7.5, §11 — insertions

(a) §7.4 preamble, after "**For all four lists, an estimate of exactly 0 has no sign.**":

```
 "Exactly 0" means |estimate| ≤ 1e-8, so that floating-point residue of a model fit cannot acquire a sign.
 `n_used` is the number of non-zero paired differences (the realised n of the signed-rank test); it equals
 inclusion-passing pairs minus zero-in-both pairs except when a pair with non-zero counts has an exactly zero
 difference, which is also dropped by `zero_method="wilcox"` and counted in `n_pairs_zero_diff_nonzero_counts`.
 The count model and the precision-weighted estimate drop zero-in-both pairs only (amendment 2).
```

(b) §7.4.2 row 6: after "(R5b: *SPP1*)" insert:

```
 — R5b's set is {*SPP1*}, so its within-set BH q equals the raw Wald p —
```

(c) §7.5, add two bullets after "**Not testable** = …":

```
- **Expression targets (amendment 2).** The label is computed on the scorecard effect and interval: R3/R9 — gene-set
  score HL with exact Walsh interval (z units standardised within each cohort, so interval overlap is a heuristic
  and is reported as such); R5b — *SPP1* log2FC with its Wald 95 % interval, named in `effect_measure`. It requires
  all 5 core (all 6 border) complete pairs; otherwise *not testable*.
- **R12** reports "k of 3" = the number of R1, R4, R7 whose primary-contrast label is *directionally consistent*,
  with the three labels listed; it has no label of its own.
```

(d) §11 task 10, after "must return the **Mantel–Haenszel fallback** with a positive sign and no crash.":

```
 Implemented as the unit tests `test_count_model_falls_back_to_mantel_haenszel_when_all_normals_are_zero` and
 `test_count_model_drops_zero_in_both_pairs`, recorded as trap `count_model` in the trap-status file and required
 by `config: tests.required_connected_traps`. The gate also requires the whole `make test` run to have exit status
 0 and the status file's code hash to match the current code (amendment 2).
```

### 3.6 `config/config.yaml` — keys to add or replace

Under `controls:` (add after `C2_marker_rank_max_lenient`):

```yaml
  C2_markers:                                  # plan §7.0 C2, amendment 2; docs/domain-brief.md compartment table
    decisive:
      "T cells": CD3D
      "Myeloids": LYZ
      "Stromal cells": COL1A1
      "Epithelial cells": EPCAM
    should_be_absent:
      "T cells": [LYZ, EPCAM, MS4A1]
      "Myeloids": [CD3D, EPCAM, MS4A1]
      "Stromal cells": [EPCAM, PTPRC]
      "Epithelial cells": [PTPRC, COL1A1]
  C2_rank_strict_compartments: ["T cells", "Myeloids"]          # marker_rank == 1
  C2_lenient_swap_partner: {"Stromal cells": "Epithelial cells", "Epithelial cells": "Stromal cells"}   # rank 2 only behind the partner
  C2_aggregation: cohort_pooled_cell_type_pseudobulk            # all cells of the compartment, all samples of the cohort
  C2_rank_definition: "1 + number of compartments with strictly higher pooled CP10K"
  C2_should_be_absent_rank_min: 3
  C2_should_be_absent_max_fraction_of_top: 0.1                  # OR cp10k <= 0.1 * top compartment (>= 10-fold below)
  C2_absent_decisive_marker: fail
  C2_should_be_absent_all_zero: pass
  C2_per_sample_ranks: descriptive_only
```

Under `controls:` (add after `C7_gating`):

```yaml
  C7_reference: same_compartment_pooled_normal     # epithelium: = pooled normal-mucosa epithelial reference; epithelial-reference rows for other compartments = descriptive annex
  C7_compartments: ["Epithelial cells", "Myeloids", "T cells", "Stromal cells"]
  C7_min_cells_per_pseudobulk: 20
  C7_chromosomes: autosomes_only
  C7_exclude_gene_families: [IG, TR]
  C7_min_reference_cp10k: 1.0
  C7_log_ratio: "log2((cp10k + 1) / (ref + 1)), centred by the pseudobulk median over retained genes"
  C7_min_genes_per_arm: 20
  C7_arm_deviation_abs_log2: 0.2
  C7_sample_pattern_rule: "n_dev(Epithelial) > max n_dev over evaluable Myeloids, T cells, Stromal cells of the same tumour sample"
  C7_cohort_rule: "2 * n_samples_pattern > n_evaluable_tumour_samples"
```

Under `scoring:` (add):

```yaml
  z_scope: eligible_pseudobulks_entering_the_comparison   # >= 20 cells, sample >= 200 cells (amendment 2; plan §7.1)
  sibling_set: "other Cell_subtype labels of the parent, minus excluded labels and the population's own labels, pseudobulk >= 20 cells in that sample"
```

Under `stats:` (add):

```yaml
  zero_tolerance_abs: 1.0e-8                 # |estimate| <= this has no sign (all four lists; amendment 2)
  n_used_definition: nonzero_paired_differences   # realised signed-rank n; count model and weighted estimate drop zero-in-both only
  unpaired_interval_level_rule: "exact Moses interval at the smallest attainable level >= 0.95; maximum attainable where none reaches it"
```

Under `stats.R11_gate:` (add):

```yaml
    both_pseudobulks_min_cells: 20           # "tumours having both pseudobulks" (amendment 2)
    tumour_min_cells: 200
```

Under `de:` (add):

```yaml
  paired_population_block: sample            # R8 and the R2 annex: ~ sample + population (amendment 2)
  stress_reverses_sign_R3_R9: "mean of adjusted unshrunken log2FC over non-NA set genes <= 0"
  R5b_set: [SPP1]                            # within-set BH of one gene = raw Wald p (§7.4.2 row 6)
```

Under `de.designs:`, replace `paired_population: "~ patient + population"` by:

```yaml
    paired_population: "~ sample + population"   # amendment 2: the pairing unit of R8 / R2 annex is the sample
```

Under `tests:`, replace `required_connected_traps` and add:

```yaml
  required_connected_traps: [proportions, de, de_from_cells, count_model]   # count_model = the two test_stats.py count-model tests (amendment 2)
  trap_status_file: results/logs/trap_status.tsv   # untracked; written by tests/conftest.py
  trap_gate_requires: [all_required_PASSED, pytest_exitstatus_0, code_sha256_matches]
  trap_gate_hashed_files: ["analysis/lib/*.py", "tests/*.py", "tests/trap_targets.toml", "tools/make_trap_data.py", "config/config.yaml"]
```

New top-level section:

```yaml
reporting:                                   # plan §10 scorecard column; labels from docs/reproduction-targets.md
  confidence_from_targets_doc: {R1: medium, R2: medium, R3: low-medium, R4: medium, R5a: medium-high, R5b: medium,
                                R6: low, R7: medium, R8: medium-high, R9: low, R10: low, R11: low-medium, R12: low}
  kul3_consistency_requires_all_pairs: {core: 5, border: 6}   # composition and expression targets (§6, §7.5)
  R12_summary: "k of 3 of R1/R4/R7 directionally consistent (primary contrast); no own label"
```

The duplicated keys must then be deleted from `config/aim-1.yaml` / `config/aim-2.yaml`, and the code must read
the frozen keys (defect M-1).

### 3.7 §14 decision-log row

```
| 2026-12-19 (amend-2, pre-outcome) | **Aims 1–2 implementation gaps closed before any target outcome, subtype count or expression value was read** (`docs/stats-audit/plan-amendment-2.md`): C2 gene lists frozen from the domain brief; should-be-absent markers pass by rank ≥ 3 OR ≥ 10-fold below the top compartment; Stromal/Epithelial swap restricted to each other; C7 given a numeric rule (same-compartment normal reference, autosomes, genes ≥ 1 CP10K, ≥ 20 genes/arm, \|median\| ≥ 0.2, per-sample majority); z-scope and sibling sets limited to eligible (≥ 20-cell, non-excluded-label) pseudobulks; "reverses sign" = mean adjusted log2FC ≤ 0 (R3/R9); R11 gate pseudobulks ≥ 20 cells; R8/R2-annex block = sample; R5b down = SPP1 raw p; zero tolerance 1e-8; n_used = non-zero differences; KUL3 expression labels need all pairs; R12 = k of 3; count-model trap gates verdicts. D2, D5–D8, D10, D11 accepted as implemented | The frozen plan was silent or not literally implementable at these points; the literal C2 rank rule failed correctly labelled T cells in ~96 % of synthetic runs and the literal C7 implementation could not detect arm gains; every choice is fixed before outcomes, so none is outcome-dependent | biostatistician (proposed), orchestrator (applied) |
```

### 3.8 `docs/study-plan-changelog.md`

Append a section "Amendment 2 (2026-12-19, pre-outcome)" with one row per CHANGE above: D1, D3/D13, D4, D9, D12,
D14–D18, plus the five keys. Use the "Decision" and "Reason" cells of §1 verbatim, and add a "Declined" row: R5a
pooled DE annex (D8 alternative); KUL3 C6 as a gate (D6 alternative); demoting C2 should-be-absent to a flag.
Then commit and tag `g1-plan-amend-2`, after the PI has been told (as for amendment 1).

## 4. Code review: defects to fix before the first run

None of these is Critical as the code stands, because nothing has been run. Each Major item would, if run,
either change a verdict against the frozen rule or let a gate pass that should not. I did not edit any code.

### Major

| # | File : function | What is wrong | Fix required |
|---|---|---|---|
| M-1 | `controls_bio.c2_marker_sanity`; `config/aim-*.yaml` | (a) Lenient rank ≤ 2 is accepted behind **any** compartment. The frozen rule allows the swap with each other only (log §6: Stromal *COL1A1* behind Myeloids passes). (b) The should-be-absent rule is rank-only (D1). (c) Ties at 0 give rank 2 → fail. (d) The C2 lists live in the aim configs | Implement §3.1 from `config: controls.C2_*`. Rank = 1 + #strictly higher; swap partner check; OR-10-fold clause; absent decisive marker → fail; all-zero should-be-absent → pass. Add a unit test with the log §6 fixture: COL1A1 behind Myeloids → fail; MS4A1 33-fold below B at rank 2 → pass; zero ties → pass |
| M-2 | `analysis/18_aim1_scorecard.py` : family-p loop (composition) | A composition target with `n_used < 7` enters BH with its computed `p_exact`. Plan §6 says "< 7 → … without a test", and §7.3 says untested targets enter with p = 1. Log §3: with R4 at n_used = 6 (p = 0.03125), R1's q drops from 0.0533 to 0.0457 and crosses 0.05 | `fam_p[t] = untested_p` when `n_pairs_used < inclusion.usable_pairs_reported_min_smc` (7). Keep `p_exact` out of the scorecard for those rows (NA, note "not a test"). Add a unit test |
| M-3 | `analysis/18_aim1_scorecard.py` : `read_status` and the verdict calls; `28_aim2_scorecard.py` | Fail-open defaults: `c2.get(parent, True)`, `c3.get("SPP1+", True)`, `c5.get(…, True)`. `c6 = all(...)` is True when no C6 row exists. A missing `c8_summary.tsv` or `c8_pass` column counts as PASS | Fail closed. A missing required control row or file (C2 for each target compartment, C3 for the three populations, C5 for every target population, C6 in SMC, C8) → exit non-zero before any verdict. Only a C5 lookup for a compartment-level target (R3, R5b) may be "not applicable" by an explicit list |
| M-4 | `controls_bio.c3_ambient_annex` / `_population_group_ids`; `annotation.gene_highest_in_population` | Siblings include `Unknown` (and KUL3 excluded labels) and pseudobulks with fewer than 20 cells, both in the sibling max/median and in the z-scope. This inflates the sibling maximum (C3 too lenient) and makes the R5a "highest" comparison include `Unknown` | Implement §3.3: drop excluded labels; siblings ≥ 20 cells in that sample; z over eligible pseudobulks in samples ≥ 200 cells; evaluable iff ≥ 1 qualifying sibling |
| M-5 | `controls_bio.c6_colonocyte` (STOP gate); `c4_stress_flag`; `annotation.within_sample_score_support` (R2) | z-scores are taken over **all** compartment pseudobulks of the cohort (C6/C4: including tumour-only samples and < 20-cell groups; R2: all samples), not over "the samples being compared" (§7.1). For a 7-gene score, the per-gene SD weights can flip a pair's sign | C6/C4: z over the case and control pseudobulks of the eligible pairs only. R2: z over the matched samples' eligible population and comparator pseudobulks (§3.3) |
| M-6 | `aim.check_trap_gate`; `tests/conftest.py`; git | (a) `pytest_exitstatus` is ignored. Log §5: a PASSED file from a failed run with a 2020 timestamp is accepted. (b) Staleness is judged by mtime against `analysis/lib/*.py` only. (c) `results/logs/trap_status.tsv` is **tracked in git**, so after a clone or checkout its mtime is the checkout time and a committed PASSED can satisfy the gate without `make test`. (d) The count-model trap is not gated (D12) | conftest writes `code_sha256` over `config: tests.trap_gate_hashed_files` and a `count_model` row (mapping the two count-model tests). The gate requires all of `required_connected_traps` PASSED, `pytest_exitstatus == 0` and a matching hash. `git rm --cached results/logs/trap_status.tsv` and add it to `.gitignore` |
| M-7 | `controls_bio.c7_arm_deviation` | Every gene enters (median pinned at ≈ 0, log §7); sex chromosomes are included; groups of any size; the reference averages all normal groups regardless of cells; the summary compares means across compartments, not per sample | Implement §3.2 from `config: controls.C7_*` |
| M-8 | `run_correlation.fap_gate` | "Having both pseudobulks" counts groups of any size | Require both groups ≥ `R11_gate.both_pseudobulks_min_cells` (D14); list excluded tumours |
| M-9 | `run_expression.run_expression` (R5b) | `half_set_down` for R5b uses `q_within_set` from BH over the 4-gene `SPP1_TAM_CORE`. The plan's R5b set is {*SPP1*} (D16) | R5b down iff *SPP1* log2FC < 0 and raw Wald p < 0.05 |

### Minor

| # | File : function | What is wrong | Fix required |
|---|---|---|---|
| m-1 | `run_expression` (R3/R9 stress) | "Reverses sign" uses the sum of signs, which is vacuous (D9) | Mean adjusted log2FC over non-NA set genes > 0 required (`de.stress_reverses_sign_R3_R9`) |
| m-2 | `run_expression` | If the stress score series is empty, `stress_scores=None` silently fits the **main** design as the "stress-adjusted" model, which can then meet the rule | Empty or missing stress score → stress-adjusted rule not met (plan C10), note written |
| m-3 | `28_aim2_scorecard.py` (expression rows) | `thresholds_met = n_complete_pairs >= 2` | `>= need` (5 core / 6 border), as for composition (D10) |
| m-4 | `28_aim2_scorecard.py` (R12) | Invented sign-only label | D18: "k of 3 directionally consistent", labels listed |
| m-5 | `verdicts.sign_of` | No tolerance: a GLM estimate of −2.2e-16 on symmetric data gets sign −1 (log §1) | `abs(v) <= stats.zero_tolerance_abs` → 0 |
| m-6 | `stats.count_model`, `precision_weighted_estimate` | Mask `diff != 0` also drops non-zero-count exact ties (log §2: β 0.772 vs 0.715) | Drop `zero_both` only (D17). Add column `n_pairs_zero_diff_nonzero_counts` |
| m-7 | `annotation.population_contrast_de` | Block = patient (D15) | `~ sample + population` from `de.designs.paired_population` |
| m-8 | `18_aim1_scorecard.py` (correlation family p) | A NaN `p_perm` (n < 4) enters BH as NaN, so the target gets no q | Non-finite p → 1 |
| m-9 | `18_aim1_scorecard.py` (sanity rows) | `label_present=True, comparator_present=True` hard-coded | Derive from the sanity summary (population/comparator groups present) |
| m-10 | `stats.walsh_interval` with ties | The exact level uses the untied pmf when \|Δ\| ties exist (p uses the permutation fallback) | Report `ties_in_abs_diff` beside `ci_level_exact`, and state that the level is nominal under ties. No rule change |
| m-11 | `config/aim-*.yaml` | Keys now frozen (C2, C7, trap file, confidence, unpaired level) are duplicated | Delete from the aim configs; read the frozen keys |

**Required before the first real run.** Fix M-1 to M-9 and m-1 to m-9, each with a unit test (the log fixtures
can be reused). Rerun `make test` and get exit 0 with the new `count_model` trap PASSED. Then a short re-check by
me ("Changes confirmed" line appended here).

## 5. Verified OK (do not redo)

- §7.4.1 precedence: row 5 "fails to agree" treats 0, NaN, an infinite MH estimate in the opposite direction, and
  an MH estimate of exactly 0 correctly. *Transform-sensitive* wins on double disagreement. Row 5 also covers the
  row-6(b) branch. The required cases (10, 0.02, 0.08, (0.1, 1.3)) → *nominal only*, and 10 pairs with 2
  zero-in-both → n_used = 8 → `7.4.1-2` (log §1–2; `tests/test_verdicts.py`).
- `n_used`, `p_min_attainable`, `ci_level_exact` and the 9/10 bar all come from the realised n after zero-dropping.
  HL and the Walsh interval use the same retained set.
- Config/code precedence check runs before any verdict. BH uses fixed m = 8. Simes uses k = full set size. NA set
  genes enter with p = 1 and block the margin clause.
- Expression family p: fewer than 7 complete pairs or a non-finite p → 1. R11 gate failure → 1. R10/R11 at
  n_used < 20 → computed p. All as §7.3 says.
- PyDESeq2 options as frozen (`refit_cooks`, `cooks_filter`, independent filtering off; unshrunken log2FC).
  Samples are matched by ID. The low-count filter is applied on the model's own columns and parsed from config.
- Trap CLIs call the analysis functions themselves (`composition_counts`, `run_deseq2`). All four traps PASSED in
  my run.
- Duplicate group-id loader (§2.7). The R11 gate integer rule `3*n_pass >= 2*n_both` and the FAP-detection
  fallback are as frozen, apart from D14.
- `confidence_from_targets_doc` values match `docs/reproduction-targets.md`.

## 6. Questions for the PI

1. **C2 should-be-absent completion (D1).** Do you accept "rank ≥ 3 **or** ≥ 10-fold below the top compartment"
   as completing the frozen rule? The alternative is to demote the should-be-absent half to a reported flag, which
   departs further from the frozen wording. Keeping the literal rule would very likely stop the T-cell compartment
   (R7, R8, R9, R10) because of ambient RNA alone.
2. **R8 blocking (D15).** Accept `~ sample + population` for R8 and the R2 annex? It affects only an
   annotation-sanity label.
3. **Blinding record.** Has anyone opened `results/tables/stromal_subtype_top_markers_*.tsv` (data step, §11
   task 5)? If so, please record it in the notebook. It can reveal *FAP* and contractile-gene patterns relevant to
   R2 and the R11 gate. No decision here depends on it.

## Re-check — 2026-12-19 (after `g1-plan-amend-2` and the code-fix commit `823b9d8`)

Scope: `git diff g1-plan-amend-1 g1-plan-amend-2 -- docs/study-plan.md config/config.yaml`; `git show HEAD` for
`analysis/lib/{controls_bio,scorecard,aim,annotation,run_expression,run_correlation,stats,verdicts}.py`,
`analysis/18_aim1_scorecard.py`, `analysis/28_aim2_scorecard.py`, `config/aim-*.yaml`, `tests/conftest.py`,
`tests/test_amendment2.py`, `.gitignore`. Same blinding as before. No script 10–29 was run, and I opened no
results table, pseudobulk or object. Blinding record (Question 3): the orchestrator reports that no team member has
opened `stromal_subtype_top_markers_*.tsv`, and this is recorded in the notebook.

**1. Applied text.**
- The plan and config diff matches §3.1–§3.7 verbatim: the C2 row, the C7 row and feasibility sentence, the
  §7.1 scope/sibling paragraph, §7.2 (a)–(d), §7.4 preamble, §7.4.2 row 6, the §7.5 bullets, §11 task 10, the
  §14 row, and every YAML key of §3.6, including `designs.paired_population: "~ sample + population"` and
  `tests.required_connected_traps` with `count_model`.
- One cosmetic leftover is my own omission, not an application error. The R5a row of §7.2 still reads
  "paired `~ patient + population`". R5a fits no DE model (D8), so no code depends on it. Fix it with the next plan
  edit; no amendment is needed.

**2. Defects.** Each was checked by reading the code and the corresponding test in `tests/test_amendment2.py`.

| Defect | Status |
|---|---|
| M-1 | `c2_evaluate`: rank = 1 + number strictly higher; swap only behind the partner; OR-10-fold clause; absent decisive marker fails; all-zero should-be-absent marker passes. All rule constants are read from the frozen `controls.C2_*` keys |
| M-2 | `scorecard.family_p_composition`: n_used < 7, not testable, or non-finite p gives p = 1, and `p_exact` is withheld. The log §3 case is a test (R1 q stays 0.0533) |
| M-3 | `ControlState` fails closed on missing C2/C3/C5/C6/C8. A C5 lookup is not applicable only for the explicit list R3/R5b |
| M-4 | `sibling_groups`: excluded labels, the population's own labels, and groups < 20 cells or in samples < 200 cells are dropped. It is used by C3 and by R5a's "highest" comparison |
| M-5 | `eligible_pairs_for` gives the C4/C6 z-scope; `score_scope_ids` gives the R2 z-scope |
| M-6 | The gate requires every required trap PASSED, `pytest_exitstatus == 0` and a matching `code_sha256`. The status file is untracked and gitignored, and `count_model` is mapped in conftest. My pytest run wrote a status file that the gate accepts |
| M-7 | `c7_arm_calls` / `c7_arm_deviation`: autosomes only, IG/TR excluded, reference CP10K ≥ 1, pseudobulks ≥ 20 cells in eligible samples, same-compartment reference, per-sample pattern with strict-majority cohort rule |
| M-8 | `r11_gate_eligibility`: tumour ≥ 200 cells and both pseudobulks ≥ 20 cells; excluded tumours are listed |
| M-9 | `r5b_outcome`: "down" iff log2FC < 0 and raw Wald p < 0.05, on `de.R5b_set` |
| m-1 | `stress_rule_met_r3_r9` |
| m-2 | `stress_model_inputs_ok`: the main design is never substituted |
| m-3 | `kul3_thresholds_met` |
| m-4 | `r12_summary` |
| m-5 | `sign_of` uses tolerance 1e-8. Re-run: the symmetric GLM gives −2.2e-16, and `sign_of` now returns 0 |
| m-6 | `PairedDifferences.informative`; new column `n_pairs_zero_diff_nonzero_counts` |
| m-7 | `population_design_metadata` (`~ sample + population`) |
| m-8 | `family_p_correlation` |
| m-9 | `presence_flags` |
| m-10 | `ci_level_note` |
| m-11 | The aim configs hold only cohort, contrast, C6 compartment, C7 enabled, GEE cap, cpus and output paths |

Test run: `python -m pytest -q tests` (project interpreter) gives 135 passed, 1 skipped (`test_baseline`: no
baseline locked). The trap status shows `count_model`, `de`, `de_from_cells`, `proportions` and `roundtrip` all
PASSED with exit 0. `check_trap_gate(load_cfg(1))` accepts the file.

**3. Analyst's open reading on C7 (non-gating): ACCEPTED.** A pseudobulk with no arm reaching ≥ 20 retained genes
has no measurement, so it is not evaluable (`n_dev` = none, not 0). Counting it as 0 would systematically favour
"epithelium > others" whenever an immune pseudobulk is shallow. With this reading such a sample drops out of the
evaluable count, which is the conservative direction. A tumour sample whose epithelial pseudobulk has no
qualifying arm is likewise not evaluable. If no tumour sample is evaluable, C7 is reported as "not evaluable", not
as "no evidence of aneuploidy". `analysis/11` branches on `c7_available`. This changes no verdict and needs no
amendment; it is a reading of "an arm with ≥ 20 retained genes".

Changes confirmed: 2026-12-19 — CODE: READY TO RUN
