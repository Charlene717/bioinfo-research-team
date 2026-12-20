# Statistical audit — 2026-12-19 — round 3 (plan audit, paragraph-level re-check before G1)

Scope: the round-3 changes only — `git diff HEAD~1 -- docs/study-plan.md config/config.yaml` on commit `94d3913`
("Study plan round 3"), read against `docs/stats-audit/plan-round-2.md` (Critical 1, Major 1–3, 11 Minor),
`docs/study-plan-changelog.md` (round-3 rows), `qc/stats-audit/plan_r2_sims.log` (run by the orchestrator in the
project environment) and `tools/check-gates.sh` (verdict parser). Plan sections re-read in full: §3, §6, §7.0,
§7.2, §7.3, §7.4.1–7.4.4, §7.5, §7.6 (3a–3c wording), §8, §9, §10 column list and limitations 10–11, §11 tasks 8 and
10 and the questions put to the biostatistician, §12 P9–P10, §14 r3 rows. Working tree clean; tag
`g1-plan-approved` absent (correct before PI sign-off). **No expression data were read.**
Verification script: `qc/stats-audit/plan_r3_checks.py` (seed 20240101, synthetic numbers only), run in this session
with `python3 -I qc/stats-audit/plan_r3_checks.py > qc/stats-audit/plan_r3_checks.log`; results quoted below.

Verdict: APPROVE WITH CHANGES

Every round-2 Critical and Major item is resolved in the plan text **and** in the config. Walking all 11 targets
through their precedence lists finds no outcome with two verdicts that changes a family p or a confirmatory label, and
one literal-text hole (an estimate of exactly 0 in the count/weighted model, §7.4.1 row 5) whose fix is already implied
by the plan's own sentence. The remaining items (C-list below) are wording conflicts, one config rounding bug, and
under-specified details of controls and annotation-sanity rows. For each one this audit gives the **exact** rule, so
the analyst can apply it without any choice left. None of them needs a decision made after seeing data.

**Condition on the tag (important).** `tools/check-gates.sh` lets G1 pass on any APPROVE-class plan verdict without
checking for a `Changes confirmed` line. Conditions C1–C14 therefore have to be **written into `docs/study-plan.md` /
`config/config.yaml` in the commit that receives `g1-plan-approved`**. Otherwise the frozen plan would still contain
the gaps, and only this audit file would close them. The orchestrator should add the confirmation line to this file
before tagging.

---

## Pass-1 blind reading (what the round-3 plan will mechanically produce)

1. **Composition R1, R4, R7.** `n_used` is counted after zero-in-both pairs are dropped. The screen
   `p_min_attainable > 0.05/m` coincides with `n_used ≤ 8`, so every eligible target can reach BH rank 1 alone
   (re-derived: p_min = 0.0039 at n = 9, 0.0020 at n = 10, both < 0.00625; 0.0078 at n = 8 fails the screen;
   `plan_r3_checks.log` §1). R4 will most likely be *inconclusive (underpowered by design)*. The count model will be
   the fixed-effects GLM in about 95 % of R4-like datasets and the MH fallback otherwise.
2. **Expression R3, R5b, R9.** The family p is now named. Simes for R3/R9 is numerically the same as the minimum
   within-set BH q (§3 below). The 7/10 bar is consistent across §7.2, §7.4.2 and config. The verdict can only be
   changed by the stress-adjusted model, through *inconclusive (stress-sensitive)*.
3. **Correlation R10, R11.** Operable: n ≥ 20 of 23, permutation p, numeric gate, and m stays 8 when the gate fails.
   At n = 23 only |ρ| ≳ 0.42 can be detected.
4. **C4** is a flag that changes no verdict. Its null firing rate is about 11–21 % in SMC (log Part A) and 37.5 % in
   KUL3 core (n = 5, sign rule alone; `plan_r3_checks.log` §5), so the KUL3 flag is close to uninformative. That does
   no harm, because KUL3 issues no verdict.
5. **Main remaining weakness:** the gates and labels around the edges — C3 aggregation across samples, C8 STOP versus
   row 3, the R11 gate fraction in config, and how R2/R5a/R8 are counted — rather than the primary machinery.

---

## Pre-registration check

