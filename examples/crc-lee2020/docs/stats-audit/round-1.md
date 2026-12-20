# Statistical audit — 2026-12-19 — round 1 (results audit, gate G2: Aims 1–2, deviation analysis A3)

Scope: Aims 1–2 outputs of commit `d1103c6` (unchanged at HEAD `4b16202`; `git diff d1103c6 HEAD` touches no
Aim 1–2 table, summary, script, `analysis/lib` file or `config/config.yaml`). Read: `docs/study-plan.md` §6,
§7.0–7.5, §14; `config/config.yaml`, `config/aim-1.yaml`, `config/aim-2.yaml`;
`docs/stats-audit/plan-amendment-2.md` (incl. re-check) and `c6-stop-assessment.md`; the amendment-3 wiring
diff `2038d5f..cf7bfb0` (`analysis/lib/{aim,controls_bio,run_controls,scorecard,tableio}.py`, scripts 10–29,
`tests/test_amendment{2,3}.py`); `analysis/lib/{stats,expression,run_expression}.py` (relevant functions);
`results/tables/` (all `aim1_*`, `aim2_*`, `scorecard_*`, `reproduction_scorecard`, `deviation_A3_scorecard`,
`c*_SMC`, `c*_KUL3`, `controls_status_*`, `cell_counts_by_sample`, `pseudobulk_groups_SMC`);
`results/logs/` (scripts 10–29, `trap_status.tsv`); `data/processed/sample_sheet.tsv`;
`results/summary/aim-1.md`, `aim-2.md`; `tests/baseline/manifest.json`; notebook blinding entries (read only).
Not read: `results/tables/aim3_*`, `results/summary/aim-3.md` (Aim 3 is out of scope). No manuscript exists.
`pytest` / `make test` were deliberately **not** run (they rewrite the trap-status file used by the running
Aim 3 scripts); the trap gate was checked from `results/logs/trap_status.tsv` and the scorecard logs.

Independent recomputation (project interpreter, `python -I`, no import from `analysis/`):
- `qc/stats-audit/results_r1_composition.py` → `.log` — R1, R4, R7 from `cell_counts_by_sample.tsv` +
  sample sheet; BH over m = 8.
- `qc/stats-audit/results_r1_countmodel.py` → `.log` — quasi-binomial scale of the co-primary count model.
- `qc/stats-audit/results_r1_expression.py` → `.log` — R5b and R3 end to end from
  `pseudobulk_counts_SMC.tsv.gz` (columns addressed by position along `pseudobulk_groups_SMC.tsv`; 48
  duplicated id strings), PyDESeq2 0.7.0 with the frozen settings, set rule, Simes, stress-adjusted model, SPP1
  plausibility (zeros, leave-one-pair-out, SPP1+-excluded myeloids).
- `qc/stats-audit/results_r1_misc.py` → `.log` — R10/R11 ρ and permutation p (own RNG, B = 200,000); CTLA4
  versus Treg genes in CD8+ pseudobulks (R9 plausibility).

Verdict: APPROVE WITH CHANGES

No Critical finding. Every number I recomputed matches the tables. Every verdict follows its precedence list.
The frozen C6 failure is preserved and every table is labelled. The required changes concern labelling and
reporting: the pre-registered deliverable file holds the deviation verdicts; the co-primary count-model
intervals are 5–30 times too narrow; R1's own caveats are missing from its rows; three expression magnitudes and
p-values need a caveat; the R10 text needs rewording; and the Aim-2 summary lacks caveats the plan mandates.
None of these changes a verdict or a consistency label.

## Pass-1 blind reading (what the tables and code show, before the narrative)

- **C6 / mode.** `c6_summary_SMC.tsv`: n_used 8, 8/8 down, `c6_pass = False` (frozen rule), sign p (one-sided)
  0.0039, `c6_pass_amendment3 = True`. `controls_status_SMC.tsv` keeps `passes = False` and adds
  `passes_amendment3`. Every script 11–29 calls `analysis_mode()`, which exits on STOP and otherwise stamps a
  `deviation` column on every table it writes. Every Aim 1–2 target table carries it. Control tables from script
  10, which ran before the mode decision, do not, and should not.
