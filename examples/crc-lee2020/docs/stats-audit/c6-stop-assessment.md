# Statistical assessment — 2026-12-19 — C6 STOP after the first controls run (script 10, SMC)

Scope: `results/tables/c6_colonocyte_SMC.tsv`, `c6_summary_SMC.tsv`, `controls_status_SMC.tsv`, `c2_*_SMC.tsv`,
`c3_*_SMC.tsv`, `c4_summary_SMC.tsv`, `c5_*_SMC.tsv`, `data/processed/sample_sheet.tsv`; code
`analysis/lib/controls_bio.py` (`eligible_pairs_for`, `c6_decision`, `c6_colonocyte`); plan §7.0 C6, §9 risk 1;
`config: controls.C6_*`. HEAD `7ab8c9d`; tables from script 10 are untracked. Descriptive check (control
quantity only):
`python -I qc/stats-audit/c6_stop_descriptive.py > qc/stats-audit/c6_stop_descriptive.log`. It reads only
the `Cell_type = Epithelial cells` pseudobulks of the 20 matched SMC samples and the 7 `COLONOCYTE_TERMINAL`
genes. No script 11–29 was run, and plan, config and code were not edited.

Recommendation: **(A + declared deviation analysis).** The pre-registered result is "stopped at C6". If the PI
wants the targets computed, they go in a separately labelled, post-data deviation analysis under amendment 3
(rule in §3B). They are never merged into the pre-registered scorecard.

## 0. Blinding disclosure (must be recorded before the PI decides)

`c3_ambient_annex_SMC.tsv` carries `n_cells` of each population pseudobulk per sample. For `Myofibroblasts` these
are R1 numerators (k), and the sample sheet holds the denominators. Reading that table for C3, as asked, I saw
the Myofibroblast cell counts per sample. **That is partial knowledge of the R1 outcome.** I did not look at the
`SPP1+` or `Regulatory T cells` rows (R4, R7 numerators). The coordinator's summary ("1 of 8 evaluable samples
failing") suggests the same table was read by others. Consequences:

1. Any decision taken now to unlock verdicts is taken by people with partial outcome knowledge of a primary
   target. This is the main integrity cost of option B.
2. Design note for the record: the C3 annex is by construction a composition-numerator table. It should have
   been reviewed only by someone kept blind to targets, or with its `n_cells` column withheld.

The notebook should record who has read `c3_ambient_annex_SMC.tsv`.

## 1. Verification of the C6 computation

- **The 8/8 is real and reproducible.** I recomputed C6 independently from the pseudobulk counts. The z-scores
  over the eligible pairs' epithelial pseudobulks reproduce `c6_colonocyte_SMC.tsv` exactly: differences
  −0.827 to −2.070 z, all 8 negative. It is not a code artefact.
- **Per gene, the direction is near-unanimous.** In 8 of the 10 pairs, all 7 colonocyte genes are lower in the
  tumour pseudobulk; in SMC01 and SMC08 it is 6 of 7. Tumour scores sit at a floor (−0.66 to −0.88: *CA1*,
  *GUCA2B*, *AQP8* almost absent), and normal scores vary (+0.02 to +1.48). This is the expected biology.
- **Exact tests.** 8/8 down: sign test p = 0.0078 two-sided (0.0039 one-sided). For comparison, the frozen pass
  bar 8/10 corresponds to p = 0.109 two-sided (0.055 one-sided). **The observed evidence is about 14 times
  stronger than the minimum the frozen rule would have accepted at n = 10.**
- **Why two pairs were unusable.** SMC05-T has 13 epithelial cells (660 cells in the sample, 2.0 % epithelial).
  SMC08-N has 18. Both fall under the frozen 20-cell pseudobulk minimum. That minimum and `C6_min_n_used: 9`
  predate amendment 2; amendment 2 changed only the z-scope, which does not affect eligibility.
- **The two excluded pairs, descriptively** (sub-threshold, *not* C6 evidence): SMC05 diff −2.14 and SMC08 −1.34
  on the frozen scale (−2.02 and −1.33 with z over all 10 pairs). Both are lower in tumour, 7/7 and 6/7 genes.
  All 10 declared pairs point the same way. These two values rest on 13 and 18 cells (0.09 M and 0.14 M UMI). They
  can only show that nothing contradicts the pattern; they cannot be used to pass C6.
- **Evidence on the condition mapping, from the control tables and the sample sheet.**
  - `frac_cells_with_CMS_subtype` (CMS1–4 labels exist only in tumour) is > 0 in all 10 matched tumours
    (0.020–0.498) and exactly 0 in all 10 normals. Every `Class` label agrees with the authors' own tumour-only
    annotation, including SMC05-T.
  - C8 is concordant in all 10 SMC pairs.
  - C1 shows no join mismatches.
  - C2 passes for every compartment.
  - Caveat: the CMS evidence is partly circular, since CMS labels are given to tumour cells (plan §7.0 already
    says so). It does rule out a swapped or shuffled `Class` column.
