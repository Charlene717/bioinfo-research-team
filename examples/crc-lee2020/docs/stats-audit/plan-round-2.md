# Statistical audit — 2026-12-19 — round 2 (plan audit, short re-check)

Scope: `docs/study-plan.md` (DRAFT round 2, 774 lines, incl. §13 change log and §14 decision log),
`config/config.yaml` (200 lines), `docs/domain-review.md` (must-fix items B1, B2, C2 and the 0.25 margin note),
`docs/stats-audit/plan-round-1.md`, `tests/trap_targets.toml`, `tools/check-gates.sh`. Commit `b130f42`
("Study plan round 2 and config"); working tree clean; tag `g1-plan-approved` not present (correct — it is set
only after PI approval). No expression data were read; none were needed.
Verification: every round-1 item was checked in the plan text and in `config/config.yaml`, not from §13. Exact
signed-rank levels were enumerated by hand (distinct-part partitions; shown in Minor 1). A synthetic-data script
`qc/stats-audit/plan_r2_sims.py` (seed 20240101) was written for the C4 margin and the count-model convergence
questions; **it has not been run** — the project compute tool was not available in this auditor's session and the
plain shell lacks statsmodels, so the C4 numbers below are analytic approximations and are labelled as such. The
script should be run once with the project environment and its log saved as `qc/stats-audit/plan_r2_sims.log`;
nothing in the verdict depends on the exact simulated values.

Verdict: REVISE BEFORE PROCEEDING

The revision is large and in most places exactly right: every round-1 Critical and Major was acted on, and the
transform, estimand, family split, attainability rule and unpaired arm are now sound. The reason for REVISE is
narrower than in round 1 and is entirely text: the new verdict table was written for paired composition targets
and does not yet give an operable rule to **five of the eight confirmatory targets** (R3, R5b, R9 — expression;
R10, R11 — correlation), and it leaves a few outcomes of the composition targets without a verdict or with two.
Because the tag freezes the rules, those gaps would have to be filled after unblinding. The count-model
specification and the C4 control also need one paragraph each. All fixes are given as replacement text below; a
round-3 check of those paragraphs and the matching config keys is all that is needed.

---

## Pass-1 blind reading (what the revised plan will mechanically produce)

1. **Composition targets R1, R4, R7 (SMC).** With n_used ≥ 9, `p_min_attainable` ≤ 0.0039 < 0.05/8 = 0.00625,
   so each eligible target can reach BH rank 1 on its own; the round-1 coupling is gone *provided* "usable" means
   "after zero-dropping" (not stated; see Major 1). R4 will very likely be *inconclusive (underpowered by design)*
   or *(underpowered)*: the normal myeloid compartments average ~37 cells, so one or two normals below 20 cells, or
   two zero-in-both pairs, already push it under the 9-pair bar. That is now pre-declared (§8), which is honest.
2. **Expression targets R3, R5b, R9.** The plan says each contributes "one representative p" to the family, but
   never says what it is; the §7.4 rows reference an "exact interval" and "≥ 9/10 usable pairs" that do not exist
   for a PyDESeq2 analysis, while §7.2 says 7 complete pairs suffice. The R9 set has 3 genes, but the only
   gene-set rule in config is "≥ 3 of 5". As written, the scorecard generator cannot compute these verdicts.
3. **Correlation targets R10, R11.** No interval may be used for a verdict (§7.2), there are no pairs, and the R11
   gate ("FAP must exceed") is not numeric. None of the §7.4 rows can fire for them.
4. **C4 will essentially never "pass".** The pass rule requires the whole exact interval of a z-score difference
   inside ±0.25; at n = 10 the half-width of that interval is ≈ 0.7 × SD of the paired score differences, and for a
   co-regulated 23-gene stress set that SD is ≈ 0.5–1.0 z units (analytic, Major 3). Whether a C4 non-pass makes
   expression targets *inconclusive* (§7.4 "a gating control for that target failed") or only flags them (§7.0) is
   contradictory, so this single control can silently decide every expression verdict.
5. **Unit of analysis, pairing, no pooling, compositional handling:** unchanged and still clean.

Main weakness in one sentence: the decision machinery is now arithmetically coherent for paired composition
targets, but it is not yet *complete* — five confirmatory targets and several boundary outcomes have no rule.

---

## Pre-registration check

- The project is now a git repository (`b130f42`, 9 commits, clean tree). `g1-plan-approved` does not exist yet, so
  no diff against a tag is possible; this is the expected state before G1.
- Round-1's pre-registration finding is **resolved**: `config/config.yaml` now carries the plan's thresholds,
  families, gene sets, LR pairs, seed and test options, and states that later edits need a §14 row and a
  `g1-plan-amend-<n>` tag. The `pseudobulk-edgeR` template entry is gone.
- Requirement for the tag: it must be placed on the commit that contains the round-3 text fixes **and** the
  matching config keys listed below, so that `git diff g1-plan-approved -- docs/study-plan.md config/` is the
  complete record of later changes.

---

## Status of round-1 findings (verified in plan text and config)