- **R1** (myofibroblasts / stromal, 9 pairs, SMC05 excluded for 16 usable stromal cells). All 9 paired logit
  differences are positive, 3.35–6.90. HL 5.07, exact Walsh [4.02, 5.99] at 0.9609, p = 0.0039 (= p_min), q =
  0.00625. Normal samples carry 0–4 myofibroblasts (4 zero-in-one pairs). The magnitude is therefore set largely
  by the +0.5 continuity correction on near-zero normal counts; the direction is unambiguous. Weaknesses:
  C3 failed for `Myofibroblasts` (SMC20-T, comparator Pericytes only); `CONTRACTILE_ANNEX` is higher in
  myofibroblasts in 4 of 5 evaluable tumours; partial unblinding of these exact numerators before amendment 3.
- **R4** n_used 8 (SMC03-N 3 and SMC05-T 16 usable myeloids). HL 0.42 [−0.23, 1.37], p 0.38. Inconclusive by
  design (`7.4.1-2`), and the data are also uninformative.
- **R7** 10/10 positive. HL 2.47 [1.78, 3.28], p 0.00195, q 0.0039. This is the cleanest composition result.
- **R3** 9 pairs. 5/5 CAF genes up (within-set q ≤ 7e-6); stress-adjusted model 4/5 up with mean adjusted log2FC
  3.72. Score HL 1.55 [1.12, 1.97], 9/9 positive. Robust.
- **R5b** 9 pairs. *SPP1* log2FC 10.1 [8.4, 11.8], Wald p 4e-32. The normal myeloid pseudobulks (21–67 cells)
  hold 0 SPP1 UMI in 6 of 9 normals and ≤ 9 in all. Direction robust (9/9 pairs; leave-one-out 9.5–10.5; stress
  9.97); magnitude not estimable in any meaningful sense.
- **R9** (CD8) 3/3 up, but the family p is CTLA4's alone (Simes = 3 × 9.9e-25). CTLA4 gain in CD8 pseudobulks
  is not Treg carry-over (FOXP3/CTLA4 ratio ≈ 0.03 in CD8 vs ≈ 1 in Tregs of the same tumours).
- **R10** ρ 0.57 on 19 tumours (SMC05/18/21/22 < 20 stromal cells), perm p 0.012, q 0.016 → row 2 (n_used < 20)
  fires before row 4. **R11** ρ 0.32, p 0.18, gate passed.
- **Sanity rows.** R2 can reach at most 5 supporting tumours (comparator < 20 cells in 5 tumours) against a bar of
  8. R5a has 7/10 supporting. R8 has 6/6 genes up on 13 samples.
- **KUL3.** Only R1 and R3 have all pairs and are directionally consistent (core and border). R4, R7, R5b and R9
  are not testable (4, 4, 4 and 2 core pairs). R12 = 1 of 3.
- **Count model.** All `ci_low_count` / `ci_high_count` are implausibly narrow (R7 ±0.04 on a log-OR whose
  pair-level spread is 1.4–4.8). Confirmed as a scale defect (Major 2).

## Pre-registration check (git diff vs g1-plan-approved)

`git diff --stat g1-plan-approved HEAD -- docs/study-plan.md config/`: plan +53/−14, `config.yaml` +76, three
aim configs added. Each change maps to a tagged amendment with a §14 row:

| Change | Tag | Documented | Timing |
|---|---|---|---|
| C8 numeric rule; usable-parent-cell minimum | `g1-plan-amend-1` (9a04a96) | §14 row "amend-1, post-data, control only" | after sex-gene counts only |
| C2/C7/z-scope/D9/D12–D18, five key blocks | `g1-plan-amend-2` (bacd621) | §14 row "amend-2, pre-outcome" | before any target outcome |
| Aim-config duplicates deleted (m-11) | between amend-2 and amend-3 (code fix 823b9d8) | amendment-2 re-check | before the controls run |
| C6 amendment 3 (`controls.C6_amendment3`; C6 row text) | `g1-plan-amend-3` (772ee8b) | §14 row "amend-3, **post-data**" | after C6 and partial R1 numerators; before any target ran (wiring cf7bfb0, run d1103c6) |
| `config/aim-3.yaml` | after amend-3 | Aim 3, not in this round | — |