- `g1-plan-approved` does not exist, so no diff against a tag is possible. This is the expected state before G1.
- Round-3 diff (`94d3913` vs `a05156e`): `docs/study-plan.md` +/− 606 lines, `config/config.yaml` +136, the new
  `docs/study-plan-changelog.md`, and an orchestrator notebook entry. Every config key that round 2 asked for is
  present (table below). The config header now requires a §14 row, a changelog row and a `g1-plan-amend-<n>` tag for
  any later edit.
- The changelog's "Declined" row lists two deviations from the round-2 text: the transform-over-estimator tie-break,
  and control lists split by target type. Both are assessed below (Q(a); condition C4).

---

## 1. Status of round-2 findings (verified in plan text and config, not from the changelog)

| ID | Status | Where verified (plan / config) | Residual |
|---|---|---|---|
| **Critical 1** — five targets without an operable rule | **Resolved** | §7.3 item 1 family-p table; §7.4.2, §7.4.3; §7.2 R11 gate; config `de.family_p`, `de.gene_set_rule_R9`, `de.not_reproduced_log2fc_margin`, `stats.families.m_fixed/untested_p`, `stats.spearman.min_n_used/p_method/n_permutations`, `stats.R11_gate` | C6 (R10/R11 below 20: tested or p = 1), C7 (two-sided permutation p), C8 (gate fraction rounding), C9 (NA genes) |
| **Major 1** — composition rule gaps | **Resolved** | §6 usable-pair bar; §7.3 item 4; §7.4.1 rows 1–8 and the zero-sign sentence; config `usable_pairs_counted_after_zero_drop`, `p_min_screen`, `verdict_precedence`, `zero_estimate_has_no_sign` | C1 (row-5 zero-sign hole), C2 (§3 "not testable" at n_used ≤ 4 vs row 2), C3 (C8 STOP vs row 3) |
| **Major 2** — count model | **Resolved** | §3; §7.2 co-primary row; §6 confounder table; §9 risk 4; §11 task 10 MH trap case; config `stats.count_model` (implementation, scale X2, t_df_resid, drop_zero_both, usable_if, fallback, fit_for_all, report_column); `trigger_zero_count_members` deleted | Minor wording only: §7.2 Sensitivity 5 still says "secondary to the GLMM" (C14) |
| **Major 3** — C4 | **Resolved** | §7.0 C4 row and preamble; §6 confounder table; §7.2 stress-adjusted bullet; §7.4.2 row 5; §9 risk 3; §10 Fig. 4 and limitation 11; config `C4_gating: false`, `C4_flag_*`, `de.stress_sensitivity`; equivalence keys deleted | C10 (stress-adjusted fit failure); optional O1 (R5b vs R3/R9 asymmetry) |
| Minor 1 — interval level rule | **Resolved** | §3, §7.2, §7.5; config `interval_level_rule`, `attained_ci_level` n5–n10 | All six levels re-derived by enumeration (`plan_r3_checks.log` §1): 0.9375 / 0.9688 / 0.9531 / 0.9609 / 0.9609 / 0.9512 — match |
| Minor 2 — precision weight | **Resolved** | §7.2 precision row; config `precision_weights`, `precision_weights_drop_zero_both` | — |
| Minor 3 — annotation-sanity family | **Partly** | §7.3 item 2 (no family BH); §7.4.4 (*label-unclear* added); §7.2 R2/R5a sample sets; config `annotation_sanity_bars` | C11: "supporting" is defined only as a necessary condition; R5a "support genes elevated" is not numeric; R8's sample set and its KUL3 rule are undefined; R5a under a C3 failure gets two labels |
| Minor 4 — no BH in KUL3 | **Resolved** | §7.3 item 1; config `families.computed_for_cohorts: [SMC]`, `pairs_required_consistency_kul3(_border)` | — |
| Minor 5 — C3 support sets / percentile | **Partly** | §7.0 C3; config `C3_support_sets`, `C3_ambient_epi_rule` | C5: the column inequality still reads `ambient_epi_pctile > 90`, which is not the same as "exceeds the maximum" when there are < 10 siblings; how per-sample results combine into a target-level pass/fail is unstated |
| Minor 6 — C6 denominator | **Resolved** | §7.0 C6; config `C6_fraction_rule`, `C6_min_n_used` | — |
| Minor 7 — one trend test | **Resolved** | §7.6 3b; config `trend_test.method: page_L` | — |
| Minor 8 — implementation details | **Resolved** | §7.2 PyDESeq2 bullets, Sensitivity 5; config `refit_cooks`, `lfc_shrinkage_for_inference` | — |
| Minor 9 — `[CITATION NEEDED]` | **Resolved (accepted unverified)** | §7.1 last bullet; §10 limitation 10; §14 r3 row; config comment | The statistics do not depend on these citations |
| Minor 10 — exploratory wording | **Resolved** | §7.3 item 3; §7.6 3a, 3c; config `ci_used_for_verdict` comment, `aim3c_support_rule` | — |
| Minor 11 — zero sign / Aim 2 boundaries | **Resolved** | §7.5 | C12: R10/R11 have no KUL3 exact interval — label not defined |