- **Conclusion.** C6 failed on its usability clause, not its direction clause. No evidence points to a broken
  pipeline, label join or sample–condition mapping.

## 2. What the frozen plan requires, and what the STOP protects against

- **Literal requirement.** C6: "If fewer than 10 epithelial pairs pass the thresholds, the rule is
  `n_pairs_down >= ceil(0.8 * n_used)` and requires `n_used >= 9`; at `n_used <= 8` C6 cannot pass and the STOP
  fires" → **STOP all biology** (§7.0). §9 risk 1 says: "treat as a condition-mapping or pipeline error, re-check
  `Class`, and report a failed reproduction attempt if unresolved". The `Class` re-check has been done (§1) and is
  clean, but nothing is "resolved": the bar fails by design whatever the direction. **Read literally, the plan
  requires no Aim 1 or Aim 2 verdict, no reading of any target table, and a report of a stopped reproduction
  attempt.**
- **What the STOP is for.** §7.0 and the domain brief describe it as a positive control. A failure "means the
  pipeline, the label join or the sample–condition mapping is broken". `C6_min_n_used: 9` came from my round-2
  Minor 6. Its intent was that C6 must not pass on a thin, weak sign count (at n_used = 8 the 0.8 rule would
  accept 7/8). It was not meant to fire when every usable pair agrees.
- **Does the evidence address that purpose? Yes, fully.**
  - A swapped or shuffled `Class` would produce mixed signs. 8/8, with 6–7 of 7 genes per pair, gives p = 0.0078.
  - Independent checks of mapping (CMS presence, C8) and of the join (C1, C2) all pass.
  - The usability bar failed for a reason unrelated to what the control tests: two samples have fewer than 20
    epithelial cells.
  - In hindsight, the frozen bar was miscalibrated. It put a minimum on `n_used` where a minimum on evidential
    strength was needed. This is a flaw in my round-2 recommendation, and the record should say so.

## 3. Options and their costs to inferential integrity

### (A) Honour the STOP literally

No target table is computed or read. The worked example reports a stopped reproduction with the control tables,
the 8/8 direction, the usability reason and this assessment.

- **Cost.** No biological result at all, although the stop was triggered by a miscalibrated usability clause
  rather than by any doubt about the pipeline.