Between the C6 run (`2038d5f`) and the A3 run, the code diff contains only mode, labelling and C6-dual-outcome
wiring. No threshold, gene set, model option or verdict rule changed. The amendment-3 change is reported as a
deviation in every table and both summaries. **No undocumented change to a primary analysis.** One cosmetic
leftover from amendment 2 remains: the R5a row of §7.2 still says `~ patient + population`. No code uses it.

## Critical (invalidates a claim)

None.

## Major (weakens a claim / likely referee objection)

**1. The pre-registered deliverable holds the deviation verdicts.**
- *Location.* `analysis/18_aim1_scorecard.py` (lines 328–331) and `analysis/28_aim2_scorecard.py` (line 259):
  `write_table(sc, … aim_cfg["reporting"]["scorecard_file"])`. `config/aim-{1,2}.yaml: reporting.scorecard_file`.
- *Issue.* In deviation mode, `results/tables/reproduction_scorecard.tsv` is written byte-identical to
  `deviation_A3_scorecard.tsv` (`cmp`: identical). This is the plan's named pre-registered deliverable (§4 Aim 1,
  §10). Its unqualified column `verdict` reads "reproduced" for R1, R7, R3, R5b and R9. `scorecard_SMC.tsv` and
  `scorecard_KUL3.tsv` (column `smc_verdict` = "reproduced") likewise carry deviation verdicts under unqualified
  names.
- *Test gap.* `tests/test_amendment3.py::test_the_deviation_scorecard_file_is_a_separate_deliverable` checks only
  that the two configured paths differ, not that the pre-registered file is kept free of deviation verdicts.
- *Narrative copies.* The summaries repeat the unqualified wording:
  - `aim-1.md` §8 ledger: "Supports = yes; the paper's direction is reproduced at the patient level in this
    cohort".
  - `aim-2.md` §7: "SMC verdict reproduced".
  - `aim-2.md` §8: "Supports = yes" on KUL3 consistency rows. That is verdict vocabulary in a cohort that may
    not issue one.
- *Why it matters.* c6-stop-assessment §3C(2) and amendment 3 require the deviation outputs to be "never merged
  into the pre-registered scorecard". Any reader or tool that opens the plan's deliverable sees five
  "reproduced" verdicts. The per-row `verdict_preregistered` column mitigates this but does not prevent it.
- *Fix.*
  - (a) In deviation mode, write `reproduction_scorecard.tsv` with `verdict` = `consistency_label` =
    "not issued (C6 STOP)" for every row, and no deviation verdicts. Alternatively, do not write it and write a
    one-row stub that says so.
  - (b) In `deviation_A3_scorecard.tsv` and `scorecard_{SMC,KUL3}.tsv`, rename `verdict` →
    `verdict_deviation_A3`, `consistency_label` → `consistency_label_deviation_A3` and `smc_verdict` →
    `smc_verdict_deviation_A3`.
  - (c) In both summaries, every "reproduced" / "Supports = yes" becomes "reproduced (deviation analysis A3)" /
    "directionally consistent (A3)". The ledger "Most likely reason" becomes "the paper's direction is seen in
    the post-data deviation analysis (A3); not a pre-registered reproduction".
  - (d) Extend the test to assert that no row of `reproduction_scorecard.tsv` carries a deviation verdict.
- *Verify.* `grep -c reproduced results/tables/reproduction_scorecard.tsv` returns 0. The ledger tables contain
  no unqualified "reproduced" or "yes".

**2. The co-primary count-model interval is 5–30 times too narrow (wrong quasi-binomial scale).**
- *Location.* `analysis/lib/stats.py::count_model` (line 349),
  `sm.GLM(y, X, family=Binomial()).fit(scale="X2", use_t=True)` with a 2-column (k, N − k) endog.