Config spot-check of round-2 requested keys (all present, values equal to the plan): `m_fixed: 8`, `untested_p: 1.0`,
`min_n_used: 20`, `n_permutations: 10000`, `permutation_seed: 20240101`, `not_reproduced_log2fc_margin: 0.585`,
`gene_set_rule_R9`, `family_p` (R5b/R3/R9), `refit_cooks: false`, `C4_gating: false`, `C4_flag_hl_abs: 0.5`,
`C4_flag_majority_fraction: 0.8`, `C6_fraction_rule: 0.8`, `C6_min_n_used: 9`, `trend_test.method: page_L`,
`attained_ci_level` n5–n10. **One value disagrees with the plan:** `R11_gate.min_fraction_of_tumours: 0.6667`
(see C8).

---

## 2. Precedence walk — exactly one verdict per outcome?

Notation: HL = Hodges–Lehmann estimate (sign s₀); W = precision-weighted estimate; C = count-model estimate (GLM or
MH); I = exact interval; "pred" = predicted (positive) direction.

### 2.1 Composition R1, R4, R7 (§7.4.1)

| Outcome | Row that fires | Unique? |
|---|---|---|
| Label absent / C5 fails | 1 not testable | yes |
| n_used ≤ 8 (incl. 10 passing pairs with 2 zero-in-both; incl. 8 pairs with I excluding 0 in the opposite direction) | 2 underpowered by design | yes (round-2 overlap closed by precedence) |
| n_used ≤ 4 in SMC | row 2 by §7.4.1, but §3 says *not testable* | **two labels** → C2 (both enter BH at p = 1, so no other target is affected) |
| C2 failed for the compartment | 3 control failed | yes |
| C8 failed | §7.0 says STOP; row 3 says control failed | **conflict** → C3 (resolved before any biology is read, so no outcome-dependent choice) |
| pred, q < 0.05, I excludes 0, W and C agree | 4 reproduced | yes |
| Same, but I lies entirely inside (0, 0.5) | 4 reproduced (row 4 precedes 6a) | yes. Practically unreachable at n = 10 (median width 1.39); optional note O2 |
| pred, q < 0.05, I excludes 0, C disagrees (W either) | 5 transform-sensitive | yes (tie-break, Q(a)) |
| pred, q < 0.05, I excludes 0, only W disagrees | 5 estimator-sensitive | yes |
| pred, q < 0.05, I excludes 0, **W or C exactly 0** (incl. MH with num = den) | Row 4 fails (zero has no sign). Row 5 literally needs a sign that "disagrees". Rows 6–8 do not match (I excludes 0, q < 0.05) | **no verdict under the literal text** → C1 |
| Opposite, I excludes 0, W and C agree | 6b not reproduced | yes |
| Opposite, I excludes 0, a sign disagrees | 5 (before 6a even if I ⊂ (−0.5, 0)) | yes; optional note O3 |
| I contains 0 and I ⊂ (−0.5, 0.5), any W/C signs | 6a not reproduced (row 5 not reachable: neither row-4 nor row-6b conditions hold) | yes — round-2 overlap closed |
| pred, I excludes 0, q ≥ 0.05 (round-2 case: n = 10, p = 0.02, q = 0.08, I = (0.1, 1.3)) | 7 nominal only | yes (§11 task 8 test case) |
| pred, I excludes 0, q ≥ 0.05, I ⊂ (0, 0.5) | 6a not reproduced | yes |
| I = (−0.3, 1.2) (round-2 ambiguity) | 8 underpowered | yes — "entirely inside (−0.5, +0.5)" is now unambiguous |
| HL exactly 0 | I contains 0 → 6a or 8 | yes |
| Tie fallback (sign-flip p) with p < 0.05 but I containing 0 | 6a or 8 | yes (I re-checked that p < 0.05 ⇔ I excludes 0 for untied data at n = 9 and 10: T ≤ 5 / T ≤ 8) |