| ID | Status | Where verified | Comment |
|---|---|---|---|
| C-1 empirical logit at k = 0 | **Resolved** (transform); count-model part → new Major 2 | §6 "Zero-count pairs", §7.2 Transform, §11.9 trap; config `stats.zero_in_both_difference: 0.0`, `wilcoxon.zero_method: wilcox` | Zero-in-both → Δ = 0, dropped, counted; zero-in-one reported with denominators; trap case specified. The co-primary model as specified is not paired / not frequentist in statsmodels (Major 2) |
| C-2 estimand/interval mismatch; BCa | **Resolved** (Minor 1 residual) | §3, §7.2 Effect size, §7.4, §7.5, §10 `ci_level_exact`; config `estimand`, `interval`, `bootstrap.method: BCa # sensitivity` | HL + exact Walsh interval; BCa sensitivity only; KUL3 interval no longer a test. The "nearest 95 %" wording contradicts the n = 6 value and gives a sub-95 % level at n = 9 (Minor 1) |
| C-3 verdict arithmetic, family padding | **Partly** | §7.3 items 1–4, §7.4, §6 usable-pair bar; config `families`, `inclusion.usable_pairs_*` | Family split (m = 8 / m = 3), per-row `p_min_attainable`, 9/10 bar and the explicit "not reproduced" all present and correct. Remaining: the rule set is incomplete (Critical 1, Major 1) |
| M-1 23-vs-10 overlap | **Resolved** | §6 Groups, §7.2 Secondary, §11.9; config `tumour_only_patients: 13` | 13 tumour-only (SMC11 + SMC14–25 = 13) vs 10 normals; exclusion via `matched_pair_id` is a trap case |
| M-2 GEE at 10 clusters | **Resolved** | §7.2 Sensitivity 5; config `stats.gee.cov_type: bias_reduced`, `reference_distribution` | `cov_type="bias_reduced"` exists in statsmodels GEE; note that GEE reports z, so the t(n_clusters − p) reference must be applied in the script (Minor 8). Type-I check still not run (not required for G1) |
| M-3 unweighted rank test | **Resolved** (Minor 2 residual) | §6 confounder table, §7.2 Precision-weighted row, §7.4, §10 columns; config `precision_weights` | The weight formula as written is the inverse variance of *one* member, not of the pair difference (Minor 2) |
| M-4 power statement | **Resolved** | §8 table and R4 bullet | Matches `plan_r1_sims.log`; R4 pre-declared power-limited |
| M-5 non-numeric rules | **Resolved in form**; C4 rule → new Major 3 | §7.0 C2, C3, C4; §7.2 R2, R5a; config `controls` | All are now inequalities on named columns. C3's support-gene half is defined only for myeloids (Minor 5). C4's equivalence margin is unattainable (Major 3) |
| M-6 PyDESeq2 specification | **Resolved** (conflict with §7.4 → Critical 1; Minor 8) | §7.2 bullets; config `de` | Full-matrix dispersion, within-set BH, `cooks_filter`/independent filtering off, NA genes listed, complete-pair rule. `refit_cooks` not named (Minor 8) |
| M-7 gene-set scores | **Resolved** | §7.1 scoring bullet, §7.6 3c; config `scoring.gene_set_score` | Mean of per-gene z within compartment; per-gene values reported; sign agreement required |
| M-8 trap tests | **Resolved at plan level** | §11.9, §9 risk 9, §10 `traps_connected`; config `tests.required_connected_traps` | Traps are still empty in `tests/trap_targets.toml`, as expected before code exists; the gate is now explicit |
| M-9 data-dependent promotion | **Partly** | §7.0 C4, §7.2 last bullet, §9 risk 6 | Promotion removed — good. But the "stress-gene-excluded version" is no longer defined anywhere in the round-2 text, and with "both verdicts" reported there is no verdict of record (Major 3) |
| M-10 Aim 3 sizes and support rules | **Resolved** | §6, §7.6 3a/3b; config `aim3.trend_test`, `cohorts.KUL3.n_complete_triples: 5` | n = 5 triples, 4/5 support, CI + LOO criterion for 3a. "page_or_jonckheere" is still a choice (Minor 7) |
| Minor 1 zero/tie handling | Resolved | §7.2 Primary test; config `wilcoxon` | |
| Minor 2 config contradicts plan | Resolved | whole config | |
| Minor 3 realised n | Resolved | §7.3 item 4 | |
| Minor 4 R9 composition | Resolved | §7.2 R9 | |
| Minor 5 C6 at 7/10 | Resolved | §7.0 C6 | Denominator when < 10 epithelial pairs are usable still undefined (Minor 6) |
| Minor 6 Spearman CI not for verdict | Resolved | §7.2, config `spearman.ci_used_for_verdict: false` | But 3a's "support" uses the bootstrap CI — clarify scope (Minor 10) |
| Minor 7 Fig. 6 | Resolved | §10 Fig. 6 | |
| Minor 8 SPP1+A/B pooling | Resolved | §7.2 KUL3 row; config `populations.R4.kul3_definition` | |
| Minor 9 `[CITATION NEEDED]` | **Not resolved** (deferred to `literature-scout`) | §7.1, §11 | Gene lists are frozen regardless, so this does not block the statistics; it must be resolved or explicitly accepted as "unverified" in §14 before the tag (Minor 9) |

Domain must-fix items touching statistical rules: **B1** (C4 pass rule) — adopted in a *stricter* form than the
domain review proposed (interval bounds instead of the point estimate), which is what makes it unattainable
(Major 3); **B2** (C4 within compartment) — resolved; **C2** (`Unknown` excluded from numerator and denominator,
5-pp flag, retained-Unknown sensitivity) — resolved, §6 and config `inclusion.excluded_subtypes_*`,
`unknown_gap_flag_pp: 5.0`.

---

## Critical (invalidates a claim)

### C-1 (new). Five of the eight confirmatory targets have no operable verdict rule