- *Issue.* With this endog, statsmodels returns a `scale` that is not Pearson X²/df_resid. It is smaller by a
  factor ≈ mean N: 37 to 770 across rows (`results_r1_countmodel.log`). For R7 the code gives scale 0.041 against
  X²/df = 25.0 (pearson_chi2 225.2, df 9). The resulting t intervals in `ci_low_count` / `ci_high_count` are
  wrong for every composition row:

  | Row | Scorecard (code) | Correct quasi-binomial |
  |---|---|---|
  | SMC R1 | [5.61, 5.74] | [4.75, 6.60] |
  | SMC R4 | [0.30, 0.52] (excludes 0) | [−0.24, 1.06] (includes 0) |
  | SMC R7 | [3.03, 3.12] | [1.98, 4.17] |
  | KUL3 R7 core | [2.90, 3.44] | [−0.66, 7.01] |

  The correct values equal the `proportion + var_weights = N` parametrisation and X²/df. The trap tests
  (`test_count_model_*`) check only sign, the MH fallback and ordering, so they did not catch it.
- *Why it matters.* The count model is co-primary (§3, §7.2). Its interval is printed in every scorecard. A
  reader would take SMC R4's count model as excluding 0. Verdicts are unaffected: the precedence lists use only
  the sign, and the usability rule (|β| < 10, SE < 5) holds for every row under the correct SE
  (`results_r1_countmodel.log`: True).
- *Fix.* Compute the quasi-binomial scale explicitly. Either fit `GLM(k/N, X, family=Binomial(),
  var_weights=N).fit(scale="X2")`, or keep the 2-column fit and rescale with
  `bse * sqrt((pearson_chi2/df_resid)/scale)`. Apply the usability rule to the corrected SE. Add
  `tests/test_regression_count_model_scale.py` asserting `fit.scale == pearson_chi2/df_resid` (rel. 1e-8) on the
  R7 counts in `results_r1_countmodel.py`. Lock a new baseline. Explain in the decision log that only
  `ci_*_count` (and any count-model p) changed.
- *Verify.* The regenerated scorecard reproduces the "correct" columns of `results_r1_countmodel.log`. No verdict
  or label changes. `test_baseline.py` diff is limited to the count-model interval columns.

**3. The R5b, R3 and R9 magnitudes and family p are model-based and are printed without a caveat.**
- *Location.* `results/summary/aim-1.md` §4, §6 and §7 (generated by `analysis/19_aim1_summary.py`).
  `aim-2.md` §4 and §7 (R5b KUL3 7.9 / 8.4).
- *Issue.* *SPP1* log2FC 10.1 (≈ 1,100-fold) is reported plainly. In the 9 normal myeloid pseudobulks (21–67
  cells), SPP1 is 0 UMI in 6 and ≤ 9 UMI in all. Tumours have 380–39,985 UMI (`results_r1_expression.log`). An
  unshrunken NB log2FC against near-zero counts has no stable magnitude. The direction is robust:
  - 9/9 pairs higher in tumour (exact sign p 0.0039);
  - leave-one-pair-out log2FC 9.5–10.5;
  - stress-adjusted 9.97;
  - in a post-hoc SPP1+-excluded myeloid pseudobulk (5 eligible pairs) log2FC 9.99, with 379–10,620 UMI in
    tumours against 0–5 in normals. So the signal is not confined to the `SPP1+` label: per-cell induction in
    other myeloids or ambient SPP1 are both possible, and C3 passed for SPP1+.

  The family p of 4e-32 (R5b), 1e-34 (R3) and 3e-24 (R9) are NB-Wald p with a dispersion borrowed across genes.
  The paired, distribution-free evidence available from 9–10 patients cannot be below 0.0039 / 0.00195 (the
  score signed-rank p in the table). The R9 Simes p is CTLA4's p alone; the R3 Simes p is CTHRC1's. These family
  p are as pre-specified in §7.3, so the verdicts stand. I checked that the BH ranks and every q-based verdict
  are unchanged even if each expression family p is replaced by its score signed-rank p (all q ≤ 0.0063; R10
  still q = 0.016).
