# Statistical audit — 2026-12-19 — round 2 (results audit, final round: round-1 re-check + Aim 3)

Scope: HEAD `a2e244b` ("Full re-run after round-1 fixes; baseline re-locked; 324 tests"), fixes in `78f49d4`.

Read:
- **Round-1 re-check:** the diff `d1103c6..HEAD` for `analysis/`, `tests/`, `tests_aim3/` and `config/`. Only
  `config/aim-3.yaml` changed in config, and its diff against the pre-result Aim-3 code commit `e614f55` is
  empty. Plan and `config.yaml` are unchanged since `g1-plan-amend-3`. Also read: regenerated
  `reproduction_scorecard.tsv`, `deviation_A3_scorecard.tsv`, `scorecard_{SMC,KUL3}.tsv`,
  `aim{1,2}_composition_estimates.tsv`, `aim1_expression_per_gene.tsv`, `aim{1,2}_posthoc_*.tsv`, and
  `results/summary/aim-1.md` and `aim-2.md`.
- **Aim 3:** `docs/study-plan.md` §7.6, `config/config.yaml` (`aim3`, `ligand_receptor`), `config/aim-3.yaml`,
  `docs/deviations-proposed-aim3.md`, `analysis/30–33, 39`, `analysis/lib_aim3/{assoc,trend,lr}.py` (and the
  relevant `common3.py` lines), every `results/tables/aim3_*.tsv`, and `results/summary/aim-3.md`. The
  post-result diff `0ffea80..HEAD` of the Aim-3 code adds only reporting text and helpers; no rule changed.

Tests: `python -m pytest -q tests tests_aim3` (project interpreter) → **324 passed**.

Independent recomputation:
- `qc/stats-audit/results_r2_aim3.py` → `.log`: 3a rebuilt from cell counts; 3b by brute-force enumeration;
  3d inclusion check.
- Inline comparison of the old run (`git show d1103c6:…`) against the regenerated tables.

Verdict: APPROVE WITH CHANGES

All six Major and ten Minor items of round 1 are confirmed fixed. "Changes confirmed" is appended to
`round-1.md`. The numbers of Aims 1–3 that I recomputed are right. What remains is **text and label work
only**: eleven items below, none changing a verdict, a consistency label, a ledger outcome or any number other
than one invalid p column (A1). This is the last round. If an item is not done, it goes to the PI as a stated
limitation, using the wording given in "If not fixed".

## 1. Round-1 re-check