**Location.** §7.3 item 1 ("the target then contributes one representative p (its decision statistic)"), §7.4
verdict table, §7.2 expression bullets and R3/R5b/R9 rows, §7.2 correlation targets and R11 gate; config
`de.gene_set_rule_default`, `stats.families.confirmatory`.

**Issue.**
1. *Expression targets R3, R5b, R9.* (a) The "representative p" that enters the m = 8 BH is undefined. (b) §7.4's
   "reproduced" row requires "the exact interval excludes 0" and "≥ 9/10 usable pairs"; neither exists for a
   PyDESeq2 Wald analysis, and §7.2 sets the expression bar at ≥ 7 complete pairs (config
   `usable_pairs_expression_smc: 7`) — a direct contradiction. (c) R9's verdict set `TCELL_CHECKPOINT` has **3**
   genes, but the only rule available (`gene_set_rule_default: ">= 3 of 5 up ..."`) is for a 5-gene set.
   (d) No "not reproduced" rule exists for any expression target.
2. *Correlation targets R10, R11.* No interval is allowed for a verdict (§7.2, config
   `spearman.ci_used_for_verdict: false`) and there are no pairs, so none of the §7.4 rows can fire. No minimum n
   is set. The R11 gate ("*FAP* … must exceed that in the pooled comparator") is not numeric, and if the gate fails
   it is not said whether R11 leaves the family (m = 7) or stays in it — which changes every other target's BH
   threshold after the data are seen.

**Why it matters.** These are confirmatory targets. With the plan frozen as is, the analyst would have to invent
their verdict rules after unblinding — outcome flexibility in the primary family.

**Concrete fix (plan text, new §7.4.2 and §7.4.3; §7.4's current table becomes §7.4.1 "Composition targets").**

> **§7.4.2 Expression targets (R3, R5b, R9).** Decision statistic per gene: PyDESeq2 Wald test of the `class`
> coefficient (tumour vs normal), unshrunken log2FC, two-sided. **Family p contributed to the m = 8 BH:** R5b — the
> *SPP1* Wald p; R3 and R9 — the **Simes combination** of the target's within-set Wald p-values (Simes p ≤ α if and
> only if within-set BH rejects at least one gene, so this agrees with the within-set rule). Complete-pair bar:
> **≥ 7 of 10** (this replaces "≥ 9/10" for expression targets; `p_min_attainable` does not apply to a parametric
> Wald p and is printed as NA).
> - *reproduced* = family q < 0.05 **and** the set rule is met — R3: ≥ 3 of 5 up at within-set BH q < 0.05 with no
>   gene significantly down; **R9: ≥ 2 of 3 up at within-set BH q < 0.05 with no gene significantly down**; R5b:
>   *SPP1* log2FC > 0 — **and**, for R3/R9, the paired HL estimate of the gene-set score (§7.1) has the same sign;
>   **and** C3 passed for the population where §7.0 requires it.
> - *not reproduced* = at least half of the set's genes (R5b: *SPP1*) are significantly **down** at within-set BH
>   q < 0.05, **or** every set gene's 95 % Wald interval on log2FC lies entirely inside (−0.585, +0.585)
>   (= ±log2 1.5, the expression analogue of the 0.5-logit floor).
> - *inconclusive (underpowered)* = < 7 complete pairs, or anything else.
> The scorecard `effect`/`ci_*` columns for R3/R9 carry the gene-set score's HL estimate and exact interval
> (descriptive); for R5b the *SPP1* log2FC and its Wald interval.
>
> **§7.4.3 Correlation targets (R10, R11).** n_used = SMC tumours passing both parent-compartment thresholds;
> **≥ 20 of 23 required**, else *inconclusive (underpowered by design)*. Decision statistic: two-sided Monte-Carlo
> permutation p of Spearman ρ, 10,000 permutations, p = (b + 1)/(B + 1).
> - *reproduced* = ρ > 0 **and** family q < 0.05 **and** (R11 only) the gate passed.
> - *not reproduced* = ρ < 0 with permutation p < 0.05 (opposite direction). No equivalence branch exists, because
>   no interval is used for a verdict.
> - *inconclusive (underpowered)* = anything else.
> **R11 gate (numeric):** passes iff *FAP* log1p-CP10K in `Myofibroblasts` exceeds that in pooled `Stromal 1/2/3`
> in **≥ 2/3 of the tumours** having both pseudobulks (fallback to the `CAF_ACTIVATION` score under the existing
> < 50 %-detection rule). If the gate fails, R11's verdict is *not testable as a test of `qi2022fap`*.
>
> **§7.3 item 1, add:** "**m is fixed at 8 in SMC.** A target without a test (not testable, < 7 pairs, R11 gate
> failed) enters the BH computation with p = 1; a target that is *inconclusive by design* but was tested enters
> with its computed p. The family is computed for SMC only (see Minor 4)."

Config keys to add: `de.gene_set_rule_R9: ">= 2 of 3 up at BH q < 0.05 with no gene significantly down"`,
`de.family_p: {R5b: wald_p_SPP1, R3: simes, R9: simes}`, `de.not_reproduced_log2fc_margin: 0.585`,
`stats.families.m_fixed: 8`, `stats.families.untested_p: 1.0`,
`stats.spearman.min_n_used: 20`, `stats.spearman.p_method: monte_carlo_permutation`,
`stats.R11_gate: {rule: "FAP myo > pooled Stromal 1/2/3 in >= 2/3 of tumours", fallback_detection_lt: 0.5}`.