- *Why it matters.* A referee will read "p = 1e-34 from 9 patients" and "1,000-fold SPP1" as overstated.
- *Fix.*
  - In the summary tables and template text, add beside each expression row the number of pairs in the
    predicted direction and the score signed-rank p.
  - Add one sentence per row: "family p is the pre-specified NB-Wald/Simes p; it reflects the model's dispersion
    assumptions, not 10^-30-level patient-level evidence; patient-level evidence is k/n pairs, exact p = …".
  - For R5b, add: "normal myeloid SPP1 is 0 UMI in 6/9 normals; the log2FC magnitude is not interpretable;
    direction only".
  - If shown, report the SPP1+-excluded check as a **post-hoc, nominal** annex (PI question 2).
  - Name the driving gene of each Simes p (CTHRC1 for R3; CTLA4 for R9).
- *Verify.* `aim-1.md` §4 and §7 carry these notes. No row states a fold change for SPP1 without the zero-count
  caveat.

**4. R1, the one target whose numerators were seen before amendment 3, lacks its own caveats.**
- *Location.* `scorecard_SMC.tsv` / `deviation_A3_scorecard.tsv` R1 rows (`notes` empty); `aim-1.md` §4, §7 R1
  bullet and §8 R1 ledger row; `aim-2.md` R1 rows and R12.
- *Issue.* The plan and the data attach four specific caveats to R1. None appears in R1's own row:
  1. **Blinding.** The auditor who proposed the amendment-3 rule had seen the per-sample Myofibroblast counts
     (R1 numerators) in `c3_ambient_annex_SMC.tsv` before amendment 3 (notebook: the orchestrator had not; the
     domain expert read it after the outcome). The global deviation label says "partial R1 numerators were seen"
     but does not name R1 as the affected target, nor say who had seen them.
  2. **C3 failure.** C3 failed for `Myofibroblasts` (1 of 8 evaluable samples; the only qualifying sibling was
     Pericytes).
  3. **Contamination annex.** `CONTRACTILE_ANNEX` is higher in myofibroblasts in 4 of 5 evaluable tumours.
     §7.2 R2 says this "is reported as a caveat on R1, R10 and R11", but it appears only in the R2 row.
  4. **Magnitude.** The HL of 5.07 logit is driven by near-zero normal counts (0–4 cells; 4 zero-in-one pairs),
     so its magnitude depends on the continuity correction. §6 anticipates this; the row should say it.
- *Why it matters.* R1 is reported "reproduced (A3)" with q = 0.00625, at the rank-5 BH boundary, and its
  "reproduced" status depends on the post-data relaxation decided with partial knowledge of these numerators.
- *Fix.* In `18_aim1_scorecard.py`, populate R1 `notes` (and R10/R11 for items 2–3) with:
  - "R1 numerators were seen by the auditor before amendment 3 (c6-stop-assessment §0)";
  - "C3 failed for Myofibroblasts (1/8; one-sibling comparator)";
  - "CONTRACTILE_ANNEX higher in myofibroblasts in 4/5 evaluable tumours — pericyte/smooth-muscle contamination
    caveat (§7.2 R2)";
  - "normal myofibroblast counts 0–4; magnitude depends on the continuity correction".

  Have `19_aim1_summary.py` print these in the §7 R1 bullet and the §8 ledger row, and `29_aim2_summary.py`
  print the blinding sentence beside the KUL3 R1 rows and R12.
- *Verify.* `grep -n "numerators were seen" results/summary/aim-*.md` hits the R1 bullet, the R1 ledger row and
  the KUL3 R1 / R12 rows.

**5. R10: the rule is right, the words are not.**
- *Location.* `aim-1.md` §7 R10 bullet and §8 ledger row; the R10 `notes` in the scorecard.
- *Issue.* `inconclusive (underpowered by design)` (`7.4.3-2`) is correct: row 2 (n_used 19 < 20) precedes row
  4. I recomputed ρ = 0.5748 on the same 19 tumours (permutation p 0.0112 with B = 200,000, inside the table's
  MC interval 0.0101–0.0145). Four tumours were dropped for < 20 usable stromal cells (SMC05 16, SMC18 7, SMC21
  4, SMC22 16), an outcome-independent rule fixed before the data. But the text has three problems:
  - The ledger says "too few usable **pairs**"; R10 is across tumours.
  - The q of 0.016, which would otherwise meet row 4, is not mentioned.
  - The note "at n = 23 a two-sided p < 0.05 needs |ρ| ≳ 0.42" refers to the design n. At n_used = 19 the
    threshold is ≈ 0.46.

  A reader can take the row as a null, or, from the printed q, as support.