### 2.2 Expression R3, R5b, R9 (§7.4.2)

| Outcome | Row | Unique? |
|---|---|---|
| Population/comparator absent, C5 fails | 1 | yes |
| < 7 complete pairs | 2 (enters BH at p = 1) | yes |
| C3 failed (R5b) | 3 | yes, once C5 fixes how samples are combined. The R3/R9 clause is vacuous: neither is about `Myofibroblasts` or `Regulatory T cells` → C4 |
| C2 failed for the compartment / C8 failed | §7.0 and §9 risk 2 say control failed; the list's row 3 names only C3 | **outcome stated outside the list** → C4 |
| Family q < 0.05, set rule met, score HL same sign (R3/R9) / SPP1 LFC > 0 (R5b); stress-adjusted also meets the rule | 4 reproduced | yes |
| Same, but stress-adjusted fails the set rule or reverses sign | 5 stress-sensitive | yes. If the adjusted fit fails or returns NA → C10 |
| Family q < 0.05 but set rule not met (e.g. one gene drives Simes) | 6 if its clauses hold, else 7 | yes |
| ≥ half the set significantly down (R3 ≥ 3/5, R9 ≥ 2/3, R5b SPP1 p < 0.05 and down) | 6 | yes |
| All set-gene Wald intervals inside ±0.585 | 6 (row 4 wins if ≥ 3 genes are also significant) | yes |
| A set gene NA (filtered or not estimable) | Simes/BH k and R5b's family p undefined | **ambiguous** → C9 |
| Score HL exactly 0 (R3/R9) | Row 4 fails; 6 or 7 | yes. State the zero-sign rule globally → C1 |

### 2.3 Correlation R10, R11 (§7.4.3)

| Outcome | Row | Unique? |
|---|---|---|
| R11 gate fails (any n_used) | 1, p = 1 in BH | yes. Boundary at n divisible by 3 → C8 |
| n_used < 20 | 2 | label unique, **but whether its p enters BH (computed p or 1) is not stated**, and that changes the other targets' q → C6 |
| C2 failed for either parent compartment | 3 | yes |
| ρ > 0, q < 0.05 | 4 | yes |
| ρ < 0, p < 0.05 | 5 | yes |
| ρ > 0, q ≥ 0.05; ρ < 0, p ≥ 0.05; ρ = 0 | 6 | yes (no "nominal only" label here, unlike §7.4.1 — presentational) |
| Definition of "two-sided" | not stated | → C7 |

### 2.4 Annotation-sanity R2, R5a, R8 (§7.4.4)

| Outcome | Row | Unique? |
|---|---|---|
| Absent / C5 / R8 < 7 complete pairs | 1 | yes |
| Rule met | 2 | Yes for R8. For R2/R5a "supporting" is defined only as a necessary condition ("only if the tumour sample supports it"), and R5a's "support genes elevated" is not numeric → C11 |
| R8 rule met **and** ≥ 2 genes significantly down | 2 (precedence) | yes |
| Rule not met, direction against | 3 | yes |
| Else | 4 label-unclear | yes |
| C3 fails for `SPP1+` (R5a) | §9 risk 3 says *inconclusive (control failed)*, a label that is not in the §7.4.4 vocabulary; §7.4.4 gives a label-* verdict | **two labels** → C11 |
| R8 in KUL3 (no significance criterion) | no per-sample criterion defined | **no verdict** → C11 |

**Summary of the walk.** Two-verdict cases: SMC n_used ≤ 4 (label only), C8 STOP versus row 3, and R5a under a C3
failure. No-verdict or undefined cases: the §7.4.1 row-5 zero-sign hole, R8 in KUL3, and the R10/R11 BH entry below
n = 20. None makes the rules incoherent, and each has a single fix that follows from text already in the plan
(conditions below).