| Round-1 item | Status | Evidence |
|---|---|---|
| Major 1: pre-registered file | **Fixed** | `reproduction_scorecard.tsv`: `verdict`, `consistency_label` and `smc_verdict` = "not issued (C6 STOP)" in all 30 rows (`grep -c reproduced` on the verdict columns = 0). Deviation verdicts appear only under `verdict_deviation_A3`, `consistency_label_deviation_A3` and `smc_verdict_deviation_A3`. Ledgers read "yes (deviation analysis A3)" and "… seen in the post-data deviation analysis (A3); not a pre-registered reproduction". `test_amendment3.py` was extended |
| Major 2: count-model scale | **Fixed** | `stats.count_model` now fits proportion + `var_weights = N`. Scorecard: R1 [4.748, 6.602], R4 [−0.239, 1.058], R7 [1.983, 4.168], and all six KUL3 rows equal my round-1 corrected values. `tests/test_regression_count_model_scale.py` passes. In `aim2_composition_estimates.tsv` only `ci_*_count`, `se_count_model` and `p_count_model` changed (22 rows each) |
| Major 3: model-based p / SPP1 magnitude | **Fixed** | R3/R5b/R9 notes give the "pre-specified … not patient-level evidence" sentence, k/n pairs and the exact signed-rank p (0.0039 / 0.0039 / 0.00195), name the driving gene (CTHRC1, CTLA4) and add the R5b zero-baseline sentence "no fold change may be quoted". The post-hoc annex `aim1_posthoc_spp1_excluded_myeloid.tsv` gives log2FC 9.994, SE 0.869, 5 pairs (SMC01/04/06/08/10), matching my round-1 9.9936 on the same 5 pairs |
| Major 4: R1 caveats | **Fixed** | The R1 notes, §7 bullet and ledger row carry the blinding sentence (who saw what), C3 failure with the Pericytes-only comparator, CONTRACTILE_ANNEX 4/5, 0–4 normal counts and the continuity correction. The KUL3 R12 paragraph carries the blinding sentence |
| Major 5: R10 wording | **Fixed, with one leftover clause** | ρ 0.575, bootstrap 0.06–0.88, 19 of 23 tumours, q 0.0164, "irrespective of p", "across tumours, not pairs", |ρ| ≥ 0.46 at n = 19. Leftovers: the old "at n = 23 … 0.42" clause and the ledger "too few usable pairs" (item R2 below) |
| Major 6: Aim-2 caveats | **Fixed** | `aim-2.md` lists the four KUL3 10-fold-only markers, the C4 flags with the 37.5 % null rate and the z-unit heuristic on the R3 rows |
| Minor 1–10 | **Fixed** | R5a C3 note; R2 evaluability (5 of 10); C3 paragraph specific to Myofibroblasts; header lists amend-1/2/3; trap-gate decision-log row hash-based; R12 rendered "1 of 3 …"; KUL3 p column note; KUL3 C6 `passes = NA`; tip-like EC stated as a negative result; qc scripts committed |
| Post-hoc annex | **OK** | All 16 `aim{1,2}_posthoc_*` tables carry one constant `evidence_level` = "post hoc (requested by reviewers after results were seen; nominal; changes no verdict)" plus `deviation`. None has a verdict, q or label column. No scorecard script reads them (`grep posthoc` in the scorecard/verdict code = 0) |
| Numbers unchanged | **Verified independently** | Old vs new `deviation_A3_scorecard.tsv`, 30 rows × 17 columns: `n_pairs_used`, `effect`, `ci_low`, `ci_high`, `ci_level_exact`, `effect_weighted`, `effect_count_model`, `p_family`, `q_BH`, the verdicts, rule ids, consistency labels, `smc_verdict` and the set rules are all identical. The one difference is `p_exact` for SMC R5b: NA → 0.0039, the new patient-level companion, which enters no family (`p_family` unchanged). `aim1_expression_per_gene.tsv`: 69 rows, log2FC, p and within-set q identical (max relative difference 0) |

## 2. Aim 3 — pass-1 blind reading

- **Unit.** One value per tumour (3a), per patient-class (3b) or per pair (3c and 3d). Cells are never the unit.
  3a uses the 19 tumours with ≥ 20 usable parent cells in all three compartments.
- **3a.** Pairwise ρ: myofibroblast–SPP1+ 0.31, myofibroblast–Treg 0.55 (perm p 0.016), SPP1+–Treg 0.11.
  Partial ρ: 0.31 / 0.47 / −0.17. The partials are adjusted for 6–7 informative rank columns (the third logit;
  log parent cells and Unknown % of **both** compartments; log total cells; frac_epithelial; stromal Unknown
  % is 0 everywhere and is dropped), which leaves **11–12 residual df**. Bootstrap intervals span ≈ 1.4–1.9
  ρ-units. The only stable association is myofibroblast–Treg (leave-one-out 0.34–0.67). The criteria cannot
  support the hypothesis at this n, and the data cannot reject it.
- **3b.** Page's L is exact; p_min = (1/6)^n. Myofibroblasts are monotone in 4 of 5 triples (L 69, p 0.0014).
  SPP1+ has border > core in 3 of 4. Tregs are monotone in 3 of 3 (n = 3 < 4 required). The "border"
  tumour-content proxy `frac_cells_with_CMS_subtype` is 0 for every border sample by annotation construction,
  so it cannot index malignant share. The colonocyte score is the only usable proxy: tumour-like in KUL01-B
  (−0.68), KUL21-B (−0.73) and KUL30-B (−0.57), intermediate in KUL19-B (0.08), NA in KUL28-B.