- *Fix.* Template sentence: "R10: ρ = 0.57 (bootstrap 95 % CI 0.06–0.88), n_used 19 of 23 (4 tumours < 20
  stromal cells), BH q = 0.016. The plan pre-declares fewer than 20 usable tumours as *inconclusive (underpowered
  by design)* irrespective of p, so this is neither support for nor evidence against the target, and it is not
  a 'nominal' result. A shared sample-level yield component can move both fractions together (ledger)." Use the
  n_used-specific |ρ| threshold. Apply the same treatment to R11 (ρ 0.32, q 0.21).
- *Verify.* The R10 bullet and ledger row contain "19 of 23 tumours", "q = 0.016" and "irrespective of p".

**6. `aim-2.md` omits caveats the plan requires.**
- *Location.* `analysis/29_aim2_summary.py`; `results/summary/aim-2.md` §3 and §4.
- *Issue.* Three omissions:
  - (a) §7.0 C2 requires every should-be-absent marker that passed only by the 10-fold clause to be "reported in
    the results text". KUL3 has four: T cells *MS4A1* (rank 2, 0.077 vs 1.57 CP10K), Myeloids *CD3D* (0.119 vs
    12.6), Myeloids *EPCAM* (0.327 vs 14.7), Epithelial *COL1A1* (0.581 vs 56.7) (`c2_marker_sanity_KUL3.tsv`).
    `aim-2.md` has no caveat section (`grep -c 10-fold` = 0), while `aim-1.md` does for SMC.
  - (b) The KUL3 C4 flags (Stromal, Myeloids, T cells) are only in the table, without the caveat sentence or the
    37.5 % null-firing rate given in the decision log.
  - (c) §7.5 (amendment 2) requires that, for R3/R9, "interval overlap is a heuristic and is reported as such"
    because the score is in cohort-specific z units. Not stated next to the R3 "directionally consistent" rows.
- *Fix.* Add a "Control caveats" block to `29_aim2_summary.py` mirroring Aim 1 (C2 10-fold list, C4 flags with
  null rate), and a note on the R3 rows: "score HL in z units standardised within each cohort; interval overlap
  is a heuristic (§7.5)".
- *Verify.* `aim-2.md` lists the four KUL3 markers and carries the z-unit sentence.

## Minor (reporting, clarity)

1. **R5a note text** (`18_aim1_scorecard.py`, R5a `notes`; `aim-1.md` §5). The row note "C3 failure → not
   testable (C11e)" prints the rule although C3 **passed** for SPP1+ (21/21). With the label "label-unclear"
   beside it, this reads as a contradiction. Print "C3 passed for SPP1+ (21 evaluable samples); a C3 failure
   would have made this row not testable".
2. **R2 wording** (R2 `notes`; `aim-1.md` §5). "label-unclear" is the correct rule outcome. It should also say
   that only 5 of 10 tumours were evaluable (comparator `Stromal 1/2/3` < 20 cells in SMC04, 05, 06, 08, 09), so
   the ≥ 8 bar was unattainable. The CONTRACTILE_ANNEX sentence is the R1/R10/R11 caveat (Major 4), not
   evidence on R2's label.
