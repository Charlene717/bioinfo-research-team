# crc-lee2020 — worked example report

*繁體中文版本：[REPORT.zh-TW.md](REPORT.zh-TW.md)*

## 1. What this example is

`crc-lee2020` is a public worked example of a multi-agent bioinformatics research team (roles: orchestrator, study designer, data engineer, lead analyst, biostatistician, domain expert, figure designer, PI). It re-analyses a published colorectal-cancer single-cell study — Lee et al. 2020, *Nature Genetics* ([PubMed 32451460](https://pubmed.ncbi.nlm.nih.gov/32451460/); [doi:10.1038/s41588-020-0636-z](https://doi.org/10.1038/s41588-020-0636-z)) [lee2020lineage] — from the authors' own cell annotations in two public GEO series, at patient level rather than cell level. Twelve abstract-level reproduction targets (R1–R12) and eight controls (C1–C8) were frozen in a pre-registered plan before any expression value was read. The point of the example is not the biology, which is largely already published; it is what a pre-registered, audited pipeline does when its own rules fire against it.

> ### RESULT (pre-registered)
> **STOPPED at positive control C6 — no verdict issued.**
> C6 asks whether terminal-colonocyte differentiation markers are lower in tumour epithelium than in matched normal epithelium. **All 8 usable matched pairs went in the expected direction** (exact one-sided sign-test p = 0.0039; 6–7 of the 7 marker genes down per pair). The frozen rule nevertheless required **at least 9 usable pairs**, and only 8 were usable: two of the ten declared pairs fell below the 20-cell pseudobulk minimum (SMC05-T, 13 epithelial cells; SMC08-N, 18). The control therefore failed on *usability*, not on *direction*, and the plan's STOP fired for all of Aims 1–3. [Source: `results/tables/c6_summary_SMC.tsv`]
> **The bar was miscalibrated by the team's own auditor**: it set a minimum *pair count* where it should have set a minimum *strength of evidence* (the frozen 8-of-10 bar corresponds to one-sided p = 0.055, about 14 times weaker than what was observed). The auditor recorded this as their own round-2 error.
> **Everything else in this report is either a post-data deviation analysis under plan amendment 3 (label `-A3`), chosen by the PI after the stop, or explicitly exploratory.** No number below is a pre-registered reproduction, and no count of "reproduced" targets replaces the pre-registered "not issued".

## 2. Design in brief

Data: GEO **GSE132465** (SMC, Korea — 23 patients, 33 samples, 63,689 cells, 10 matched tumour/normal pairs) and **GSE144735** (KUL3, Belgium — 6 patients, 18 samples, 27,414 cells, core/border/normal each). Raw UMI counts plus the authors' `Cell_type` / `Cell_subtype` annotations; no controlled-access data, no re-annotation (the PI fixed author labels as primary). Unit of inference: **the patient** — one value per patient and class, never a cell [squair2021pseudobulk; zimmerman2021pseudorep]. Fractions are within the parent compartment (myofibroblasts ÷ stromal cells; `SPP1+` ÷ myeloid cells; regulatory T cells ÷ T cells) and are fractions of *recovered* cells, not densities [buttner2021sccoda].

Frozen at gate G1 (tag `g1-plan-approved`) after three audit rounds and a domain review: the estimand (Hodges–Lehmann pseudomedian of paired logit differences with an exact Walsh-average interval), the exact paired Wilcoxon signed-rank test as the single primary test with a co-primary binomial count model, all gene sets, all controls with one numeric pass rule each, the four ordered verdict lists, the multiple-testing families (m = 8 confirmatory; annotation-sanity rows separate), the usable-pair bar (9 of 10), inclusion thresholds, and the rule that the second cohort is a **consistency check with no test and no verdict**.

| Amendment | Date / tag | What changed | Timing | Decided by |
|---|---|---|---|---|
| 1 | 2026-12-19 · `g1-plan-amend-1` | Numeric detection rule for pair-identity control C8 (sex-gene CP10K floors plus a 10-fold dominance factor); the 20-cell composition minimum counts *usable* parent cells | Post-data, control only — after sex-gene counts and compartment totals, before any target outcome | Biostatistician proposed; orchestrator applied; PI informed |
| 2 | 2026-12-19 · `g1-plan-amend-2` | 18 implementation gaps closed: C2 marker lists and a robust should-be-absent rule, a numeric C7 rule, z-score scope and sibling sets, R11 gate eligibility, zero tolerance, trap-gate hardening, and more | Pre-outcome — before any analysis script ran on real data | Biostatistician proposed; orchestrator applied; PI informed |
| 3 | 2026-12-19 · `g1-plan-amend-3` | After C6 fired: the pre-registered result stays "stopped at C6"; a separately labelled deviation analysis is permitted under an *evidential* bar (n_used ≥ 8, n_down ≥ ⌈0.8 n_used⌉, one-sided sign p ≤ 0.0547) | **Post-data**, after C6 and after partial R1 numerators had been seen | **PI** chose "stop as the formal result + deviation analysis"; biostatistician wrote the rule |

## 3. Controls

![Design and controls](figures/output/fig1_design_and_controls.png)

Figure 1. Study flow and gating controls: the frozen rule stopped at C6, and the work continued only as a labelled deviation analysis (A3). Panels: study flow and unit of replication (A); the C6 colonocyte score per usable pair (B); C2 marker ranks with the three 10-fold-clause passes hatched (C); C4 stress-score differences per compartment (D); C7 arm-deviation pattern and the C3 myofibroblast failure (E).

**Passed.** C1, label-join integrity: 100 % one-to-one barcode match in both cohorts. C8, pair identity: 0 of 22 declared pairs discordant under the amendment-1 rule. Honest note: the superseded 1-UMI default had flagged 7 of 22, every one from 1–39 stray UMIs among millions; the amended rule's pass does not depend on its parameter values (0 discordant across a 240-combination grid), but same-sex mis-pairings are invisible to any sex-gene check. C2, compartment marker sanity: all six compartments pass — but **three should-be-absent markers passed only by the amendment-2 10-fold clause**, not by rank (T cells *MS4A1* 0.024 vs 0.727 CP10K in B cells; myeloid *CD3D* 0.21 vs 12.8; myeloid *EPCAM* 0.31 vs 13.9). Under the literal pre-amendment rule the T-cell and myeloid compartments would have failed on ambient RNA alone; that myeloid libraries demonstrably carry epithelial transcripts is the artefact channel that matters later for *SPP1*.

**Failed or flagged.** C3, ambient/purity annex: `Myofibroblasts` fails in 1 of 8 evaluable samples (`SPP1+` and regulatory T cells pass in 21 and 26) — in the failing sample the only qualifying comparator was `Pericytes`, which shares *ACTA2*/*TAGLN*/*MYL9* with myofibroblasts by construction, so the comparison says almost nothing about whether the label is ambient-dominated. The frozen consequence stands as a caveat on R1, R10 and R11; it is not evidence against the label. C4, dissociation stress (non-gating flag): flagged in Epithelial, Stromal, T cells and ALL, and the **direction is the reassuring one** — the stress score is *lower* in tumour (−0.62, −1.04 with 9 of 9 pairs one sign, −0.48, −0.64), so the flag cannot manufacture a tumour-high result; no equivalence of tissue handling is claimed. C5: `Anti-inflammatory` does not exist in SMC, as pre-declared, so R6 is not testable there. C7 (non-gating pseudobulk surrogate for aneuploidy): expected pattern in 17 of 22 evaluable tumours. Finally, one descriptive control went the other way: tip-like endothelial cells as a fraction of endothelium were **lower** in tumour (HL −1.40 logit, 6 of 6 usable pairs). The domain expert reads this as label semantics rather than a pipeline error — the label is 58–92 % of the endothelium of histologically normal mucosa, which no sprouting tip state can be — so it is stated as a negative result about the control's premise, **not** as evidence that tip-like endothelial cells are depleted in colorectal tumours. [Sources: `c1_*`, `c8_pair_identity.tsv`, `c2_marker_sanity_SMC.tsv`, `c3_summary_SMC.tsv`, `c4_summary_SMC.tsv`, `c5_patient_coverage_SMC.tsv`, `c7_summary_SMC.tsv`, `descriptive_positive_controls_SMC.tsv`]

## 4. Deviation analysis (A3): Aims 1 and 2

![SMC composition](figures/output/fig2_composition_smc.png)

Figure 2. Cell-type fractions in SMC for R1, R4 and R7 (post-data deviation analysis, A3), with the post-hoc transcript-restricted R4 annex in panel D, labelled "post hoc, nominal, changes no verdict".

| Target | Claim tested (abstract-level) | Estimate [interval] | n | Pre-registered verdict | Label | What may be said |
|---|---|---|---|---|---|---|
| R1 | Myofibroblast fraction of stromal cells higher in tumour | HL 5.07 logit [4.02, 5.99] at 0.961; q = 0.00625 | 9 pairs | not issued | A3: reproduced (deviation analysis, A3) | Direction only; the tumour stromal compartment is dominated by a state essentially absent from matched normal mucosa (0–4 such cells per normal sample) |
| R4 | `SPP1+` fraction of myeloid cells higher in tumour | HL 0.42 [−0.23, 1.37]; q = 0.38 | 8 pairs | not issued | A3: inconclusive (underpowered by design) | Uninformative, not negative |
| R7 | Regulatory T-cell fraction of T cells higher in tumour | HL 2.47 [1.78, 3.28] at 0.951; q = 0.0039 | 10 pairs | not issued | A3: reproduced (deviation analysis, A3) | Higher in all ten pairs |
| R3 | CAF-activation genes up in tumour stroma | score HL 1.55 [1.12, 1.97]; 9 of 9 pairs, exact p = 0.0039 | 9 pairs | not issued | A3: reproduced (deviation analysis, A3) | All five pre-specified genes up; normal fibroblast programme reciprocally down |
| R5b | *SPP1* up in tumour myeloid cells | direction only (zero baseline) | 9 pairs | not issued | A3: reproduced (deviation analysis, A3) | "Detected in tumour, undetected in normal"; **no fold change may be quoted** |
| R9 | Checkpoint genes up in tumour CD8+ T cells | score HL 1.32 [0.85, 1.87]; 10 of 10, exact p = 0.00195 | 10 pairs | not issued | A3: reproduced (deviation analysis, A3) | Direction; not "more exhausted per cell" |
| R10 | Myofibroblast and Treg fractions co-vary across tumours | ρ 0.575 (bootstrap 0.061–0.883); q = 0.0164 | 19 of 23 tumours | not issued | A3: inconclusive (underpowered by design) | Neither support nor evidence against; one tumour short of the pre-set 20 |
| R11 | `SPP1+` and myofibroblast fractions co-vary | ρ 0.317 [−0.155, 0.689]; q = 0.207 | 19 of 23 tumours | not issued | A3: inconclusive (underpowered by design) | As R10; the *FAP* gate was evaluable in only 6 of 23 tumours |
| R2 / R5a / R8 | Label-sanity checks | 4 of 10 pairs (5 tumours evaluable) / 7 of 10 (9 evaluable) / 6 of 6 genes up | — | not issued | A3: label-unclear / label-unclear / label-consistent | Evaluability outcomes, not evidence about the paper |

[Sources: `deviation_A3_scorecard.tsv`, `aim1_composition_estimates.tsv`, `aim1_expression_targets.tsv`, `aim1_expression_per_gene.tsv`, `aim1_correlation_targets.tsv`, `aim1_annotation_sanity_summary.tsv`, `aim1_r11_fap_gate.tsv`. `results/tables/reproduction_scorecard.tsv`, the plan's named deliverable, carries only "not issued (C6 STOP)" in all 30 rows.]

**R1 — direction yes, magnitude no.** Nine of nine included pairs are positive (3.35–6.90 logit). But the matched normals hold 0–4 myofibroblasts against 25–730 stromal cells, zero in four of nine, while tumours hold 12–120; the magnitude is set by the +0.5 continuity correction and by a label nearly absent from one arm. Because the labels were derived by clustering tumour and normal cells together in these same data, any condition-associated label produces a composition contrast by construction (annotation circularity). The reportable sentence is the one in the table; the word "expansion" and any fold change are unavailable, and no claim is made about cell numbers per unit tissue.

**R4 — uninformative, not negative.** The paired difference is near zero with an interval spanning zero, on 8 usable pairs. The domain review identified why: the normal samples do carry cells labelled `SPP1+` (35, 28, 30, 19, 17, 10, 8, 7, 2, 0), yet in those pseudobulks *SPP1* log1p-CP10K is 0.00 in seven of ten — the normal-arm label is a misassignment of resident macrophages to the nearest tumour-derived centroid. A clearly **post hoc** re-tabulation restricted to `SPP1+` cells carrying at least one *SPP1* UMI gives HL 2.71 [2.17, 3.28], 10 of 10 pairs (nominal p = 0.00195), reported *beside* the primary row and never instead of it [`aim1_posthoc_r4_restricted.tsv`]. R4 must not be written as "SPP1+ macrophages are not enriched in tumour".

**R5b — direction only.** *SPP1* has 0 UMI in 6 of 9 normal myeloid pseudobulks and at most 9 in any. The direction holds in 9 of 9 pairs, under leave-one-out, under stress adjustment, and in a post-hoc pseudobulk with the `SPP1+` labels removed; *TREM2*/*APOE*/*APOC1* rise with it while pan-macrophage *C1QA/B/C* stay flat, which argues against ambient epithelial carry-over as the dominant cause. No fold change is quoted anywhere.

**R3, R7, R9.** R3 is the best-supported row: all five frozen CAF-activation genes up, the normal lamina-propria programme reciprocally down, only *POSTN* losing clear separation from zero under stress adjustment. R7 is the cleanest composition row: higher in all ten pairs, normal 1.6–4.2 % and tumour 4.4–81 % of T cells, leave-one-out 2.27–2.60. R9 (CD8-restricted) is directionally textbook, but the available decomposition attributes a large share of the all-T *CTLA4* and *TIGIT* change to composition rather than per-cell change, and the within-CD8 version is not computable because `CD8+ T cells` is the finest author label; "individually more exhausted" stays a hypothesis. **R10 and R11** both sit at 19 usable tumours against a pre-set minimum of 20 (four dropped for fewer than 20 usable stromal cells, an outcome-independent rule fixed before the data), which the plan pre-declares inconclusive by design *irrespective of p*: R10's q = 0.0164 is neither support nor evidence against, and at n = 19 a two-sided p < 0.05 would need |ρ| ≥ 0.46.

**Model-based p values.** The expression family p values (Simes/Wald: 1.45 × 10⁻³⁴ for R3, 4.15 × 10⁻³² for R5b, 2.96 × 10⁻²⁴ for R9) are the pre-specified statistics, but they reflect the negative-binomial dispersion model, not patient-level evidence at that order of magnitude; the R3 value is driven by *CTHRC1* alone and the R9 value by *CTLA4* alone. The distribution-free floor from these patients is **0.0039 at 9 pairs and 0.00195 at 10**, and those are the numbers used here.

**KUL3 — consistency check, not replication, and no tests.** The same frozen statements were applied to core-versus-normal (5 eligible pairs) and border-versus-normal (6), never pooled, with no significance criterion and no q column. Directionally consistent with the discovery cohort: R1 core (3.70 [3.18, 6.78]) and border (4.20 [2.06, 6.34]), R3 core (1.51) and border (1.57) — four rows. Not testable: R4, R7, R5b and R9 in both contrasts, because fewer than all eligible pairs survived the inclusion rule (4 core pairs for R4 and R7, 2 for R9 core). "Not testable" is an inclusion outcome, not a null: R4 core estimates 4.09 [2.38, 5.53], the large positive effect the discovery cohort's label noise hides. R12 counts 1 of 3 sign agreements. A discordance between cohorts could never be attributed to biology: cohort is confounded with country, centre, handling and batch at once. [Sources: `scorecard_KUL3.tsv`, `aim2_composition_estimates.tsv`, `aim2_expression_targets.tsv`]

![Expression](figures/output/fig3_expression_smc.png)

Figure 3. Expression changes in SMC for R3, R5b and R9: unshrunken log2 fold change with and without stress adjustment (post-data deviation analysis, A3). *SPP1* is drawn as a direction arrow on a capped axis, with no model-based p value anywhere in the figure.

![Scorecard](figures/output/fig4_scorecard_and_validation.png)

Figure 4. Deviation scorecard (SMC) beside the KUL3 consistency check, never pooled. The black band states the pre-registered verdict: not issued (C6 stop). Rows are not tallied; "not testable" rows are greyed and their estimates shown for reference only.

## 5. Aim 3 — hypotheses to test, not findings

**Mechanism established: no.** Every ledger row carries that statement, and nothing in this section is a finding.

| Hypothesis | What the data showed | Status (ledger wording, with the audit's qualifiers) | Main alternative explanations | Experiment that would test it |
|---|---|---|---|---|
| 3a — the three fractions co-vary across tumours | Partial ρ 0.309 / 0.467 / −0.173; every bootstrap interval spans zero (≈1.4–1.9 ρ-units wide); leave-one-out sign unstable for 2 of 3 pairs | "contradict (plan's leave-one-out instability clause; uninformative about absence)"; the myofibroblast–Treg pair is **attenuated, not vanished** (0.55 → 0.47 after 6–7 rank covariates at 11–12 residual df) | Shared per-sample yield, annotation-failure rate and tumour purity move all three fractions together; 19 tumours | Spatial transcriptomics or multiplex imaging scoring the three populations per field; an independent cohort with harmonised annotation |
| 3b — the pattern strengthens normal → border → core | Monotone in 4 of 5 (myofibroblasts), 1 of 4 (`SPP1+`, with border above core in 3 of 4), 3 of 3 (Tregs); Page's L 69 / 53 / 42 | "inconclusive" (aggregate) | **Zone cannot be separated from tumour content**: the CMS share is 0 in every border sample by annotation construction, epithelial share mixes normal and malignant epithelium, and the colonocyte score is tumour-like in most scored border pieces | Spatially resolved sampling with a pathologist-defined invasive front |
| 3c — one of eight frozen ligand–receptor pairs co-occurs more in tumour | At most 2 scorable SMC pairs per row and 0 KUL3 core pairs; no myofibroblast row can ever be scored (0–4 such cells per normal sample) | "inconclusive (**not evaluable as specified**)" | Not applicable — the design could not be executed; an unpaired version would be a new post-data analysis and was declined | Spatial or imaging proximity plus co-culture with pathway blockade |
| 3d — R1's direction does not depend on the author label | Re-derived labels keep the direction in 10 paired patients at both resolutions; 9 pairs under the plan's cell minimum (HL 5.48 and 5.33, nominal p = 0.0039); match purities 0.84 / 0.91, 0.95, 0.99 | "inconclusive (by criterion: the plan decides on R1's verdict and none was issued)" | A **same-data robustness check**, not independent evidence: re-clustering pooled the same tumour and normal stromal cells, and the matching rule is itself annotation-circular | Label transfer to an independent harmonised atlas; protein-level staining |
| H-1 … H-5 (domain review) | State replacement vs addition in fibroblasts; `SPP1+` as a continuum with the monocyte-derived state; CD8 composition vs per-cell exhaustion; author labels as condition-associated states; tissue architecture as part of the contrast | **Proposed but untested** — entered as "not run" (H-4 "inconclusive", tied to 3d) so each hypothesis is on the record with its falsifying observation | — | Named per hypothesis in the ledger |

The 3c permutation p is blank in every row by design: the implemented null drew score *levels* while the statistic is a tumour-minus-normal *difference*, so the p was on the wrong scale and is not reported. [Sources: `aim3_exploratory_hypothesis_ledger.tsv`, `aim3_exploratory_3a_associations.tsv`, `3b_trend.tsv`, `3b_border_tumour_content.tsv`, `3c_pairs.tsv`, `3d_r1_recomputed.tsv`, `3d_label_match.tsv`]

![Aim 3](figures/output/fig5_aim3_hypotheses.png)

Figure 5. Exploratory analyses (Aim 3): hypotheses to test, not established findings. Panels: 3a pairwise and partial ρ (A); 3b per-patient normal/border/core fractions (B); the 3b tumour-content caveat (C); 3d re-clustered versus author-label differences (D); the hypothesis ledger (E).

## 6. What went wrong, and what the process caught

This section is the point of the example.

1. **The literature step never obtained the full text.** All twelve targets were written from the abstract, the figure titles and secondary open-access papers, and the gap was reported only at the end — after the plan had been built and audited on that basis. The standing rule that came out of it: when a key paper cannot be reached, ask the PI for the PDF (or hand over a ready-to-run command) *before* the planning gate. Consequence: **every target is an abstract-level statement**, so a target that "fails" is evidence about the data, the labels, or our reading of the paper.
2. **A STOP control with no detection rule (C8).** The plan demanded one numeric inequality per control but gave C8 none; the 1-UMI default then flagged 7 of 22 pairs from stray molecules. Closing the gap took a post-data amendment to a control, logged as such, with the superseded result kept.
3. **18 plan gaps closed before unblinding (amendment 2).** The frozen plan was silent or not literally implementable at 18 points. The most consequential: the literal C2 should-be-absent rule failed correctly labelled T cells in about 96 % of synthetic runs from ambient RNA alone, and the literal C7 rule could not detect a 1.5-fold arm gain (median 0.021 without an expression filter). All fixed before any script touched real data.
4. **20 code defects found by audit before the first run.** Nine Major and eleven Minor: fail-open control lookups, a trap gate that ignored the test suite's exit status and could be satisfied by a committed status file, a family-p loop that let an untested target move another target's q across 0.05, sibling sets that included `Unknown` pseudobulks.
5. **The C6 STOP and the PI decision** (§1). The auditor laid out three options with their integrity costs and recommended the one the PI chose: the stop stands as the formal result, with a separately labelled deviation analysis beside it.
6. **A blinding breach.** The `n_cells` column of the C3 ambient annex is, by construction, a composition numerator. Reading it for C3, the auditor saw the per-sample myofibroblast counts — partial knowledge of the R1 outcome — before proposing the amendment-3 rule. The orchestrator had not read that table; the domain expert read it after the outcome. It is recorded in the amendment, in the R1 scorecard notes, in both cohort summaries and here.
7. **Two defects found only by independent recomputation.** (a) The co-primary count model used the wrong quasi-binomial scale, making its intervals 5–30 times too narrow — for R4 the interval wrongly excluded zero. Verdict-neutral, since the precedence rules use only the sign; fixed, re-run, baseline re-locked. (b) The Aim-3c permutation p was invalid and was blanked. Neither was visible from the pipeline's own outputs.
8. **A version-control failure.** One orchestrator commit, made with `git add -A` while an agent was mid-edit, captured in-progress analysis edits under a figures commit message, so history labels those changes wrongly. History was not rewritten; the notebook entry is the record, and the standing rule is now "no commit while an agent is editing the tree".

Against that: independent recomputation matched the pipeline exactly (composition 0 of 39 fields mismatched; *SPP1* log2FC exact; R3 within 1 × 10⁻⁴ relative; identical BH q values), the pre-registered deliverable was kept free of post-data verdicts, and five of the domain brief's positive controls were recovered cleanly. The study did not fail. It stopped, by design, and says so.

## 7. Limitations

1. **Abstract-level targets.** The target paper's full text was never obtained, so R1–R12 are our reading of its abstract and figure titles plus later open-access work, not its numbers.
2. **Annotation circularity.** The author labels were derived from these same cells with tumour and normal clustered together, so any condition-associated label yields a composition contrast by construction. `Myofibroblasts` (0–4 cells per normal sample) is the clearest case; the normal-arm `SPP1+` misassignment is the same problem from the other side.
3. **One-arm floors and ceilings.** Where a label or transcript is absent from one arm (*SPP1* in normal myeloid pseudobulks, *CXCL13*, IgA+ plasma cells), the log2 fold change or logit is set by a continuity correction or a dispersion prior, not by data; direction only.
4. **Small n.** 10 matched pairs in the discovery cohort, 5 core and 6 border in the second; the smallest attainable exact two-sided signed-rank p is 0.00195 and 0.03125 respectively; no subgroup analysis is possible.
5. **Inherited QC and labels.** Cells the original authors filtered cannot reappear; per-cell doublet scores do not exist, so only the `Unknown` share can be adjusted for.
6. **Fractions are of recovered cells**, not densities in tissue; recovery depends on dissociation and cell fragility.
7. **Unmeasured clinical confounders.** Site, stage, MSI/MMR status, sex, age, neoadjuvant therapy — and, critically, how the "normal mucosa" was sampled relative to the tumour — are in neither annotation table.
8. **Cohort is confounded** with country, centre, handling and batch at once; hence no pooled analysis anywhere and no cohort difference attributed to biology.
9. **Dissociation stress can be flagged, not excluded.** At n = 10 no interval on a stress-score difference can sit inside ±0.25 z even under no true difference.
10. **Two frozen gene lists rest on unverified method references** (dissociation stress; ambient RNA), formally accepted as unverified domain knowledge, and **three domain-review premises are unverified for want of a citation** (endothelial tip/stalk/venular taxonomy, pericryptal myofibroblasts in normal colonic mucosa, plasma-cell isotype distribution) and may not be cited in support of anything.
11. **C7 is a pseudobulk arm-scale expression surrogate**, not copy-number inference; it cannot speak to focal events or to individual cells.

**What would change the conclusions.** The target paper's full text (it could move any target's wording; any such move is a further amendment). A third cohort with harmonised annotation, or label transfer to an independent atlas — the one test of the annotation-circularity limitation that public data alone can run. Ambient correction on the raw matrices before counting. Deeper myeloid recovery, which would make R4 informative. Protein or spatial confirmation, the only route to any statement about cells per unit tissue. For the pre-registered result itself, nothing in these data changes it: only a differently specified control, specified before the data, would.

## 8. How to reproduce

```
make verify-raw     # check data/raw against MANIFEST.sha256
make data           # scripts 01-09: download, sparse h5ad, sample sheet, pseudobulk, QC, C1/C8
make test           # full suite (343 tests) + writes the trap-status file the scorecards require
make analysis       # scripts 10-39: Aim 1, Aim 2, Aim 3
make figures        # figures/scripts/fig*.py
make gates          # recompute G1-G5 from the report files
```

Environment: `environment.yml` (conda, Python only — no R); the exact versions of each run are written to `results/logs/pip-freeze.txt` and `environment-versions.json` by `analysis/08_env_record.py` (recorded run: statsmodels 0.15.0, pydeseq2 0.7.0, scanpy 1.13.1, pandas 3.0.5, numpy 2.5.3, scipy 1.18.1). Seed 20240101 throughout. Compute: one machine, 2 cores, about 8 GB RAM; peak resident memory 2.65 GB in the h5ad build (4 min 16 s), Aims 1–2 6.8 min, Aim 3 1.8 min for scripts 30–39.

**`analysis/10_aim1_controls_c2_c6.py` exits with code 4 by design**: "pre-registered STOP at C6, deviation analysis permitted". The Makefile treats that one code from that one script as non-fatal and labels every later output `-A3`; exit code 3 (STOP under both rules) and every other non-zero code abort the build. `make test` must run before `make analysis`: scripts 18 and 28 refuse to write any verdict unless every required trap is PASSED, the test run exited 0, and the code hash matches.

## 9. References

- [lee2020lineage] Lee H-O, Hong Y, Etlioglu HE, *et al.* Lineage-dependent gene expression programs influence the immune landscape of colorectal cancer. *Nature Genetics* 2020;52(6):594–603. PubMed: https://pubmed.ncbi.nlm.nih.gov/32451460/ · DOI: https://doi.org/10.1038/s41588-020-0636-z
- [qi2022fap] Qi J, *et al.* Single-cell and spatial analysis reveal interaction of FAP+ fibroblasts and SPP1+ macrophages in colorectal cancer. *Nature Communications* 2022;13. doi:10.1038/s41467-022-29366-6
- [pelka2021hubs] Pelka K, *et al.* Spatially organized multicellular immune hubs in human colorectal cancer. *Cell* 2021;184(18):4734–4752.e20. doi:10.1016/j.cell.2021.08.003
- [zhang2018tcell] Zhang L, *et al.* Lineage tracking reveals dynamic relationships of T cells in colorectal cancer. *Nature* 2018;564:268–272. doi:10.1038/s41586-018-0694-x
- [zhang2020myeloid] Zhang L, *et al.* Single-cell analyses inform mechanisms of myeloid-targeted therapies in colon cancer. *Cell* 2020;181(2):442–459.e29. doi:10.1016/j.cell.2020.03.048
- [bill2023cxcl9spp1] Bill R, *et al.* CXCL9:SPP1 macrophage polarity identifies a network of cellular programs that control human cancers. *Science* 2023;381:515–524. doi:10.1126/science.ade2292
- [khaliq2022atlas] Khaliq AM, *et al.* Refining colorectal cancer classification and clinical stratification through a single-cell atlas. *Genome Biology* 2022;23. doi:10.1186/s13059-022-02677-z (erratum: [khaliq2022correction], doi:10.1186/s13059-022-02724-9)
- [joanito2022icms] Joanito I, *et al.* Single-cell and bulk transcriptome sequencing identifies two epithelial tumor cell states and refines the consensus molecular classification of colorectal cancer. *Nature Genetics* 2022;54:963–975. doi:10.1038/s41588-022-01100-4
- [guinney2015cms] Guinney J, *et al.* The consensus molecular subtypes of colorectal cancer. *Nature Medicine* 2015;21:1350–1356. doi:10.1038/nm.3967
- [calon2015stroma] Calon A, *et al.* Stromal gene expression defines poor-prognosis subtypes in colorectal cancer. *Nature Genetics* 2015;47:320–329. doi:10.1038/ng.3225
- [isella2015stroma] Isella C, *et al.* Stromal contribution to the colorectal cancer transcriptome. *Nature Genetics* 2015;47:312–319. doi:10.1038/ng.3224
- [tauriello2018tgfb] Tauriello DVF, *et al.* TGFβ drives immune evasion in genetically reconstituted colon cancer metastasis. *Nature* 2018;554:538–543. doi:10.1038/nature25492
- [squair2021pseudobulk] Squair JW, *et al.* Confronting false discoveries in single-cell differential expression. *Nature Communications* 2021;12. doi:10.1038/s41467-021-25960-2
- [zimmerman2021pseudorep] Zimmerman KD, *et al.* A practical solution to pseudoreplication bias in single-cell studies. *Nature Communications* 2021;12. doi:10.1038/s41467-021-21038-1
- [buttner2021sccoda] Büttner M, *et al.* scCODA is a Bayesian model for compositional single-cell data analysis. *Nature Communications* 2021;12. doi:10.1038/s41467-021-27150-6

Unresolved and listed as such, not papered over:
`[CITATION NEEDED: endothelial subtype taxonomy of human colon and colorectal tumour vessels — tip/stalk/venular markers]` · `[CITATION NEEDED: pericryptal myofibroblasts / crypt sheath in normal human colonic mucosa]` · `[CITATION NEEDED: plasma-cell isotype distribution (IgA vs IgG) in colorectal tumour vs normal mucosa]` · `[CITATION NEEDED: dissociation-stress gene list]` · `[CITATION NEEDED: ambient-RNA gene lists]` · `[CITATION NEEDED: arm-level copy-number alterations in colorectal cancer, for the C7 expectation]`.

Claim-to-evidence map for every claim in this report: `manuscript/claims.md`.