- **Integrity.** Maximal. The pre-registration did exactly what it promised.
- **May claim.**
  - C1, C2 and C8 passed.
  - C6's direction was 8/8 among usable pairs, but C6 failed its frozen usability bar.
  - The reproduction was stopped by a pre-registered rule.
  - The bar was miscalibrated (auditor's own error).
- **May NOT claim.** Anything about any target, including R1. The partially seen Myofibroblast counts must not be
  reported or alluded to.

### (B) Post-data amendment 3 to the C6 usability bar

**The rule I would defend** replaces the `n_used >= 9` clause by an evidential clause no weaker than the frozen
8/10 bar:

```
If fewer than 10 epithelial pairs are usable, C6 passes iff
  n_used >= 8 (at least 80 % of the 10 declared pairs are checked)
  and n_pairs_down >= ceil(0.8 * n_used)
  and the exact one-sided sign-test p of n_pairs_down out of n_used <= 0.0547
      (= P(X >= 8 | n = 10, 0.5), the evidential strength of the frozen 8/10 pass bar).
At n_used = 8 this requires >= 7 of 8 (p = 0.035); at n_used = 9, >= 8 of 9 (unchanged from the frozen rule).
config: C6_min_n_used: 8; C6_max_sign_test_p_one_sided: 0.0547 (amendment 3, post-data)
```

- **Invariance.** 8/8 passes under every rule with a minimum `n_used` ≤ 8 and any fraction up to 1.0
  (unanimity), and under any sign-test bound ≥ 0.0039. The control's *conclusion* therefore does not depend on
  the parameters.
- **What is post hoc.** The *decision to admit n_used = 8 at all* was made after seeing n_used = 8. Honesty
  requires saying exactly that.
- **Mandatory labelling.** Every downstream number and label carries it:
  - a scorecard column `deviation = "post-data amendment 3 to STOP control C6 (usability bar), made after C6
    and partial R1 numerators were seen"`;
  - a `verdict_rule_id` suffix `-A3`;
  - the pre-registered headline count reported as "not issued (C6 STOP)";
  - the deviation-analysis count reported only beside it, never instead of it.
- Tag `g1-plan-amend-3`, PI sign-off and a §14 row are required. KUL3 (Aim 2) inherits the same label, because
  its consistency labels are anchored to the SMC run.
- **May NOT claim.**
  - "Pre-registered reproduction" of anything.
  - That C6 "passed" without "under amendment 3".
  - A count of reproduced targets without the qualifier.
  - The SMC05/SMC08 descriptive scores as evidence.
- **Cost.**
  - A STOP control was relaxed after its result was known.
  - The relaxation was decided by a team that had partially seen R1 counts (§0).
  - Even with a parameter-invariant control result, a referee may reasonably read the verdicts as
    researcher-degree-of-freedom affected.

### (C) What I recommend: A as the record, B only as a clearly separate deviation analysis

1. The study's **pre-registered result is (A)**: stopped at C6, with the full control record. This stands in
   `RESULTS-SUMMARY.md`, the scorecard headline and the abstract whatever else is done.
2. If, and only if, the PI decides the worked example should also show the biology, the analysis proceeds under
   **amendment 3 (rule above)**. All Aim 1–2 outputs go into a separately named deliverable, e.g.
   `results/tables/deviation_A3_scorecard.tsv` and a section "Deviation analysis (post-data)". The labelling of
   (B) applies, plus the §0 disclosure.
3. The amendment is written and tagged **before** any further target table is computed. No other rule may be
   changed in the same step.
4. **Rejected alternative: "epithelial-independent targets only".** C6 is a pipeline and mapping control. Had it
   genuinely failed, it would cast doubt on every target, not only epithelial ones. Since it did not genuinely
   fail, excluding epithelial targets addresses nothing. (No confirmatory target uses the epithelium anyway.)
5. **Rejected alternative: lowering the 20-cell pseudobulk minimum** to admit SMC05 and SMC08. That changes a
   plan-wide threshold that also governs every expression target, which is a larger post-hoc change.

Why A+C rather than B alone: it keeps the pre-registered answer intact and visible, which is the point of a
public worked example. It still lets readers see, with full labelling, what the data show once a demonstrably
miscalibrated bar is replaced by an evidential one. Why not A alone: the stop is caused by an error in the bar,
not by any doubt C6 was designed to raise. Whether that justifies a labelled deviation analysis is the PI's call.
Either choice is defensible; B without A is not.

## 4. The other control results under the frozen rules (whatever is decided on C6)

| Control | Result | Targets touched (frozen rules) | Effect |
|---|---|---|---|
| **C2** | Passes for all compartments. Three should-be-absent markers passed **by the 10-fold clause only** (amendment 2, pre-outcome): T cells *MS4A1* (rank 2, 0.024 vs B cells 0.727 CP10K, 30×); Myeloids *CD3D* (rank 2, 61×) and *EPCAM* (rank 2, 44×) | None blocked | Must be stated in the results text (§7.0 C2). Under the literal pre-amendment rank rule, T cells and Myeloids would have failed C2. This is the artefact predicted in `plan_amend2_c2_fragility.log`. The completion was fixed before any C2 value existed |
| **C3 Myofibroblasts** | Fails: 1 of 8 evaluable samples (SMC20-T, a tumour-only sample). `ambient_epi` 0.713 > the maximum sibling 0.687, and support 0.897 < sibling median 1.257. The **only qualifying sibling was Pericytes**, whose contractile genes are expected to exceed myofibroblasts' | Frozen consequences name only R5b, R5a (SPP1+) and Aim 3c rows. No confirmatory or annotation-sanity label changes: R1 is composition (unaffected), R3 is all-stromal, and R2's not-testable clause names only SPP1+. **Aim 3c rows with `Myofibroblasts` as sender or receiver become descriptive** | Report as a caveat on R2 and on the R11 FAP gate, which are expression comparisons involving Myofibroblasts but are not linked to C3 in the frozen text, so no label change. Note the one-sibling comparator weakness; no rule change |
| **C3 SPP1+, Regulatory T cells** | Pass (21 and 26 evaluable samples) | R5b and R5a not blocked | — |
| **C4** | Flags Epithelial, Stromal (HL −1.04 z, 9/9 one sign), T cells and ALL. Myeloids not flagged | Non-gating. `c4_flag = TRUE` caveat on the expression rows of Stromal (R3, R2) and T cells (R9, R8). Myeloid rows (R5a, R5b) unflagged. The Aim 3c IL1B–IL1R1 rule keys on the **Myeloid** flag, which is FALSE, so that pair is not forced inconclusive | No verdict changes. The stress-adjusted models run unconditionally as planned. No claim that stress does not differ (§10 limitation 11) |
| **C5 Anti-inflammatory** | Fails (0 patients in both classes; the label does not exist in SMC) | R6 is *not testable* in SMC, exactly as pre-declared (§7.2); R6 is exploratory, in KUL3 only | None. All other C5 populations pass (e.g. Myofibroblasts are present in 6 normals) |
| **C6** | Fails (usability; §1–3) | **STOP all biology**, including Aim 2 and Aim 3 | §3 |

## Questions for the PI

1. Choose (A) alone, or (A) plus a labelled deviation analysis under amendment 3 (my recommendation is (C)).
   B without A is not acceptable.
2. If amendment 3 is chosen, do you accept the evidential rule in §3B (n_used ≥ 8 with exact one-sided sign
   p ≤ 0.0547), or prefer unanimity at n_used = 8? Either gives the same result for these data.
3. Please have the notebook record who has read `c3_ambient_annex_SMC.tsv`. Its `n_cells` column is a composition
   numerator for R1, R4 and R7.