3. **C3 caveat paragraph** (`aim-1.md` §3). It restates the generic consequence ("R5b becomes inconclusive …
   R5a not testable"), which does not apply to a Myofibroblasts failure. It omits that the failing sample
   (SMC20-T) had Pericytes as its only qualifying sibling. Reword for the failing population only.
4. **Stale text.** The `aim-1.md` header says "amended at `g1-plan-amend-1`" (should be amend-1, -2, -3). The
   decision-log row for script 18 says the trap file must be "newer than analysis/lib/"; the gate is
   hash-and-exit-status based since amendment 2 (M-6).
5. **R12 rendering** (`29_aim2_summary.py`). The `aim-2.md` §4 table shows `effect = 1` with an empty label.
   §7 prints "Consistency label: **** … SMC effect nan". The ledger prints "consistency label ;". Print the
   scorecard text instead: "1 of 3 directionally consistent (primary contrast) — R1: directionally consistent;
   R4: not testable; R7: not testable". The table rows themselves are correct.
6. **KUL3 p-values.** `p_exact` is printed on KUL3 composition rows (R1 border 0.03125) and GEE p in KUL3
   sensitivity rows (0.0047–0.0058). No threshold is applied (decision log). Still, add "descriptive; no test in
   KUL3 (§7.5)" to the column header or blank the column, so that 0.031 is not read as significant.
7. **KUL3 C6 status row** (`run_controls.py`, KUL3 branch). `passes = True` for a control that was not run.
   Write `NA`.
8. **Descriptive positive control.** Tip-like EC fraction is lower in tumour (HL −1.40, 6/6 pairs), the opposite
   of the brief's expectation. The domain review judged it a label-semantics issue. `aim-1.md` prints the row
   without comment. State it as a negative result.
9. **R10/R11 note** says "|ρ| ≳ 0.42 at n = 23"; use the n_used-specific value (≈ 0.46 at 19). Folded into
   Major 5.
10. **Process note.** Commit `4b16202` added intermediate versions of my `qc/stats-audit/results_r1_*.py/.log`
    while I was still working (the expression log was incomplete, and its SPP1+-excluded block had a
    column-order bug since fixed). The working-tree versions are the audited ones. Commit them as such.

## Verified OK (do not redo)

- **Amendment-3 wiring.**
  - `decide_mode` never converts a frozen failure into a pass.
  - `read_c6_status` fails closed (no C6 row or no `passes_amendment3` column → STOP).
  - `ControlState` refuses to infer C6 from the table.
  - The C6 rule function reproduces 8/8 → frozen FAIL / A3 PASS (one-sided p 0.00390625).
  - Rule ids are suffixed once.
  - `verdict_preregistered` / `verdict_status` are on every scorecard row, and `deviation` is on every
    Aim 1–2 table written after the mode decision.
  - Both summaries open with the boxed "PRE-REGISTERED RESULT: STOPPED AT CONTROL C6 — NO VERDICT ISSUED" and
    place the deviation count only beside the pre-registered "not issued".
  - No code change between the C6 run and the A3 run touches a rule.
- **Composition R1, R4, R7** (`results_r1_composition.log`, 0 mismatches over 39 fields):
  - inclusion and exclusions: R1 drops SMC05; R4 drops SMC03 and SMC05;
  - k/N with excluded labels removed; zero handling (no zero-in-both pairs; R1 has 4 zero-in-one); n_used 9 / 8
    / 10;
  - exact signed-rank p 0.00390625 / 0.3828125 / 0.001953125 (no |Δ| ties);
  - HL 5.072817 / 0.423333 / 2.465242;
  - exact Walsh intervals [4.018173, 5.988879] / [−0.232427, 1.366983] / [1.777382, 3.282846] at 0.960938 /
    0.960938 / 0.951172;
  - precision-weighted 4.861448 / 0.324861 / 2.598673;
  - GLM β 5.675172 / 0.409510 / 3.075853, identical to the table; only the count-model intervals are wrong
    (Major 2);
  - p_min, and BH over m = 8 with the §7.3 family p entries: q R1 0.00625, R7 0.00390625, R4 0.3828, R10
    0.016398, R11 0.20695, R3 1.161e-33, R5b 1.661e-31, R9 7.895e-24 — all match.
- **Expression R5b and R3 end to end** (`results_r1_expression.log`). Pseudobulk column sums equal
  `total_umi` for all 1,223 groups. Pairs: R5b drops SMC03 (3 normal myeloids); R3 drops SMC05 (16 tumour
  stromal). Genes after the filter: 8,269 / 11,274.
  - R5b *SPP1* log2FC 10.095456, SE 0.855924, p 4.15154e-32 — exact match.
  - R5b stress-adjusted 9.97107 (p 3.473e-23) — exact match.
  - R3 all five genes match to ≤ 1e-4 relative in the main model; the stress model differs at the 4th–5th
    significant digit (PyDESeq2 optimiser noise).
  - Set rule 5/5 up, 0 down. Simes 1.466e-34 (table 1.451e-34). Stress rule 4/5 up, mean adjusted log2FC 3.72 >
    0.
  - Score HL 1.552043 [1.115128, 1.970946] at 0.960938, 9/9 positive — exact match.
- **Every verdict against its precedence list.**
  - R1 and R7: 7.4.1-4 (n_used ≥ 9, q < 0.05, interval excludes 0, three signs agree).
  - R4: 7.4.1-2 (n_used 8 < 9; p_min 0.0078 > 0.00625).
  - R3, R5b, R9: 7.4.2-4 (≥ 7 pairs; no control failed — C3 SPP1+ passed for R5b; family q < 0.05; set rule
    met; HL > 0; stress rule met).
  - R10 and R11: 7.4.3-2 (n_used 19 < 20; the computed p enters BH as §7.3 requires). R11 gate passed (FAP
    statistic).
  - R2: 7.4.4-4 (4 supporting; 1 of 5 contributing against, so not a majority).
  - R5a: 7.4.4-4 (7 of 10; 2 of 9 against).
  - R8: 7.4.4-2 (6/6 up, FOXP3/IKZF2 included; 13 complete samples ≥ 7).
  - R6: not testable.
- **KUL3.**
  - Labels need all 5 core / 6 border pairs (`kul3_thresholds_met`). R4, R7 and R5b core (4 pairs) and R9 core
    (2) are correctly *not testable*.
  - R1 and R3 are directionally consistent in both contrasts (same sign and overlapping intervals; R1 core level
    0.9375 is the n = 5 maximum).
  - R12 = "1 of 3 … R1 consistent; R4, R7 not testable" in the scorecard (D18).
  - No q column, no "replicated". Core and border are never pooled.
  - Counts: 4 consistent / 0 not consistent / 0 inconclusive / 8 not testable — correct.
- **Controls stated in `aim-1.md`.** C2 10-fold-only list for SMC (MS4A1/T 0.0245 vs 0.727; CD3D/Myeloids 0.210
  vs 12.8; EPCAM/Myeloids 0.315 vs 13.9) matches `c2_marker_sanity_SMC.tsv`. C3 Myofibroblasts 1/8. C4 flags
  Epithelial, Stromal, T cells and ALL. C5 Anti-inflammatory.
- **R9 plausibility.** The CTLA4 gain in CD8+ pseudobulks (median CP10K 0.71 tumour vs 0.05 normal) is not Treg
  carry-over: FOXP3/CTLA4 ≈ 0.00–0.13 in CD8 against 0.45–1.68 in the same tumours' Treg pseudobulks
  (`results_r1_misc.log`).
- **Trap gate.** `trap_status.tsv`: proportions, de, de_from_cells, count_model and roundtrip all PASSED, exit
  0, hash `9ff119b0…`, accepted by scripts 18 and 28 (logs). The baseline was locked at `d1103c6`
  (`tests/baseline/manifest.json`). One regression test exists (`test_regression_c8_rule.py`); Major 2 needs a
  new one. No cross-model review file exists.

## Questions for the PI

1. **Pre-registered file (Major 1).** In deviation mode, should `reproduction_scorecard.tsv` hold only
   "not issued (C6 STOP)" (recommended), or should it not be written at all, leaving `deviation_A3_scorecard.tsv`
   as the only scorecard?
2. **SPP1+-excluded check (Major 3).** It is not in the plan. Show it as a post-hoc, nominal annex (5 eligible
   pairs; log2FC 9.99 with normals at 0–5 UMI), or keep it in the audit only? I recommend the annex, labelled
   post hoc, because it answers the obvious "is R5b just the SPP1+ label?" objection: no, SPP1 is also high in
   non-SPP1+ tumour myeloids.
3. **Count-model fix (Major 2).** It changes printed intervals in the locked baseline but no verdict. Do you
   accept a re-run with a new baseline and a decision-log entry, rather than a plan amendment? I consider no
   amendment necessary: the plan specifies quasi-binomial X²/df, and the code did not implement it.

Changes confirmed: 2026-12-19 — Major 1–6 and Minor 1–10 re-checked on HEAD a2e244b (scorecard split, count-model CIs = audited corrected values, caveats, post-hoc labelling, numbers identical row by row; 324 tests pass); residual wording items carried to round-2.md R1–R5