**How to verify.** Round 3: for each of the 8 confirmatory targets, write one synthetic outcome per verdict and
check by reading the plan that exactly one row applies. A unit test in the scorecard generator should assert one
verdict per row for a grid of synthetic inputs (n_used 6–10, p and q on both sides of 0.05, interval positions).

---

## Major (weakens a claim / likely referee objection)

### M-1 (new). The composition-target rule (§7.4.1) still has an undefined case, overlapping rows and an ambiguous n

**Location.** §7.4 table; §6 usable-pair bar; §6 "Zero-count pairs"; §7.3 item 4.

**Issue.**
1. *Undefined case.* q ≥ 0.05 but the exact interval excludes 0 in the predicted direction (nominal p < 0.05, not
   surviving BH; or 7–8-pair targets are caught earlier, but a 9–10-pair target is not). It is not *reproduced*
   (q), not *not reproduced* (not inside ±0.5, not opposite), and not *inconclusive (underpowered)* (the interval
   does not contain 0). No verdict.
2. *Ambiguity.* "the interval contains both 0 and ±0.5" — does "±0.5" mean +0.5 **or** −0.5? For (−0.3, 1.2) the
   two readings give different answers.
3. *Overlaps without precedence.* E.g. interval inside (−0.5, 0.5) **and** estimators disagree in sign (common for
   near-zero effects) → *not reproduced* and *estimator-sensitive* both fire; 8 usable pairs **and** interval
   excluding 0 in the opposite direction → *underpowered by design* and *not reproduced*; count model disagrees →
   *transform-sensitive* and *estimator-sensitive* both fire.
4. *Usable before or after zero-dropping?* §6 sets the bar on "usable pairs", §7.3 computes `p_min_attainable` from
   the realised n after zero-dropping. With 10 usable pairs of which 2 are zero-in-both, n_realised = 8,
   `p_min` = 0.0078 > 0.05/8, and the round-1 family coupling returns. This is precisely R4's likely situation.
5. *The p_min rule uses 0.05, not 0.05/m.* At n_realised = 8 (0.0078) the target passes the "> 0.05" screen but
   cannot reach BH rank 1 alone.
6. *"Gating control failed → inconclusive (underpowered)"* mislabels a control failure as a power problem and
   does not say which controls count (see Major 3 for C4).

**Concrete fix (plan text, top of §7.4.1).**

> **n_used** = pairs passing §6 inclusion **minus zero-in-both pairs** (i.e. the realised n of the signed-rank
> test). The 9/10 bar, `p_min_attainable` and `ci_level_exact` all use n_used. The attainability screen is
> `p_min_attainable > 0.05/m` (= 0.00625 for m = 8), which coincides with n_used ≤ 8.
> **Verdicts are assigned by the first matching row, in this order:**
> 1. *not testable* — label/variable absent, or C5 fails;
> 2. *inconclusive (underpowered by design)* — n_used < 9 (or `p_min_attainable > 0.05/m`);
> 3. *inconclusive (control failed)* — C2 failed for the compartment, or C8 failed (C4 is **not** a gating control
>    for verdicts; C1/C6 stop everything);
> 4. *reproduced* — predicted direction, q < 0.05, exact interval excludes 0, and rank, precision-weighted and
>    count estimates agree in sign;
> 5. *inconclusive (transform-sensitive)* — the conditions of row 4 or of row 6b are met except that the count
>    model disagrees in sign; *inconclusive (estimator-sensitive)* — the same, but only the precision-weighted
>    estimate disagrees;
> 6. *not reproduced* — (a) the exact interval lies entirely inside (−0.5, +0.5), **or** (b) the interval excludes
>    0 in the opposite direction with all three estimates agreeing in sign;
> 7. *inconclusive (nominal only)* — the interval excludes 0 in the predicted direction but q ≥ 0.05;
> 8. *inconclusive (underpowered)* — everything else (the interval contains 0 and extends beyond (−0.5, +0.5) on at
>    least one side).
> An estimate exactly equal to 0 has no sign and fails any sign-agreement requirement.

Delete "or a gating control for that target failed" and "or fewer than 7 of 10 complete pairs for an expression
target" from the current "inconclusive (underpowered)" row (the latter moves to §7.4.2). Config:
`stats.usable_pairs_counted_after_zero_drop: true`, `stats.p_min_screen: "0.05 / m"`,
`stats.verdict_precedence: [...]` (the eight labels above, in order).

**How to verify.** Same synthetic grid as Critical 1; in particular (n_used = 10, p = 0.02, q = 0.08, interval
(0.1, 1.3)) must return *inconclusive (nominal only)*, and (10 usable, 2 zero-in-both) must return *underpowered by
design*.

### M-2 (new). The co-primary count model is not implementable as written, and has no convergence/separation fallback

**Location.** §3 "Co-primary", §7.2 "Co-primary count model"; config `stats.count_model`.

**Issue.**
1. *The first-listed model is unpaired.* "a beta-binomial GLM on (k, N − k) with `class` as fixed effect" has no
   patient term, so it is not a paired analysis; round 1 asked for a *paired* model. Config makes it the default
   (`implementation: beta_binomial_glm`).