---

## Critical (invalidates a claim)

None.

## Major (weakens a claim / likely referee objection)

None. Round 2's Critical 1 and Majors 1–3 are resolved. Every residual below can be honoured with the exact text given,
so no choice is left to make after unblinding.

## Minor — conditions the analyst must honour (written into plan/config in the tagged commit)

**C1. Zero-sign hole in §7.4.1 row 5; make the zero rule global.** In row 5 replace "a sign disagrees" with "a
sign **fails to agree** with the sign of HL (disagreeing, or an estimate of exactly 0, including an MH estimate with
equal numerator and denominator)". In the §7.4 preamble, state "an estimate of exactly 0 has no sign" once for all four
lists. In row 8, replace "Everything else: the interval contains 0 and extends beyond…" with "**Everything else**
(typically: …)". The description becomes an example, not a condition, so row 8 is a true catch-all. In §7.4.2 row 4,
write "the same sign as the predicted (positive) direction". *Verify:* the §11 task-8 grid includes C = 0 and W = 0
cases and returns exactly one verdict.

**C2. §3 "not testable at n_used ≤ 4" applies to KUL3 only.** Change §3 to read: "In KUL3 at n_used ≤ 4 no useful
interval exists and the consistency label is *not testable* (§7.5); in SMC every n_used < 9 is governed by §7.4.1 row
2". *Verify:* grep §3, §6 and §7.4.1 for one label per n_used band.

**C3. C8 failure.** Add to §7.0 C8: "If a pair remains discordant after re-deriving the pairing from the annotation
table, **the pair is not dropped**: every paired target (composition and expression) receives *inconclusive (control
failed)* under §7.4.1 row 3 / §7.4.2 row 3. A sensitivity analysis without the pair may be reported with nominal p
only." C8 runs before any biology is read, so this rule only closes a data-handling choice. *Verify:* §7.0 C8, §7.4.1
row 3 and §9 risk 1 say the same thing.

**C4. Expression row 3 control list.** Change §7.4.2 row 3 to "C2 failed for the compartment, or C8 failed, or C3
failed for `SPP1+` (R5b only)". Delete the vacuous "and R3/R9 where the claim is about `Myofibroblasts` / `Regulatory
T cells`" (R3 is all `Stromal cells`, R9 is `CD8+ T cells`). Update the config comment
`inconclusive_control_failed # C3 where required` to match. The outcome is already set by §7.0 C2 and §9 risk 2, so
this change only puts it in the list the generator reads.

**C5. C3 column rule and aggregation across samples.** (i) Replace the inequality `ambient_epi_pctile > 90` with
`ambient_epi > max(sibling ambient_epi)` (with ≤ 9 siblings, an interpolated 90th percentile is below the maximum, so
the two rules differ). (ii) Add: "C3 is evaluated in every sample whose population pseudobulk has ≥ 20 cells; **the
population fails C3 in a cohort if it fails in any evaluable sample**. The per-sample results are a table column."
This is the literal, conservative reading of "fails iff … in the same sample". If the PI prefers a less strict
aggregation, it must be chosen **before the tag** (Questions for the PI). *Verify:* config key
`C3_aggregation: any_evaluable_sample`.

**C6. R10/R11 below the 20-of-23 bar enter BH with their computed p.** Add to §7.3 item 1 and §7.4.3 row 2: "At
n_used < 20 the permutation p is still computed and reported and **enters the BH computation with its computed p**
(the target is inconclusive by design but tested). Only an R11 gate failure enters with p = 1." This is the reading the
current text already implies (a computable test, not listed among the p = 1 cases). It is stated because the choice
changes the other targets' q. Config: `spearman.below_min_n: tested_enters_bh_with_computed_p`.

**C7. Two-sided permutation p.** Define `b = #{permutations with |ρ*| ≥ |ρ_obs|}`, p = (b + 1)/(B + 1), with the
tumour labels of one fraction permuted (Spearman on average ranks for ties). Config:
`spearman.two_sided: abs_rho`.