- **3c.** At most 2 scorable SMC pairs per row and 0 in KUL3 core. Myofibroblasts are 0–4 per normal sample,
  so no myofibroblast row can ever be scored. Not evaluable as specified. The permutation p column is not a
  valid null (finding A1).
- **3d.** Re-derived labels keep R1's direction (10/10 at res 0.4 and 0.8; 9/9 under the §6 rule). The
  cluster-to-label match is plurality-based. Re-clustering used tumour and normal stromal cells pooled from the
  same data. Inconclusive by criterion because no R1 verdict exists.

## 3. Required changes (all text/label level unless stated)

### Aim 3

**A1 (Major) — 3c permutation p is computed against a null on the wrong scale.**
- *Location.* `analysis/32_aim3c_lr_cooccurrence.py` (lines 169–207); `lib_aim3/lr.py::permutation_null_within_sample`.
- *Issue.* The observed statistic is the mean of **tumour-minus-normal score differences** `d`. The null draws
  **score levels**, one per `sample:role`, separately for case and control members, and compares
  |mean level| with |mean difference|. The two are on different scales. This is why `CXCL12–CXCR4
  Stromal_1_2_3→SPP1+` prints p = 9.999e-05 from 2 pairs whose differences are both negative (HL −2.19). That
  p is meaningless.
- *Impact.* No ledger outcome depends on it: every 3c row already fails the ≥ 8/10 and ≥ 4/5 pair counts.
- *Fix (label level, no re-run of the null needed).* In `aim3_exploratory_3c_pairs.tsv` set
  `p_permutation_nominal` to NA with a `notes` entry: "permutation null drew score levels while the statistic
  is a tumour-minus-normal difference; not a valid p; not reported". Remove the permutation-p fragments
  ("permutation p = 0.9997", "0.2544") from the 3c ledger text, and drop the column from the `aim-3.md` table.
  Record in `docs/deviations-proposed-aim3.md` as A3-13. If a valid null is ever wanted, it must draw
  case-minus-control differences of the alternative population pairs within patient. That would be a new
  post-data analysis and is not required.
- *If not fixed.* "The 3c permutation p-values are invalid (null on score levels, statistic on differences)
  and must be ignored."

**A2 (Major) — the 3b tumour-content check named in the plan is void as reported.**
- *Location.* `aim-3.md` §3b ledger text ("the per-sample malignant-epithelial share and COLONOCYTE_TERMINAL
  score are reported beside the fractions so a reader can see that") and the §4 tumour-content table.
- *Issue.* `frac_cells_with_CMS_subtype` is 0 in every border sample because CMS labels exist only in the
  Tumor class. It therefore does not measure the border piece's malignant share. `frac_epithelial` mixes
  normal and malignant epithelium. The colonocyte score is tumour-like in 3 of the 4 scored border pieces of
  the myofibroblast triples, so the 4/5 monotone myofibroblast ordering cannot be separated from "how much
  tumour each border piece contained", which is exactly the plan's named alternative.
- *Fix.* Add to the 3b text and under the table: "CMS share is 0 in every border sample by annotation
  construction (CMS labels exist only in tumour samples) and is not a malignant share; frac_epithelial mixes
  normal and malignant epithelium. The colonocyte score is tumour-like in KUL01-B, KUL21-B and KUL30-B (≤ −0.57)
  and intermediate in KUL19-B (0.08). The myofibroblast ordering therefore cannot be distinguished from a dose
  of tumour tissue." Keep the per-population labels; they follow the plan's count rule.

**A3 (Major) — 3a "association does not survive adjustment" mislabels the most stable pair.**
- *Location.* `lib_aim3/assoc.py::support_3a`; the `aim-3.md` 3a text.
- *Issue.* "Vanishes after adjustment" is implemented as "unadjusted CI excludes 0 and adjusted CI does not".
  That operationalisation is not in `deviations-proposed-aim3.md`. For myofibroblast–Treg the point estimate
  moves from 0.55 to 0.47, with a leave-one-out range of 0.34–0.67. The interval widened because 6 rank
  covariates consume the df at n = 19; the association did not vanish. The row's `contradict` is still
  literally triggered by the plan's other clause (the leave-one-out sign flip for myofibroblast–SPP1+, partial
  0.31, LOO −0.08 to 0.57), so the label stands.