2. *Neither model is a stock statsmodels frequentist fit.* statsmodels has no beta-binomial count model (it would
   have to be written with `GenericLikelihoodModel` + `scipy.stats.betabinom`, with 12 parameters from 20
   observations at n = 10). Its only binomial mixed model,
   [`BinomialBayesMixedGLM`](https://www.statsmodels.org/stable/generated/statsmodels.genmod.bayes_mixed_glm.BinomialBayesMixedGLM.html),
   is Bayesian: it is fitted by a Laplace approximation (`fit_map`) or variational Bayes (`fit_vb`) with Gaussian
   priors on fixed effects (`fe_p`) and log-normal priors on the random-effect SD (`vcp_p`), so it yields
   posterior means/SDs that depend on those priors, not "a Wald CI on the log odds ratio".
3. *No usability criteria and no defined fallback.* For R4 at the literature effect (~0.68 % of ~37 normal myeloid
   cells ≈ 0.25 expected SPP1+ cells per normal sample), most normal members will have k = 0; if all informative
   pairs have k_normal = 0, the class coefficient diverges (quasi-complete separation) in any binomial model.
   The plan names no convergence check, no separation screen, and nothing to use if the fit fails.
4. *The trigger is dead text.* §7.4 "reproduced" already requires rank / weighted / count estimates to agree in sign
   for every target, so the count model is needed for every composition target, not only when ≥ 2 zero-count
   members occur.

**Concrete fix (replace the §7.2 "Co-primary count model" row and the corresponding sentence of §3).**

> **Count model (fitted for every composition target; co-primary for the sign-agreement rule).** Binomial GLM on
> (k, N − k) with **patient as a fixed effect** and `class` as the effect of interest — the stratified analogue of
> the paired test — `statsmodels.GLM(..., family=Binomial()).fit(scale="X2")` (quasi-binomial dispersion), Wald
> interval on the class log odds ratio with a **t(df_resid)** reference. Zero-in-both pairs are dropped (they carry
> no information on the class effect in a stratified model). **Usable** iff `converged` is True, |β_class| < 10 and
> its SE is finite and < 5. **Fallback** if not usable: the Mantel–Haenszel pooled odds ratio over the informative
> pairs (`statsmodels.stats.contingency_tables.StratifiedTable`), whose sign is used for the sign-agreement rule and
> whose CMH test p is reported; if the MH ratio is infinite (every informative pair has k = 0 in the same member),
> its sign is taken as that direction and the interval is reported as "not estimable". `count_model_used`
> (`glm_fixed` / `mh_fallback`) is a scorecard column. The beta-binomial and `BinomialBayesMixedGLM` are not used
> for decisions; if reported, they are a sensitivity row with `fe_p`/`vcp_p` stated.

Config: replace `stats.count_model` by `{implementation: binomial_glm_patient_fixed, scale: X2, reference: t_df_resid,
drop_zero_both: true, usable_if: {converged: true, max_abs_beta: 10, max_se: 5}, fallback: mantel_haenszel_stratified,
fit_for_all_composition_targets: true}` and delete `trigger_zero_count_members`.

**How to verify.** Run `qc/stats-audit/plan_r2_sims.py` Part B in the project environment: it reports, for R4-like
synthetic data, how often the fixed-effects fit is usable, how often the MH ratio is finite, and how often all ten
normals have k = 0. Add a trap case to `proportions`-adjacent tests: a synthetic target with k_normal = 0 in every
pair must return the MH fallback with a positive sign and no crash.

### M-3 (new). C4: the 0.25 equivalence margin is unattainable at n = 10, C4's role in verdicts is contradictory, and the "stress-gene-excluded" analysis is undefined

**Location.** §7.0 C4, §7.4 "inconclusive (underpowered) … a gating control for that target failed", §7.2 last
bullet, §6 confounder table, §9 risk 6, §10 Fig. 4; config `controls.C4_*`.

**Issue.**
1. *Unattainable margin (answer to §11's question to the biostatistician).* The score is the mean of per-gene z-scores
   across the 20 compared samples, so its unit is "one between-sample SD of each gene", and the score's own spread
   is set by how strongly the 23 stress genes co-vary. With average inter-gene correlation ρ̄, the paired
   difference has SD ≈ √(2[ρ̄ + (1 − ρ̄)/23]) in z units (≈ 0.40 at ρ̄ = 0.05, 0.69 at ρ̄ = 0.2, 0.91 at ρ̄ = 0.4 —
   analytic, under independence between the two samples of a pair). The exact Walsh interval at n = 10 has
   half-width ≈ 0.7 × SD (round 1: median width 1.39 at SD = 1). The rule requires the half-width to be < 0.25
   **even when the true difference is 0**, i.e. SD ≲ 0.35 — reachable only if the stress genes barely co-vary,
   which is the situation where there is no coherent stress programme to worry about. For any realistic
   immediate-early/heat-shock co-regulation, C4 is *inconclusive* in essentially every compartment **whatever the
   tumour–normal difference is**. (Part A of `plan_r2_sims.py` tabulates this; not yet run.) The domain review's
   own proposal used the **point estimate** (|median| < 0.25), not the interval bounds.
2. *Contradictory consequence.* §7.0 says C4 "does not stop" and only flags; §7.4 says a failed gating control
   makes the target *inconclusive*; C4's third outcome *inconclusive* has no stated consequence. Combined with
   point 1, the reading chosen after unblinding would decide every expression verdict.
3. *The sign rule.* `n_same_sign_pairs <= 7` is undefined as a statistic (count of positives? of the majority
   sign?) and "of 10" has no meaning in KUL3 (5/6 pairs). Under a true null, max(n₊, n₋) ≥ 8 of 10 occurs with
   probability 112/1024 = 0.109 — acceptable for a flag, not for a gate.
4. *Undefined sensitivity.* Round 1 defined it as "every expression target additionally run with those genes
   removed"; the round-2 text no longer defines it. None of the target sets contains a `DISSOC_STRESS` gene, so
   removing those genes from the matrix changes only size factors and the dispersion trend — nearly a no-op that
   cannot detect stress-induced change in the target genes themselves. And §7.2 reports "both verdicts" with no
   verdict of record.

**Concrete fix (replace the C4 row and the §7.2 last bullet).**

> **C4 (non-gating flag).** For each of the four compartments: `c4_flag = abs(hl_estimate) >= 0.5 OR
> n_majority_sign >= ceil(0.8 * n_used)` (n_majority_sign = max(#positive, #negative) paired differences; 8 of 10
> in SMC, 4 of 5 / 5 of 6 in KUL3). The exact interval and the mean per-gene log2 fold change are reported beside
> it. No equivalence is claimed: at n = 10 an interval of ±0.25 z cannot be attained even under no difference.
> **C4 is not a gating control for verdicts**: a flag adds `c4_flag = TRUE` and a caveat to that compartment's
> expression-target rows and changes no verdict.
>
> **Stress-adjusted sensitivity (replaces "stress-gene-excluded").** For every expression target, the same PyDESeq2
> model with the compartment-level `DISSOC_STRESS` score of each sample (centred) added as a continuous covariate
> (`~ patient + stress + class`), reported unconditionally beside the main analysis. **The main analysis is the
> verdict of record and the only one contributing to the family.** If the main verdict is *reproduced* and the
> stress-adjusted version does not meet the set rule (or reverses sign), the verdict becomes *inconclusive
> (stress-sensitive)*. The adjusted model can absorb genuine biology when stress tracks tissue type; this is stated
> with the result.

Config: `controls.C4_gating: false`, `controls.C4_flag_hl_abs: 0.5`, `controls.C4_flag_majority_fraction: 0.8`,
delete `C4_equivalence_margin` and `C4_max_same_sign_pairs`; `de.stress_sensitivity: {covariate: DISSOC_STRESS_score,
design: "~ patient + stress + class", verdict_of_record: main}`. Add *inconclusive (stress-sensitive)* to the §7.4.2
labels. Under this rule the flag fires in roughly 10–20 % of compartments with no true difference (sign rule 0.109
plus |HL| ≥ 0.5 at SE ≈ 0.32 × SD — analytic; Part A of the script checks it), which is acceptable because it
changes no verdict.

**How to verify.** Run Part A of `qc/stats-audit/plan_r2_sims.py`; round 3 checks that no text links C4 to a
verdict except through *inconclusive (stress-sensitive)*.

---

## Minor (reporting, clarity) — changes the analyst must honour

1. **Attained interval level rule.** "Attainable level nearest 95 %" gives **0.9375** at n = 6 (|0.9375 − 0.95| <
   |0.9688 − 0.95|), not the stated 0.9688, and **0.9453** at n = 9 — a level below 95 % at a pair count that the
   9/10 bar allows. Exact levels (signed-rank critical values; counts of subsets with sum ≤ T are 1, 1, 1, 2, 2, 3,
   4, 5, 6 for T = 0…8): n = 10: T ≤ 8 → 0.9512; n = 9: T ≤ 5 → 0.9609 (T ≤ 6 → 0.9453); n = 8: T ≤ 3 → 0.9609;
   n = 7: T ≤ 2 → 0.9531; n = 6: T ≤ 0 → 0.9688; n = 5: T ≤ 0 → 0.9375 (maximum). **Fix:** "the smallest attainable
   level ≥ 0.95, or the maximum attainable level where none reaches 0.95 (n = 5)", and add `n9: 0.9609`,
   `n8: 0.9609`, `n7: 0.9531` to `stats.attained_ci_level`. At n_used = 4 (KUL3 after zero-dropping) no useful
   interval exists → *not testable* in Aim 2.
2. **Precision weights.** `1/(1/(k+0.5) + 1/(N−k+0.5))` is the inverse variance of one logit. For the pair
   difference: `w = 1 / (v_T + v_N)` with `v = 1/(k+0.5) + 1/(N−k+0.5)` per member. Zero-in-both pairs are excluded
   from the weighted estimate (as from the rank test). Fix the formula in §7.2 and config.
3. **Annotation-sanity family.** R2 and R5a decide by per-patient counts and produce no p, so "BH within this
   family (m = 3)" is empty; state that no family-level BH is applied and R8's BH is within its 6-gene set. Add
   *label-unclear* (rule not met, direction not against the label) — currently undefined. R2/R5a in KUL3 say
   "≥ 5 of 6" although core runs at n = 5 → "≥ 4 of 5 (core)". State which SMC samples R2/R5a use (all 23 tumours,
   the 10 normals, or both).
4. **No BH in KUL3.** §7.3 item 1 computes the confirmatory family "separately for SMC and for KUL3"; config says
   "m = 8 per cohort". This contradicts §7.5 (no significance criterion in KUL3). Delete "and for KUL3"; KUL3 rows
   carry no q column. Rename `usable_pairs_for_verdict_kul3` to `pairs_required_consistency_kul3` and add the
   border value (6).
5. **C3 support genes for the other two populations.** The support half (*TREM2*, *APOE*, *APOC1*) is defined only
   for `SPP1+`; name the sets for `Myofibroblasts` (`CONTRACTILE_PRIMARY`) and `Regulatory T cells`
   (`TREG_CANONICAL`). With ~3–6 sibling subtypes a "90th percentile" is ill-defined — say "exceeds the maximum of
   the sibling subtypes" or name the percentile method.
6. **Counts "of 10".** C6 (`n_pairs_down >= 8 of 10`) needs a rule when fewer than 10 epithelial pairs pass the
   thresholds (e.g. `>= ceil(0.8 × n_used)`, with n_used ≥ 9).
7. **Remaining "or" choices in config.** `aim3.trend_test.method: page_or_jonckheere` — pick one (Page's L for
   repeated ordered classes is the natural choice). The `count_model` comment "or binomial_glmm…" disappears with
   Major 2.
8. **Implementation details.** PyDESeq2: Cook's outlier *refitting* is controlled by `DeseqDataSet(refit_cooks=…)`,
   separately from `DeseqStats(cooks_filter=…)`; set `refit_cooks: false` in config. Inference uses unshrunken
   log2FC (shrinkage only for display). statsmodels GEE reports z statistics; the t(n_clusters − p) reference has
   to be applied in the script.
9. **`[CITATION NEEDED]` items** (round-1 Minor 9, plus the domain review's five) are still open. The frozen gene
   lists do not depend on them, but before the tag each must be resolved or recorded in §14 as "accepted
   unverified".
10. **Exploratory family wording.** §7.3 item 3 puts R6 and "all sensitivity rows, annexes" in the exploratory
    family but applies BH "within Aim 3's four analyses"; say explicitly that R6 and sensitivity rows are reported
    with nominal p only. 3a uses the bootstrap CI for "support" while config `spearman.ci_used_for_verdict: false`
    — state that this flag refers to R10/R11 verdicts only. 3c "rises in tumour in most patients" → "in ≥ 8 of 10
    SMC pairs and ≥ 4 of 5 KUL3 core pairs".
11. **Sign of zero / Aim 2 boundaries.** A KUL3 or SMC point estimate of exactly 0 has no sign; Aim 2 should map
    it to *inconclusive*. If the SMC verdict is *not testable* or *underpowered by design*, the KUL3 consistency
    label is still computed (descriptive) — say so.

---

## Config ↔ plan spot-check (17 values)

| # | Parameter | Plan | Config | Agree? |
|---|---|---|---|---|
| 1 | seed | 20240101 (§7) | `seed: 20240101` | yes |
| 2 | parent-cell minimum / sensitivity | 20 / 50 (§6) | `min_parent_cells: 20`, `_sensitivity: 50` | yes |
| 3 | sample minimum | 200 (§6) | `min_cells_per_sample: 200` | yes |
| 4 | pseudobulk minimum / sensitivity | 20 / 50 (§7.2) | `min_cells_per_pseudobulk: 20`, `_sensitivity: 50` | yes |
| 5 | SMC verdict bar / reported minimum | 9 / 7 (§6) | `usable_pairs_for_verdict_smc: 9`, `usable_pairs_reported_min_smc: 7` | yes (but "usable" undefined w.r.t. zero-drop — Major 1) |
| 6 | expression complete-pair bar | 7 (§7.2) — but 9 in §7.4 | `usable_pairs_expression_smc: 7` | config = §7.2; §7.4 contradicts (Critical 1) |
| 7 | Unknown gap flag | 5 pp (§6) | `unknown_gap_flag_pp: 5.0` | yes |
| 8 | attained CI levels | 0.9512 / 0.9688 / 0.9375 (§3) | same | yes; n = 7–9 missing, "nearest" rule wrong (Minor 1) |
| 9 | bootstrap resamples | 10,000, BCa sensitivity (§7.2) | `n_resamples: 10000`, `method: BCa` | yes |
| 10 | FDR | BH q < 0.05 (§7.3) | `fdr: 0.05`, `fdr_method: BH` | yes |
| 11 | confirmatory / sanity families | m = 8 / m = 3 (§7.3) | lists identical | yes ("per cohort" contradicts §7.5 — Minor 4) |
| 12 | minimal interesting effect | 0.5 logit (§7.4) | `minimal_interesting_effect_logit: 0.5` | yes |
| 13 | count-model trigger | ≥ 2 zero-count members (§3) | `trigger_zero_count_members: 2` | yes (rule itself — Major 2) |
| 14 | GEE | bias-reduced, t(n−p) (§7.2) | `cov_type: bias_reduced`, `reference_distribution` | yes |
| 15 | C2 / C3 / C4 / C6 thresholds | 1 & 2 / 90 & 50 / 0.25 & 7 / 8 (§7.0) | identical keys | yes (C4 rule itself — Major 3) |
| 16 | DE filter, Cook's, independent filtering | ≥ 10 counts in ≥ 5 samples; off; off (§7.2) | `gene_filter`, `cooks_filter: false`, `independent_filter: false` | yes (`refit_cooks` absent — Minor 8) |
| 17 | R8 rule / default set rule | ≥ 4/6 incl. FOXP3 or IKZF2; ≥ 3/5 (§7.2) | `gene_set_rule_R8`, `gene_set_rule_default` | yes; no R9 rule (Critical 1) |

Also checked equal: KUL3 n = 5 core / 6 border / 5 triples / support 4; 13 tumour-only patients; LR list of 8 pairs
and the two removals; 10,000 LR permutations; gene-set contents of `CAF_ACTIVATION`, `SPP1_TAM_CORE`,
`TREG_CANONICAL` (6 genes), `DISSOC_STRESS` (23 genes) match §7.1.

---

## Verified OK (do not redo)

- **Zero-in-both transform fix** is correct and is a trap case (§11.9).
- **Estimand and interval.** HL pseudomedian with the exact Walsh interval; the levels at n = 10, 6, 5 are correct
  (re-derived by hand); BCa is a sensitivity row only.
- **Family arithmetic.** m = 8, rank-1 threshold 0.00625; with n_used ≥ 9, `p_min_attainable` (0.0039 / 0.00195)
  is below it, so — once "usable" is defined after zero-dropping — no eligible target's verdict depends on the other
  targets. The 9/10 bar therefore does exactly what round 1 intended.
- **Annotation-sanity rows** are out of the confirmatory family, use their own vocabulary, are excluded from any
  "reproduced" count, and are visually separated in Fig. 6.
- **Aim 2** is consistency-only with no test, no q and no "replicated" in §4, §7.5, §10 Fig. 5 (Minor 4 is the one
  leftover sentence in §7.3).
- **Unpaired secondary** (13 vs 10) is a genuine independent-sample contrast and is never a verdict.
- **PyDESeq2 specification** (full-matrix dispersion, within-set BH afterwards, filters off, NA genes listed,
  complete-pair rule) is sound.
- **No data-dependent promotion** remains for C3/Aim 3c; C3 is a numeric pre-specified conditional, which is
  acceptable.
- **Domain C2** (`Unknown` excluded from numerator and denominator, sensitivity retaining them, 5-pp flag) is
  implemented consistently in §6, §7.2 and config.
- **Config ↔ plan**: 17 values spot-checked, no numeric disagreement; the only mismatches are rules missing from
  both (Critical 1, Major 1–3, Minor 1).
- Unit of analysis, pairing, no SMC+KUL3 pooling, compositional handling, exploratory firewall: unchanged and sound.

---

## Questions for the PI

1. **Expression "not reproduced" margin.** Critical 1 proposes ±log2 1.5 (0.585) on log2FC as the expression
   analogue of the 0.5-logit floor. Accept, or set another value — it must be fixed before the tag.
2. **R10/R11 minimum n = 20 of 23 tumours.** Accept (p < 0.05 then needs |ρ| ≳ 0.45), or prefer a different bar?
3. **C4 as a non-gating flag** (Major 3) gives up any claim that dissociation stress "does not differ" — at n = 10
   that claim cannot be supported anyway. Accept?
4. **Stress-adjusted sensitivity** as a covariate model rather than gene removal: accept, knowing it may absorb real
   biology when stress tracks tissue type?

---

NOTEBOOK ENTRY

## 2026-12-19 — biostatistician — Plan audit round 2 (pre-G1 short re-check): REVISE BEFORE PROCEEDING
What: Re-checked the round-2 `docs/study-plan.md` and `config/config.yaml` (commit `b130f42`) against every round-1
Critical/Major/Minor finding, verifying in the plan text and config rather than the change log; checked the new
verdict machinery for completeness, the co-primary count model for implementability in statsmodels, the C4 0.25
equivalence margin, and 17 config↔plan values. Wrote a synthetic-data script for the C4 margin and count-model
convergence (`qc/stats-audit/plan_r2_sims.py`, seed 20240101).
Why: G1 needs an APPROVE-class plan audit, and the tag freezes the rules; any rule missing now would be written after
unblinding.
Outcome: Verdict REVISE BEFORE PROCEEDING, text-only. Round-1 status: C-1 resolved (transform), C-2 resolved, C-3
partly; M-1, M-2, M-3, M-4, M-6, M-7, M-8, M-10 resolved; M-5 resolved in form; M-9 partly. New: Critical 1 — five of
eight confirmatory targets (R3, R5b, R9, R10, R11) have no operable verdict rule (no family p, §7.2 vs §7.4
pair-bar contradiction, 3-gene R9 vs a 5-gene rule, no R10/R11 rule, non-numeric R11 gate, m not fixed when a target
drops out). Major 1 — composition rule has an undefined case (q ≥ 0.05 with interval excluding 0), overlapping rows
without precedence, and "usable" not defined after zero-dropping. Major 2 — the beta-binomial "GLM with class"
is unpaired, statsmodels' binomial GLMM is Bayesian (no Wald CI), no separation fallback (R4 normals mostly k = 0).
Major 3 — C4's ±0.25 z interval margin is unattainable at n = 10 for any co-regulated stress set (exact-interval
half-width ≈ 0.7 × SD ≈ 0.3–0.6 z, analytic), C4's effect on verdicts is contradictory, and the stress-excluded
sensitivity is undefined and would be near a no-op. 11 Minor (incl. "nearest 95 %" level rule wrong at n = 6 and
sub-95 % at n = 9; precision-weight formula covers one member only). Replacement text given for each.
Config↔plan: no numeric disagreement in 17 values.
Negative results / dead ends: the simulation script was written but not run — the project compute tool was not
available in this session and the plain shell has no statsmodels; C4 figures are analytic approximations and the
verdict does not depend on them.
Next: study-designer inserts §7.4.1–7.4.3 and the C4 / count-model / stress-sensitivity paragraphs plus the listed
config keys; PI answers the four questions; orchestrator runs `qc/stats-audit/plan_r2_sims.py` in the project
environment and saves the log; then a round-3 check (paragraph-level, not a full audit) before the
`g1-plan-approved` tag.
Files: `docs/stats-audit/plan-round-2.md`, `qc/stats-audit/plan_r2_sims.py`.