**C8. R11 gate rounding bug in config.** `min_fraction_of_tumours: 0.6667` fails 12/18 and 14/21, which the plan's
"≥ 2/3" passes (`plan_r3_checks.log` §4). Replace it with the exact integer rule
`3 * n_pass >= 2 * n_both` (config `R11_gate.rule_integer: "3*n_pass >= 2*n_both"`, and delete the float key). Also
define "*FAP* detected" for the fallback as "≥ 1 *FAP* UMI in the myofibroblast pseudobulk". The plan text decides
the boundary, so nothing is left to choose.

**C9. NA genes in expression targets.** Add to §7.4.2: "A set gene with NA statistics (filtered by the low-count rule
or not estimable) **enters the within-set BH and the Simes combination with p = 1, and k is the full set size** (5 for
R3, 3 for R9). It counts as neither up nor down for the set rule and has no interval, so the ±0.585 clause cannot
hold. If *SPP1* is NA, R5b enters the family with p = 1." This mirrors the plan's own `m_fixed` / `untested_p`
principle. In the example in the log, k = 4 versus k = 5 changes Simes from 0.0040 to 0.0050, so the choice matters
near the threshold and has to be fixed in advance. Config: `de.na_gene_p: 1.0`, `de.set_size_k: full`.

**C10. Stress-adjusted model failure.** Add to §7.2 / §7.4.2 row 5: "If the stress-adjusted model cannot be fitted,
or returns NA for a gene the set rule needs, the stress-adjusted set rule is **not met** → *inconclusive
(stress-sensitive)*." This is conservative and follows from "does not meet the set rule".

**C11. Annotation-sanity rows.** (a) R2/R5a: "a patient **supports iff** its tumour sample supports; the normal-sample
support count is reported beside it. An unevaluable tumour sample (< 20 cells in either population) counts as not
supporting. 'Contributing samples' in row 3 = evaluable tumour samples." (b) R5a "support genes elevated" = "the mean
z-score of *TREM2*, *APOE*, *APOC1* in `SPP1+` is **≥ the median of the sibling myeloid subtypes in the same
sample**" (the C3 half-2 quantity), required in the same supporting pairs. (c) R8 uses the same sample set as R2 (the
10 matched patients' tumour and normal samples). A "complete pair" = a sample with both Treg and comparator
pseudobulks ≥ 20 cells, and ≥ 7 are required. (d) R8 in KUL3: a core sample supports if ≥ 4 of 6 `TREG_CANONICAL`
genes are higher (log1p-CP10K) in Tregs than in the comparator, including *FOXP3* or *IKZF2*; label-consistent at ≥ 4
of 5. No significance criterion. (e) R5a under a C3 failure for `SPP1+` → add to §7.4.4 row 1 "or (R5a) C3 failed for
`SPP1+`" → *not testable*, and change §9 risk 3 from "R5a … inconclusive (control failed)" to "R5a not testable". The
annotation vocabulary has no *control failed* label. None of these rows enters a confirmatory count.

**C12. R10/R11 in KUL3.** State in §7.5: "R10/R11 have no exact interval. KUL3 reports ρ (n = 5–6) descriptively and
**no consistency label is computed**" (consistent with §7.2 "KUL3 descriptive only").

**C13. R5b and the stress rule (wording).** In §7.4.2 row 5, spell out that for R5b "does not meet the set rule"
means adjusted *SPP1* log2FC ≤ 0. This is already the literal reading, written out so it cannot be argued later. See
O1 if the PI wants the asymmetry removed instead.

**C14. Stale wording.** §7.2 Sensitivity 5: "GEE is secondary to the GLMM" → "…to the co-primary fixed-effects GLM".
Config `verdict_precedence_expression` lists `inconclusive_underpowered` twice (rows 2 and 7). Keep it, but make sure
`verdict_rule_id` distinguishes the two.

### Optional (no condition; adopt only before the tag, otherwise leave as is)

- **O1.** In the stress-adjusted model, R3/R9 must meet a significance-based set rule while R5b only needs a positive
  log2FC. For symmetry, either require for R5b "adjusted *SPP1* Wald p < 0.05 and LFC > 0", or require for R3/R9 only
  that ≥ 3/5 (2/3) adjusted LFCs are positive with none significantly down. Both are defensible; the current rule is
  operable as written.
- **O2.** If row 4 fires with I inside (0, 0.5), add the note "effect below the minimal interesting effect" to
  `notes`.