- *Fix (text).*
  - Replace "myofibroblast_of_stromal__treg_of_t: the association does not survive adjustment" with
    "myofibroblast–Treg: partial ρ 0.47 (unadjusted 0.55, leave-one-out 0.34–0.67); its bootstrap interval
    includes 0 after adjustment for 6 rank covariates at 12 residual df — attenuated, not vanished".
  - Replace "four covariates" with "6–7 covariate columns (11–12 residual df)".
  - In the ledger table, write the verdict cell as "contradict (plan's leave-one-out instability clause;
    uninformative about absence)".
  - Add A3-13b to the deviations file for the implemented "vanishes" rule.

**A4 (Minor) — 3d text errors.**
- *Location.* `33_aim3d_reclustering.py` (`n_paired` counts every tumour patient) and the `aim-3.md` 3d row.
- *Errors.*
  - "direction unchanged in 23 paired patients" should read **10 paired patients**.
  - The 10 include SMC05 (16 stromal cells, below the §6 minimum). Under the §6 rule it is 9/9 pairs: HL 5.476
    (res 0.4) / 5.333 (res 0.8), exact p 0.0039 (`results_r2_aim3.log`).
  - "res 0.8: match purity 0.993" quotes only the best of three clusters matched to Myofibroblasts (0.905,
    0.946, 0.993); give all three.
- *Fix.* Add one sentence: "re-clustering pooled tumour and normal stromal cells from these same data, so 3d
  is a label-robustness check, not independent evidence; it fed nothing back into Aims 1–2 (scorecard
  identical row by row)".

**A5 (Minor) — 3c ledger cell.** Write "inconclusive (not evaluable as specified: ≤ 2 scorable SMC pairs and
0 KUL3 core pairs per row)". Patients: "0–2 scorable pairs per row". The decision not to run an unpaired
version is **correct**: §7.6 3c specifies a paired comparison, and an unpaired table would be a new post-data
analysis.

**A6 (Minor) — the same pair gives two ρ values on the same 19 tumours.**
- *Issue.* R10's ρ is 0.575 (fractions) and 3a's is 0.553 (continuity-corrected logits). With varying N,
  `logit((k+0.5)/(N+1))` is not monotone in k/N across samples. That also makes the Aim-1 decision-log sentence
  "Spearman is invariant to the monotone logit transform; the transform cannot change rho" false. R10 used
  fractions as the plan names, so no verdict is affected.
- *Fix.* Correct that sentence in `15_aim1_correlation.py`'s decision-log text, and add one line to 3a
  explaining the difference.

### Residual text from the round-1 fixes (Aims 1–2)

**R1 (Minor).** R5a note: "the bar was attainable with this number of evaluable samples, so the label is an
evaluability outcome, not evidence against the label" is wrong when the bar was attainable (9 evaluable, 7
supporting, bar 8). Print the evaluability clause only when `n_evaluable < bar`. Otherwise print "7 of 9
evaluable tumours support; the rule is not met and the direction is not against the label".

**R2 (Minor).** R10/R11 caveats: delete the leftover "at n = 23 a two-sided p < 0.05 needs |rho| >~ 0.42"
(contradicts the 0.46 sentence beside it). In the ledger, change "too few usable **pairs**" to "fewer than 20
usable tumours (19 of 23)".

**R3 (Minor).** R4 note: the template "the magnitude reflects a label nearly absent from normal mucosa … zero
in 0 of 8 normal samples" does not fit R4 (normal SPP1+ 2–35 cells). Print it only when ≥ 1 normal has k = 0.