- **O3.** If the PI prefers "too small to matter" to override estimator sensitivity, move 6(a) above 5. As written, an
  opposite-direction interval inside (−0.5, 0) with a sign disagreement gives row 5 — still exactly one verdict.
- **O4.** Report a Clopper–Pearson 95 % interval for b/B beside each permutation p (Q(c)).

---

## 3. Answers to the designer's three questions (§11)

**(a) Transform-sensitive over estimator-sensitive when both disagree — keep it.** The count model is co-primary (§3
names it and requires agreement); the precision-weighted estimate is a reported cross-check. A disagreement with the
co-primary model is the more fundamental failure, so it should name the label. When both disagree, W and C agree with
each other against HL. That points to a few imprecise (low-N) pairs driving the unweighted rank estimate, which is the
transform/precision story the "transform-sensitive" label already describes. A separate label would add vocabulary
without changing any family p or any count of reproduced targets. Write "count and weighted both disagree" in `notes`;
the signs are already in `effect_weighted` and `effect_count_model`.

**(b) Simes versus the minimum within-set BH q — they are the same number.** After the step-up monotonisation, the
smallest BH-adjusted q equals minᵢ k·p₍ᵢ₎/i, which is the Simes p. Checked on 200,000 random p-vectors (k = 3 and 5):
max |difference| = 0 (`plan_r3_checks.log` §2). Keep the name "Simes" because it states the global-null logic. The
only thing that can make the two diverge in practice is a different k (NA genes), which C9 fixes. Caveat for the
record: Simes/BH are valid under positive regression dependence. Wald statistics of co-regulated genes in the same
samples are typically positively dependent, so this is acceptable. Bonferroni-min-p (k·min p) would be the
dependence-free but more conservative alternative; I do not recommend switching.

**(c) Monte-Carlo floor versus the rank-1 BH threshold — confirmed, not a power constraint.** Floor = 1/10,001 =
9.999 × 10⁻⁵, 62.5 times below 0.05/8 = 0.00625. The estimated p ≤ 0.00625 iff b ≤ 61. Monte-Carlo error matters
only in a narrow band: P(p̂ ≤ 0.00625) = 0.999 at a true p of 0.004, 0.945 at 0.005, 0.458 at 0.00625 and 0.016 at
0.008 (`plan_r3_checks.log` §3). The seed is fixed, so the verdict is deterministic. O4 makes a near-threshold case
visible.

---

## 4. Does the simulation log support the new rules?

- **Stress flag (C4) — yes.** Part A: the round-2 equivalence rule passes in ≤ 6.7 % of null runs (0.000–0.067), so
  it was unattainable as stated. The adopted flag is exactly the complement of the log's second column
  (`|HL| < 0.5 & sign ≤ 7`) at n = 10, so it fires in **10.7–21.2 %** of null compartments (ρ̄ 0.05–0.60) and in
  **42.6–79.7 %** at a 1-SD stress shift. That is acceptable for a flag that changes no verdict, and the plan's quoted
  "79–89 %" matches the log. The sign rule alone is 0.109 at n = 10 and 0.375 at KUL3 n = 5 (`plan_r3_checks.log`
  §5). The KUL3 flag is therefore weak, and the plan already gives it no consequence.
- **Count-model fallback — yes.** Part B: the fixed-effects quasi-binomial fit is usable in 94.5 % of R4-like runs at
  the literature effect and 100 % in the other two scenarios. The non-usable share equals the all-normals-zero share
  (5.5 %), so the fallback fires exactly in the separation case it was designed for. MH is finite in the same 94.5 %,
  and the infinite-MH sign rule covers the rest. The script's usability test is identical to config `usable_if`.
  Limits: 200 replicates per row (MC SE ≈ 0.016). The "Bayes GLMM finite = 1.000" column says nothing about its
  validity. The log does not report how often C disagrees in sign with HL under the null (the transform-sensitive
  rate). None of these affects G1.

---

## Verified OK (do not redo)

- All round-2 Critical/Major text replaced as specified; changelog rows match the plan text (spot-checked 12 rows).
- Attained levels and p_min values re-derived by enumeration (`plan_r3_checks.log` §1).
- §11 task-8 required test cases give the intended single verdicts.
- m fixed at 8; untested → p = 1; KUL3 carries no q; no BH in the annotation-sanity family; exploratory nominal-only
  rows — consistent across §7.3, §7.5 and config.