**R4 (Minor).** `aim-1.md` §4: rename the table header `verdict` → `verdict (deviation A3)`. In "Story", add
"(deviation analysis A3)" after "reach the plan's bar for *reproduced*".

**R5 (Minor).** KUL3 ledger "Supports: yes (deviation analysis A3)" → "directionally consistent (A3)". KUL3
issues no verdict, so "Supports" should not carry a yes.

## 4. Verified OK (do not redo)

- **3a recomputed from cell counts** (`results_r2_aim3.log`):
  - 19 tumours (drops SMC05/18/21/22).
  - Pairwise ρ 0.310526 / 0.552632 / 0.105263; permutation p 0.195 / 0.0156 / 0.670 (B = 1e5; table 0.198 /
    0.017 / 0.673).
  - Partial ρ (rank residuals, the code's adjustment set) 0.308501 / 0.467318 / −0.173202, identical to the
    table.
  - Leave-one-out partial ranges −0.0815–0.5742 / 0.3400–0.6726 / −0.5999–0.0743, identical.
  - KUL3 sign descriptive only, no p, no interval.
- **3b by brute-force enumeration of all 6^n rank orders:**

  | Population | L | Exact p | p_min |
  |---|---|---|---|
  | Myofibroblasts | 69 | 11/7776 = 0.001415 | 1.286e-4 |
  | SPP1+ | 53 | 73/1296 = 0.05633 | 7.716e-4 |
  | Tregs | 42 | 1/216 = 0.00463 | 0.00463 |

  Triples, monotone counts and border > core counts all match. The per-population labels follow the plan:
  4/5 = support; border > core in 3/4 = contradict; 3 of 3 < 4 = inconclusive. The aggregate row is
  inconclusive.
- **3c.** Scorability is correct: both populations need ≥ 20 cells in the same sample, in both pair members,
  and normal samples hold 0–4 myofibroblasts. The C3 → descriptive rule applies only to SMC myofibroblast rows
  (KUL3 C3 passed). The IL1B–IL1R1 C4 rule is correct: SMC Myeloids not flagged → False; KUL3 flagged → True.
  The CCL17/22 gap is stated as a gap.
- **3d.** "Inconclusive by criterion" is the correct reading: §7.6 3d decides on R1's verdict and none was
  issued. Both resolutions are reported. HVG exclusions are as specified. 3d cannot have fed back into Aims 1–2
  (scorecard identical row by row).
- **Labels and vocabulary.**
  - `q_BH_within_3a/3c_exploratory` are read by no support function.
  - All 12 `aim3_exploratory_*` tables carry `evidence_level` and `deviation`.
  - The forbidden-vocabulary grep over `aim-3.md` and every `aim3_*` table returns 0 hits.
  - Every ledger row carries "mechanism established: NO".
  - H-1, H-2, H-3 and H-5 are marked "not run"; H-4 is tied to 3d.
  - No row states a mechanism, interaction or recruitment.
  - `config/aim-3.yaml` is unchanged since the pre-result code commit.
  - Post-result code changes are reporting-only.

## 5. Questions for the PI

1. A1–A3 are text/label changes, and A1 blanks one invalid column. Do you want them applied before G2, or
   recorded as stated limitations (wording under each item)? I recommend applying them: they are small, and
   A2/A3 change how a reader takes the only 3a/3b results that look positive.
2. Since this is the last audit round, a short confirmation, not a new audit, will append "Changes confirmed"
   here once A1–A6 and R1–R5 are applied. Agreed?

Changes confirmed: 2026-12-19 — A1–A6 and R1–R5 verified on HEAD d42ddf4 (3c permutation p NA in all rows and removed from text; A3-13/A3-13b recorded; 3b CMS-share statement; 3a attenuation wording, 6–7 columns / 11–12 df, ledger qualifier; 3d 10 paired / 9 under §6, three purities, same-data sentence; 3c not-evaluable cell; ρ-scale note and corrected decision-log sentence; R1–R5 wording); numeric columns of 12 spot-checked tables identical to a2e244b except 3c p_permutation_nominal → NA; 343 tests pass