- C4 has no route to a confirmatory verdict except *inconclusive (stress-sensitive)* (grep of §6, §7.0, §7.2, §7.4,
  §9, §10). Its only other consequence is exploratory (3c IL1B), which is stated.
- Count model: paired (patient fixed effect), frequentist, implementable in statsmodels, with a fallback and a trap
  case.
- Interval/test duality: for untied data p < 0.05 ⇔ exact interval excludes 0 at n = 9 and 10, so rows 4 and 7 cannot
  contradict each other.
- `tools/check-gates.sh` parses the first `Verdict:` line case-insensitively with `startswith("APPROVE")`. This file
  contains that line once.

---

## Questions for the PI

1. **C3 aggregation (C5).** This audit freezes "fails in any evaluable sample" — strict, because one sample can make
   R5b *control failed*. If you prefer a softer bar (for example ≥ 2 evaluable samples), say so **before the tag**.
   After the tag it cannot change without an amendment.
2. **O1 (stress rule symmetry)** — keep the current asymmetric rule (operable) or adopt one of the two symmetric
   forms before the tag?

---

NOTEBOOK ENTRY

## 2026-12-19 — biostatistician — Plan audit round 3 (paragraph-level, pre-G1): APPROVE WITH CHANGES
What: Re-checked the round-3 changes (`git diff HEAD~1` on `94d3913`) to `docs/study-plan.md` and
`config/config.yaml` against plan-round-2 (Critical 1, Major 1–3, 11 Minor). Walked all 8 confirmatory and 3
annotation-sanity targets through their precedence lists. Answered the designer's three questions. Assessed
`plan_r2_sims.log`. Wrote and ran `qc/stats-audit/plan_r3_checks.py` (synthetic; seed 20240101). No expression data
read.
Why: G1 needs an APPROVE-class plan audit, and the tag freezes the rules.
Outcome: Critical 1 and Majors 1–3 resolved. Minors 1, 2, 4, 6–11 resolved; 3 and 5 partly. No Critical or Major
findings. Precedence walk: three two-label cases (SMC n_used ≤ 4 §3 vs row 2; C8 STOP vs row 3; R5a under a C3 fail)
and three undefined cases (row-5 zero-sign hole; R8 in KUL3; R10/R11 BH entry below n = 20). Each has a single fix
from existing text. Found a config rounding bug: R11 gate 0.6667 fails 12/18 and 14/21, which the plan's "≥ 2/3"
passes. Checks: Simes p = min within-set BH q exactly (max diff 0 over 200k vectors); MC floor 9.999e-5 is 62.5×
below 0.00625 (b ≤ 61), P(p̂ ≤ thr) 0.945 at true p 0.005; C4 sign-rule null rate 0.109 (n = 10), 0.375 (n = 5). The
sim log supports the C4 flag (null firing 10.7–21.2 %) and the GLM→MH fallback (fit usable 94.5 %, failures = the
all-normal-zero 5.5 %). 14 Minor conditions (C1–C14) with exact replacement text; 4 optional items.
Negative results / dead ends: the round-2 C4 equivalence rule is confirmed unattainable (≤ 6.7 % pass under the null);
the KUL3 C4 flag is nearly uninformative (37.5 % null firing) but has no consequence.
Next: study-designer writes C1–C14 into the plan/config; PI answers the C3-aggregation and O1 questions; orchestrator
re-checks those paragraphs, appends the confirmation line to this file, **then** commits and tags `g1-plan-approved`
(check-gates does not enforce the confirmation for G1, so the order matters).
Files: `docs/stats-audit/plan-round-3.md`, `qc/stats-audit/plan_r3_checks.py`, `qc/stats-audit/plan_r3_checks.log`.

Changes confirmed: 2026-12-19 — orchestrator re-checked C1-C14 in docs/study-plan.md and config/config.yaml (YAML parses; integer R11 gate, strict ambient-control aggregation, NA-gene and below-minimum-n rules, zero-sign and catch-all rows spot-checked in the text). PI approved the plan with all defaults, including P11 and P12.
