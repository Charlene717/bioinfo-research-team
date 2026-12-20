# Statistical audit — 2026-12-19 — round 1 (plan audit)

Scope: `docs/study-plan.md` (528 lines, DRAFT for G1), `PROJECT.md`, `CLAUDE.md`, `docs/compute.md`,
`docs/reproduction-targets.md`, `docs/domain-brief.md`, `docs/analysis-conventions.md`, `config/config.yaml`,
`tests/trap_targets.toml`, `tools/check-gates.sh`. No expression data were read and none exist yet
(`data/raw/`, `results/` are empty). Commit hash: not available — the project directory is not a git repository yet.
Verification: `qc/stats-audit/plan_r1_sims.py` (synthetic data only, seed 20240101; log in
`qc/stats-audit/plan_r1_sims.log`), run with `python3 -I qc/stats-audit/plan_r1_sims.py`.

Verdict: REVISE BEFORE PROCEEDING

The plan is unusually careful about the things that usually go wrong in this field (unit of analysis, pooling,
compositionality, circularity, confirmatory-vs-exploratory separation). The reason for REVISE is not sloppiness: it is
that three load-bearing pieces of the inference machinery — the empirical-logit transform at `k = 0`, the
estimand/interval pairing, and the arithmetic of the four-way verdict rule under BH — do not behave the way the plan
assumes, and all three can be fixed by editing text now, before any data are touched. Fixing them at G1 costs hours;
fixing them after Aim 1 has run costs the pre-specification.

---

## Pass-1 blind reading (what the plan, as written, will actually produce)

Read as a mechanical recipe, independently of the plan's own expectations:

1. **R4 (SPP1+ of myeloids, SMC) is the weakest link, not the strongest.** The SMC normal myeloid compartment holds
   ~369 cells over 10 samples (~37/sample). The sampling SE of the empirical logit at a true fraction of 5% is
   **0.85 logit at N = 20 and 0.67 at N = 37** (computed in the verification script), against an assumed
   between-patient SD of ~1 logit. So for R4 roughly half the variance of each paired difference is pipetting noise,
   not biology. My simulation of the plan's own primary test at n = 10, a true 1-logit shift and SD = 1 gives power
   **0.785 with no measurement noise, 0.505 with N_normal = 37, and 0.345 with N_normal = 20** (α = 0.05); at a
   Bonferroni-worst-case α = 0.05/11 the same numbers are 0.288 / 0.117 / 0.065. The plan's "~80% power for a 1-logit
   shift" is therefore the no-measurement-noise, no-multiplicity figure, and it is the most optimistic of the three.
   Because the literature effect for SPP1+ is several logit units, R4 may still come out; but if it does not, the
   honest reading will be "underpowered", and the plan should say so before the fact rather than after.
2. **Most non-significant targets will be labelled "inconclusive (underpowered)", and that is forced by arithmetic,
   not by the data.** "Not reproduced" requires a CI that excludes |Δ| ≥ 0.5. The median width of an exact
   distribution-free CI at n = 10 with SD = 1 is **1.39 logit** (simulation), so a CI narrow enough to sit inside
   ±0.5 essentially cannot occur. The four-way rule will in practice emit three verdicts, not four.
3. **The scorecard's "reproduced" count will be dominated by the three annotation-sanity rows** (R2, R5a, R8). These
   test whether labels carry the markers that defined them; they are near-certain positives, and a reader (or a
   figure) that counts "8/11 reproduced" will be counting circular rows.
4. **KUL3 will be judged by a looser standard than SMC, not a stricter one.** SMC needs q < 0.05 *and* a CI excluding
   0; KUL3 "replicated" needs only a CI excluding 0 — and at n = 5 a BCa bootstrap CI on the median excludes 0 in
   **7.5 % of runs when the null is true** (simulation), while the exact test at n = 5 can never reject at 0.05. The
   validation cohort is the one place where a false positive is cheapest to produce.
5. **The 23-vs-10 "unpaired" secondary is not unpaired.** The 23 SMC tumours include the 10 patients who also supply
   the normals, so the two Mann–Whitney groups share 10 patients.
6. Pseudoreplication: **clean**. Every statistic in Aims 1–3 is one value per patient per class; cells are never the
   unit; pseudobulk is per patient × class × population. This is the single best feature of the plan.

Main weakness in one sentence: the *design* is right and the *decision machinery* is not yet arithmetically
consistent with the sample sizes the design has.

---

## Pre-registration check

Not applicable in the usual form: the project is not under git (`git rev-parse` reports no repository), so no
`g1-plan-approved` tag exists and no diff is possible. This is itself the pre-registration risk for this project.

- Before G1 is declared, the repository must be initialised and `docs/study-plan.md` + `config/` committed and tagged
  `g1-plan-approved` (`tools/check-gates.sh` already requires the tag for G1, and will keep failing without it).
- `config/config.yaml` currently contains none of the plan's numbers (it still carries the template's
  `pseudobulk-edgeR`, which this project cannot run — the machine is Python-only, and the plan specifies PyDESeq2).
  The frozen thresholds (20/50 parent cells, 200 total cells, 7/10 and 5/5 pair rules, |Δ_logit| = 0.5, 10,000
  resamples, BH q = 0.05, seed) must be in `config/config.yaml` / `config/aim-*.yaml` **at the tag**, otherwise the
  "single source of parameters" rule leaves the actual thresholds unversioned and a later silent change invisible to
  `git diff g1-plan-approved -- config/`.

---

## Critical (invalidates a claim)

### C-1. The empirical logit manufactures a large, depth-driven paired difference when the subtype is absent in both samples — and this is most likely exactly where R4 lives

**Location.** §7.2 composition table, "Transform": `logit((k + 0.5) / (N + 1))`; §6 inclusion thresholds; §8
(myeloid compartment).

**Issue.** With k = 0 in both members of a pair the transform does **not** return a zero difference; it returns a
difference determined entirely by the two denominators. From the verification script:

| N_normal | N_tumour | Δ returned when k = 0 in both |
|---|---|---|
| 20 | 500 | **−3.20 logit** |
| 37 | 500 | **−2.59 logit** |
| 20 | 50 | **−0.90 logit** |

Tumour myeloid compartments in SMC are an order of magnitude larger than normal ones, so every pair in which `SPP1+`
is unobserved in both samples contributes a **large negative** (anti-hypothesis) difference of up to ~3 logit — larger
in magnitude than the biological effect being tested, and with a sign that is pure library-size artefact. The same
applies to any sparse subtype in R1/R6/R7 and, with the opposite sign, to pairs where the subtype is absent only from
the smaller sample. This single defect can flip the direction of R4, is invisible in a p-value, and would be scored by
the plan as evidence about the paper.

**Why it matters.** The primary estimand of the primary target family is computed on this transform.

**Concrete fix (plan text).** In §7.2, replace the "Transform" row with:

> Transform: `logit((k + 0.5) / (N + 1))`. **Pairs with k = 0 in both members contribute a difference of exactly 0**
> and are handled by the pre-specified `zero_method` below; their count is reported in the scorecard
> (`n_pairs_zero_both`). **Pairs with k = 0 in one member only are reported separately** with the denominators shown,
> and the target additionally carries the beta-binomial estimate (below), because the continuity correction makes the
> magnitude of such a difference depend on N.

and add, to the same table, a new row making the **count model co-primary where it matters**:

> Co-primary for any target in which ≥ 2 pairs have k = 0 in either member (expected for R4 in SMC): a paired
> beta-binomial / binomial GLMM on (k, N − k) with a patient random intercept and `class` as fixed effect, reported
> with its Wald CI on the log-odds ratio. The rank test and the count model must agree in sign for a "reproduced"
> verdict; disagreement → *inconclusive (transform-sensitive)*.

**How to verify the fix.** Re-run `qc/stats-audit/plan_r1_sims.py` section (4): with the amended rule the k = 0/k = 0
pairs give Δ = 0 regardless of N. Additionally, the trap test for denominators in `tests/trap_targets.toml`
(`proportions`) must be connected with a synthetic case containing a zero-count subtype in both members of a pair and
unequal denominators; the expected answer is a zero difference.

### C-2. The primary interval does not match the primary test, and at n = 5–6 it becomes the only significance device — an anti-conservative one

**Location.** §3 "Primary estimand" (median paired difference, BCa bootstrap); §7.2 "Effect size"; §7.4 verdict rule
("the 95 % CI excludes 0"); §7.5 Aim-2 rules.

**Issue.** Three separate problems in one place.

1. *Estimand/test mismatch.* The test is the Wilcoxon signed-rank, whose point estimate and distribution-free interval
   are the **Hodges–Lehmann pseudomedian** (median of Walsh averages), not the sample median. The plan reports a
   median with a bootstrap CI next to a p-value from a different functional, so p and CI can disagree with no
   resolution rule.
2. *BCa at n = 10 is not better than the exact alternative — it is worse.* Simulation (400 reps, true centre 1,
   n = 10, Gaussian differences): BCa-on-the-median coverage **0.927**, median width 1.43; exact Hodges–Lehmann
   (Walsh-average) interval coverage **0.945**, guaranteed level 0.9512, median width **1.39**. BCa needs the
   acceleration/bias terms to be estimable from 10 jackknife replicates of a *median*, which is a step function of the
   data — the usual reason BCa misbehaves on medians at small n. The exact interval is distribution-free, cheaper, and
   has a guaranteed level.
3. *At n = 5 the bootstrap CI becomes the test.* §7.3 correctly notes that KUL3 core-vs-normal (n = 5) cannot reach
   p < 0.05 under any effect size, and §7.5 therefore judges replication by "CI excludes 0". But a BCa CI on the
   median at n = 5 **excludes 0 in 7.5 % of simulated runs when the true centre is 0**, i.e. the cohort where the plan
   says inference is impossible is given the one criterion with a >5 % false-positive rate. "Replicated" in KUL3 can
   then be declared where the exact test is definitionally silent.

**Concrete fix (plan text).**

- §3: replace "The median paired within-patient difference in the logit …; Interval: BCa bootstrap over patients" with
  "The **Hodges–Lehmann pseudomedian** of the paired within-patient differences in the logit …; **interval: the exact
  distribution-free Walsh-average interval** at the attainable level nearest 95 % (0.9512 at n = 10, 0.9375 at n = 5,
  0.9688 at n = 6), whose exact level is printed in the scorecard. The BCa bootstrap median and CI are reported as a
  sensitivity row, never as the decision statistic."
- §7.4: "the 95 % CI excludes 0" → "the exact Walsh-average interval excludes 0".
- §7.5: delete criterion (ii) "the 95 % CI excludes 0" from the **Replicated** definition for KUL3 and replace the
  Aim-2 rule with a purely descriptive-consistency rule: `Directionally consistent` = same sign as SMC **and**
  interval overlapping the SMC interval; `Not consistent` = opposite sign with non-overlapping intervals; **no KUL3
  verdict uses the word "replicated" on the basis of an interval alone at n = 5**. Add one sentence: "Because n = 5–6
  admits no test at the 0.05 level, Aim 2 is a consistency check and is reported as such in every table, figure and
  sentence."
- Add the attained CI level as a scorecard column (`ci_level_exact`) next to `p_min_attainable`.

**How to verify the fix.** `qc/stats-audit/plan_r1_sims.py` section (3) reproduces all of the numbers above
(`python3 -I qc/stats-audit/plan_r1_sims.py`); re-running it after the change should show the Walsh interval used for
the decision and the H0 false-exclusion rate at n = 5 back at or below the nominal level.

### C-3. The four-way verdict rule is not arithmetically coherent with the sample sizes, and the composition of the BH family changes the verdicts of the scientific targets

**Location.** §7.3 (one confirmatory family of ~11 targets, BH q < 0.05), §7.4 (verdict table), §6 (≥ 7/10 usable
pairs), §4 Aim-1 success criterion.

**Issue.** Four interlocking arithmetic problems.

1. *"reproduced" is conditionally unattainable below 10 usable pairs.* BH at rank r with m = 11 needs
   p < r × 0.05/11. The smallest attainable exact two-sided p is 2/2^n. So a target with 7 usable pairs
   (p_min = 0.0156) can reach q < 0.05 **only if at least 3 other family members have smaller p**; with 8 pairs
   (0.0078) it needs at least 1; with 5 pairs (0.0625 > 11 × 0.05/11) it can **never** reach it. The plan's §6 rule
   says 7/10 pairs is enough to "test" a target, but the verdict rule can then only return *not reproduced* or
   *inconclusive* for it, depending on other targets.
2. *Verdicts are therefore coupled across targets* — and the three **annotation-sanity rows (R2, R5a, R8) are
   near-certain extreme positives** that will occupy ranks 1–3 and raise the BH threshold for the scientific targets
   from 0.0045 (rank 1) to 0.018 (rank 4). Whether R1/R4/R7 are called "reproduced" thus depends on the inclusion of
   circular rows. This is BH-family padding, and it is the kind of thing an external referee finds immediately.
3. *"not reproduced" is effectively unreachable.* It requires a CI excluding |Δ| ≥ 0.5 in the predicted direction;
   simulated median exact CI width at n = 10 with SD = 1 is 1.39 logit (§Pass-1 point 2). The branch will essentially
   never fire, so a genuinely null target is reported as "inconclusive" — which is honest but means the minimal
   interesting effect of 0.5 is decorative rather than operative.
4. *The rule's wording is ambiguous and therefore gameable after unblinding.* "a CI that excludes |Δ| ≥ 0.5 in the
   predicted direction" does not say whether it means (CI ⊂ (−0.5, 0.5)) or (upper bound < 0.5 for a predicted-up
   target). The two differ for a CI like (−1.2, 0.3).

**Concrete fix (plan text).**

- §7.3, family 1: **remove R2, R5a and R8 from the confirmatory BH family** and place them in a third, separately
  labelled family, "**Annotation-sanity family (not evidence about the paper)**", with BH applied within it; the
  confirmatory family becomes R1, R3, R4, R5b, R7, R9, R10, R11 (m = 8). Add: "No count of 'reproduced' targets
  anywhere in the outputs may include annotation-sanity rows; their verdicts use the vocabulary
  *label-consistent / label-inconsistent / not testable*, never *reproduced*."
- §7.3, add: "**Attainability is printed per row.** For each target the scorecard reports `p_min_attainable` at the
  **actual** number of usable pairs and the BH threshold at rank 1 (0.05/m). A target whose `p_min_attainable`
  exceeds 0.05 cannot be 'reproduced' and is pre-declared **inconclusive (underpowered by design)** irrespective of
  its p-value, so that verdict never depends on the rest of the family."
- §7.4, "not reproduced": replace with the explicit equivalence statement "the exact interval lies **entirely inside
  (−0.5, +0.5)** (an effect smaller than the minimal interesting effect in either direction), **or** the interval
  excludes 0 in the opposite direction". Add a note: "At n = 10 with a between-patient SD of ~1 logit the interval is
  about 1.4 logit wide, so this branch will rarely fire; a non-significant target will usually be *inconclusive*. This
  is stated in advance so that the frequency of 'inconclusive' is not read as evasion."
- §6: raise the usable-pair requirement for a *confirmatory* verdict from "≥ 7 of 10" to "**≥ 9 of 10** for a verdict
  of reproduced / not reproduced; 7–8 pairs → the target is run and reported but pre-declared *inconclusive
  (underpowered by design)*", and record the change in §13.

**How to verify the fix.** The attainability arithmetic is reproduced by
`python3 -I -c` in the verification log (n = 5…10 → min BH q at rank 1 of 0.69, 0.34, 0.17, 0.086, 0.043, 0.022);
after the amendment, the scorecard generator must emit `p_min_attainable` from the realised pair count, and a unit
test should assert that a synthetic target with 7 usable pairs receives *inconclusive (underpowered by design)*
regardless of its p-value.

---

## Major (weakens a claim / likely referee objection)

### M-1. The "23 tumours vs 10 normals" secondary contrast is not independent

§6 "Groups" and §7.2 "Secondary". The 23 SMC tumours include the 10 patients who also contribute the normals, so the
Mann–Whitney groups overlap in 10 of 23 patients; the independence assumption fails and the HL shift CI is
mis-calibrated in an unknown direction.
**Fix.** Replace with: "Secondary (independent-sample version): the **13 tumour-only patients** (SMC11, SMC14–25) vs
the 10 normals, Mann–Whitney with Hodges–Lehmann shift and exact CI; the 10 paired patients are not double-counted.
Reported as descriptive support for the paired result, never as a verdict." If the 23-vs-10 version is also wanted, it
must be labelled "overlapping samples — descriptive only, no p-value".
**Verify.** Check the sample sheet column `matched_pair_id` is used to exclude paired patients from the unpaired arm;
add this as a case in the `proportions` trap wrapper.

### M-2. Binomial GEE with 10 clusters: sandwich SEs are substantially anti-conservative and no small-sample correction is specified

§7.2 "Sensitivity 2 (count-based)". With 10 (KUL3: 5) clusters the empirical sandwich variance is known to be
downward-biased and the Wald z-reference compounds it; the plan specifies "robust SE" with no correction and no
reference distribution.
**Fix.** Amend to: "GEE with the **Mancl–DeRouen (or Kauermann–Carroll) bias-corrected** sandwich variance and a
**t(n_clusters − p)** reference distribution; `cov_type` and the correction are named in `config/aim-1.yaml`. Because
10 clusters is below the usual rule of thumb (≈ 30–40) for sandwich estimation, the **primary count-based sensitivity
is instead a paired beta-binomial / binomial GLMM with a patient random intercept** (which also supplies the
co-primary model required by C-1); GEE is reported as a secondary row with its known small-sample bias stated."
**Verify.** Simulate 10 clusters under H0 with the plan's denominators and confirm the Type-I error of the corrected
GEE and of the beta-binomial (extend `qc/stats-audit/plan_r1_sims.py`); the uncorrected GEE is expected around
0.08–0.12.

### M-3. The ≥ 20-cell denominator is kept but not compensated: precision differences between patients are ignored by a rank test

§6 and §8. At N = 20 the sampling SE of the empirical logit (p ≈ 0.05) is 0.85 logit, at N = 37 it is 0.67, at N = 300
it is 0.26. The signed-rank test weights all pairs equally, so the noisiest patients carry the same weight as the
best-measured ones, and `docs/domain-brief.md` artefact 8 explicitly asks for weighting.
**Fix.** Keep 20 as the inclusion bar (the alternative loses R4 entirely) but add to §7.2: "Because per-patient
precision varies ~3-fold, every composition target additionally reports (a) the **precision-weighted** paired estimate
(inverse-variance weights `1/(1/(k+0.5) + 1/(N−k+0.5))`, both members combined) and (b) the beta-binomial estimate of
C-1. A target whose sign is not stable across the rank, weighted and count estimates is reported as
*inconclusive (estimator-sensitive)*." Add the per-sample parent-cell counts and per-pair logit SEs as scorecard
columns so a reader can see the precision spread.
**Verify.** §(4) of the verification script prints the SEs; the three-estimator agreement rule is checkable from the
scorecard.

### M-4. The power statement in §8 omits both measurement noise and multiplicity, and R4 should be pre-declared underpowered in SMC

§8 bullet 1 ("10 pairs give ~80 % power … for about 1 logit"). My simulation reproduces 0.785 for the idealised case
but gives 0.505 (N_normal = 37) and 0.345 (N_normal = 20) once the binomial sampling of the small normal myeloid
compartment is included, and 0.117 / 0.065 at a worst-case multiplicity-adjusted α.
**Fix.** Replace the bullet with the simulated table (idealised / N = 37 / N = 20, at α = 0.05 and at α = 0.05/m),
cite `qc/stats-audit/plan_r1_sims.py` as its source, and add: "**R4 in SMC is pre-declared power-limited**: unless the
true shift exceeds ~2 logit, the expected verdict is *inconclusive (underpowered)*. The literature shift (`qi2022fap`,
~11.6 % vs ~0.68 % of myeloid cells) is larger than this, so R4 is informative only for an effect of that magnitude;
anything smaller is not detectable here and will not be reported as absence."
**Verify.** Re-run the script; the numbers are in `qc/stats-audit/plan_r1_sims.log` §(2).

### M-5. Several pass/decision rules are not numeric and can be settled after seeing the result

- C3 (§7.0): "an `SPP1+` pseudobulk whose *SPP1* signal comes with a **high** epithelial ambient score and **without**
  *TREM2*/*APOE*/*APOC1* fails" — "high" and "without" are undefined.
- C4 (§7.0): pass = "paired tumour−normal difference has a 95 % CI containing 0". This is accepting the null: at
  n = 10 the CI is wide, so the control passes almost by construction and cannot fail in the way it is meant to.
- R2 (§7.2): "higher … in a **majority** of patients"; R5a: "in **most** patients" — no number.

**Fix.** Make each numeric: C3 → "fails if the `AMBIENT_EPI` score of the `SPP1+` pseudobulk exceeds the 90th
percentile of the other myeloid subtypes' scores in the same sample **and** the mean of (*TREM2*, *APOE*, *APOC1*) is
below the median of the other myeloid subtypes"; C4 → an **equivalence** rule: "pass = the 95 % CI of the paired
`DISSOC_STRESS` difference lies entirely within ±0.25 score units (margin fixed here); a CI that merely contains 0
while extending beyond the margin is **not** a pass but 'inconclusive', and the stress-excluded analysis becomes
co-primary"; R2/R5a → "in **≥ 8 of 10** SMC patients (≥ 5 of 6 KUL3)". Also fix §7.0's "ranks first (or in the top 2)"
for C2 by naming which compartments may legitimately swap.
**Verify.** Every pass rule in §7.0 should be expressible as one inequality on a column of a `results/tables/*.tsv`;
a referee reading the table alone should reach the same pass/fail.

### M-6. Pseudobulk DE: the usable-pair rule, dispersion estimation, independent filtering and Cook's filtering are unspecified

§7.2 "Expression targets". (a) The "≥ 7/10 usable pairs" rule is written only for composition targets; R5b in SMC
(myeloid pseudobulk, ~37 normal cells/sample with a 20-cell minimum) may lose several pairs with no stated
consequence, and the plan nowhere says how many pairs must survive. (b) BH "within the target's gene set" is correct
only if dispersion is estimated on the **full** filtered gene matrix and the 5-gene subset is taken afterwards —
otherwise dispersion trend and size factors are estimated from 5 genes. (c) PyDESeq2's Cook's-distance outlier
replacement/filtering and independent filtering silently set p-values to NA; at 20 samples with a 10-level patient
factor this can remove exactly the sparse genes of interest (*FOXP3*, *TGFB1*, *PDCD1*). (d) A design with
`~ patient + population` and 10 patients leaves 9 residual df; that is fine, but it must be stated that patients with
only one of the two groups are dropped (the model is otherwise rank-deficient).
**Fix.** Add to §7.2, before the target table: "Pseudobulk DE runs on the **full gene matrix** after low-count
filtering (genes with ≥ 10 counts in ≥ 5 samples — threshold fixed here); size factors and dispersions are estimated
there; BH is then applied **within the pre-specified gene set only**, and the gene's rank in the full table is
reported (`docs/analysis-conventions.md`). **`cooks_filter` and independent filtering are disabled** and any gene with
NA statistics is listed. A patient contributes only if **both** groups of the contrast pass the 20-cell minimum;
**≥ 7 of 10 complete pairs** are required for an expression verdict, otherwise *inconclusive (underpowered)*; the
number of complete pairs is a scorecard column."
**Verify.** The `de` and `de_from_cells` entries in `tests/trap_targets.toml` must be connected before any expression
target is interpreted (see M-8); the synthetic trap already covers contrast direction and ID matching.

### M-7. The gene-set scores are unstandardised means of log pseudobulk and will track depth and set size

§7.0 (C4, C6), §7.1, §7.2 (R2, R3, R5a, R8, R9), §7.6 (3c). A "mean of log-normalised pseudobulk of the frozen list"
is dominated by the most highly expressed member (*COL1A1* in `ECM_CORE`, *HSPA1A* in `DISSOC_STRESS`) and is not
comparable across samples with different complexity.
**Fix.** Specify once, in §7.1: "Every gene-set score is computed as the mean of **per-gene z-scores across the
samples being compared** (or `scanpy.tl.score_genes` with a size-matched, expression-binned control set — one method,
named in `config/`, fixed here), on log1p-CP10K pseudobulk; the per-gene values are always reported alongside the
score so that a score driven by one gene is visible." For Aim 3c, add: "the co-occurrence score is computed on
z-scored expression and is additionally reported after regressing out log(cells in sender) and log(cells in receiver),
because a product of two expression values tracks compartment size."
**Verify.** For any target, the score verdict and the per-gene table must agree in sign; a score whose direction is
carried by a single gene is flagged in the scorecard `notes`.

### M-8. No primary analysis is connected to the trap tests yet

`tests/trap_targets.toml` has every entry empty (`de`, `de_from_cells`, `proportions`, `roundtrip`), so all trap tests
are SKIPPED. §11 item 9 does instruct the analyst to add the wrappers, which is why this is Major and not Critical,
but at present the two traps that guard this plan's two central operations — sample-level inference with correct
denominators, and ID-matched pairing — are not connected.
**Fix.** Add to §11 item 9 the explicit gate: "`proportions` (within-compartment denominators, zero-in-both pairs,
pairing by `matched_pair_id`) and `de`/`de_from_cells` (patient-level aggregation, contrast direction) must be
connected in `tests/trap_targets.toml` and `make test` must pass **before any target verdict is written to the
scorecard**; a verdict produced while its trap is unconnected is not reportable." Also add a `make baseline` step
before any rerun of a target.
**Verify.** `make test` output must show the traps as PASSED, not SKIPPED.

### M-9. Data-dependent promotion of sensitivity analyses to co-primary is a researcher degree of freedom

§7.0 C4 failure action and §9 risk 5 ("the stress-gene-excluded sensitivity becomes **co-primary**"); §7.0 C3 ("Aim 3c
downgraded to descriptive"). Which analysis is primary then depends on a result computed from the data.
**Fix.** Either (preferred) make the stress-gene-excluded analysis **unconditionally co-primary for every expression
target** — it costs nothing and removes the choice — or state exactly which statistic, with which threshold, triggers
the promotion and that the originally-primary version is still reported in full with its verdict unchanged. Same for
C3/Aim 3c. One sentence in §7.0 and a row in §13.
**Verify.** The scorecard should contain both versions of every expression target regardless of control outcomes.

### M-10. R6/3b sample sizes are internally inconsistent, and Aim 3's "would support" rules are stated without any uncertainty criterion

§6 (KUL31-T excluded → core contrasts at n = 5) vs §7.6 3b ("descriptive with n = 6", monotone ordering in ≥ 5 of 6
patients) and §7.2 R6 ("KUL3 only, n = 5"). If KUL31-T is excluded, the normal→border→core ordering has 5 complete
triples, not 6; "≥ 5 of 6" is then unreachable or refers to a different denominator. In 3a the support rule is
"positive partial ρ for all three pairs, stable under leave-one-out" with no interval criterion, although partial
Spearman with three adjustment variables at n = 23 has roughly ±0.4 of CI half-width (the plan's own §8 figure).
**Fix.** §7.6 3b: "n = 5 complete triples after the KUL31-T exclusion (KUL31 shown descriptively with its counts);
support = monotone ordering in ≥ 4 of 5 patients, and the minimum attainable p of the trend test (n = 5) is printed."
§7.6 3a: add "support additionally requires each partial ρ's bootstrap CI to exclude 0 **and** the leave-one-out range
of ρ to stay on one side of 0; otherwise the ledger row is *inconclusive*. No multiplicity correction makes a n = 23
partial correlation confirmatory — the row is exploratory in every output."
**Verify.** The Aim-3 tables should carry `n_used`, `p_min_attainable` and the LOO range in every row.

---

## Minor (reporting, clarity)

1. **`scipy.stats.wilcoxon` tie and zero handling is not pre-specified.** Logit differences from discrete counts can
   tie exactly in |Δ| (identical k/N in two pairs), and the exact method's null distribution assumes no ties. I
   confirmed scipy returns an exact p anyway, and that the three `zero_method` options give different p (0.0078 vs
   0.0098 on a test vector). Pre-specify `zero_method="wilcox"` (with C-1's zero-in-both rule), state that ties in |Δ|
   switch the test to the **sign-flip permutation p on the observed ranks** (which stays exact), and record the
   realised n after zero-dropping in the scorecard, because it changes `p_min_attainable`.
2. **`config/config.yaml` contradicts the plan** (`de: method: pseudobulk-edgeR`, `fdr: 0.05`, empty gene-set
   version). Update to PyDESeq2 and the plan's thresholds before the G1 tag (see pre-registration check).
3. **§7.3 lists minimum attainable p for n = 10/6/5 but the scorecard column is per row** — good; state explicitly
   that the printed value uses the realised pair count, not the design n.
4. **R9's "Treg-excluded" version does not remove all composition confounding.** Removing Tregs leaves the CD8/
   exhausted-fraction shift, which can produce the same checkpoint signal. Add the plan's own convention
   (`docs/analysis-conventions.md`: decompose proportion shift vs within-population change) as an explicit requirement
   for R9: report the subtype composition of the T-cell pseudobulk per sample alongside the gene effects.
5. **§7.0 C6 ("≥ 8 of 10 pairs")** is a good numeric positive control; add what happens at exactly 7/10 (currently
   undefined between "pass" and "STOP all biology").
6. **Bootstrap resample count (10,000) and seed are specified — good.** Add that bootstrap CIs on a Spearman ρ at
   n = 23 are reported with the exact-permutation p as the primary uncertainty statement (as §7.2 already does) and
   that the ρ CI is **not** used for any verdict.
7. **Figure 6 (scorecard as a figure)** will be read as a tally. Require that annotation-sanity rows are visually
   separated and that the figure caption carries the number of targets that were *inconclusive by design*.
8. **§5.1 says KUL3 has `SPP1+A` (103) / `SPP1+B` (634) cells.** State in §7.2 that pooling is at the **cell** level
   before the denominator is formed (not an average of two fractions).
9. The two `[CITATION NEEDED]` markers in §7.1 (dissociation-stress list, ambient reference) must be resolved before
   the tag, since the gene lists they justify are frozen by it.

---

## Verified OK (do not redo)

- **Unit of analysis.** Patient throughout Aims 1–3; cells explicitly denied replicate status (§6, §13); pseudobulk is
  per patient × class × population; no cell-level test anywhere in the plan. Correct, and correctly justified with
  `squair2021pseudobulk` / `zimmerman2021pseudorep`.
- **Pairing.** Paired design used where it exists; core and border never pooled; no pooled SMC + KUL3 analysis
  anywhere, with the correct reason (cohort perfectly confounded with country/centre/handling/batch). This removes the
  most common fatal error in two-cohort single-cell papers.
- **Compositionality.** Within-compartment denominators as primary, CLR across sibling subtypes as sensitivity,
  count-based model as sensitivity, overall fractions descriptive only, "fraction of recovered cells" wording
  mandated. The three Aim-3a fractions genuinely have three different denominators, and the plan's reasoning about
  what that does and does not fix is correct.
- **Minimum attainable p-values.** §7.3's values are right: I enumerated the exact null at n = 5, 6, 10 and obtained
  0.0625, 0.03125, 0.00195 as the smallest two-sided p, and the plan's conclusion that KUL3 core-vs-normal cannot
  reach q < 0.05 is correct (it cannot even reach p < 0.05).
- **Exclusions pre-specified.** KUL31-T (75 cells) excluded by a rule written before the data, with the consequence
  (n = 5) stated; the 200-cell and 20/50-cell thresholds are fixed and their effects named; D2/D3 put the choice to
  the PI in advance.
- **Circularity.** R2, R5a, R8 are identified as annotation-sanity rather than evidence (§13), the R11 FAP gate is a
  genuine safeguard against importing `qi2022fap`'s label, R9-vs-R7 mechanical coupling is recognised and handled by
  the Treg-excluded primary, and Aim 3d re-clustering is firewalled from Aims 1–2. My Critical C-3 concerns where
  those rows sit in the BH family, not whether the plan understands the problem.
- **Exploratory labelling.** Aim 3 is a closed list of four analyses with an `exploratory_` file prefix, a hypothesis
  ledger with "mechanism established: NO" in every row, and a ban on mechanism/discovery wording; R6 was correctly
  demoted out of the confirmatory family when its label turned out to be absent in SMC. I found **no confirmatory
  language leaking into Aim 3** in the current draft.
- **Pre-specification discipline.** Gene sets frozen with symbols; "no count matrix has been read" statement; decision
  log already populated with 11 dated rows including the deviations from `docs/reproduction-targets.md` (R2
  comparator, *ACTG2*/*MYH11*, dropped CNV control). This is better than most pre-registrations.
- **Honest power framing.** §8's closing paragraph and the pre-authorisation of "inconclusive (underpowered)" as an
  acceptable outcome are exactly right in spirit; my M-4 is about the numbers in it, not the framing.

---

## Questions for the PI

1. **C-1 and M-3 both push toward making a paired beta-binomial / GLMM co-primary for R4.** That is a second primary
   model for one target. Do you accept the co-primary (sign agreement required), or would you rather pre-declare R4 in
   SMC as *inconclusive by design* and treat KUL3 (where normal myeloid compartments are larger) as the only place the
   SPP1+ composition statement is assessed?
2. **C-3 removes R2/R5a/R8 from the confirmatory family and raises the usable-pair bar to 9/10.** Both make
   "reproduced" rarer and the scorecard more conservative. Confirm that a scorecard with, say, two "reproduced" rows
   and six "inconclusive" rows is an acceptable deliverable — the plan already says success is a complete and honest
   scorecard, and this makes that literal.
3. **Minimal interesting effect.** 0.5 logit (OR 1.65) is defensible as a biological floor, but at n = 10 it cannot be
   excluded by any attainable interval (C-3.3). Do you want to keep 0.5 as a *stated but rarely operative* floor
   (recommended, honest), or raise the "not reproduced" margin to something attainable (≈ 1.4 logit at n = 10), which
   would let the plan sometimes say "the effect is genuinely small" at the cost of a much weaker claim?
4. **Aim 2 vocabulary.** I recommend deleting "replicated" from the KUL3 verdict set entirely (C-2.3). Is a purely
   consistency-based Aim 2 — "same sign, overlapping interval, no test" — acceptable as the validation deliverable?
5. **Git.** G1 cannot pass `tools/check-gates.sh` until the project is a git repository with the tag
   `g1-plan-approved`. Shall the orchestrator initialise it and move the plan's thresholds into `config/` before the
   tag, so later changes are diffable?

---

NOTEBOOK ENTRY

## 2026-12-19 — biostatistician — Plan audit round 1 (pre-G1): REVISE BEFORE PROCEEDING
What: Audited `docs/study-plan.md` against the G1 checklist (unit of analysis, paired design at n = 10/5–6,
compositionality, multiple-testing families, pseudobulk DE, circularity, Aim-3 exploratory labelling, controls, power)
without reading any expression data; verified the statistical claims by simulation on synthetic data
(`qc/stats-audit/plan_r1_sims.py`, seed 20240101).
Why: Gate G1 requires an APPROVE-class plan audit; the plan's decision machinery had to be checked arithmetically
before thresholds are frozen by a tag.
Outcome: Verdict **REVISE BEFORE PROCEEDING**. Three Critical findings — (C-1) `logit((k+0.5)/(N+1))` returns a
−3.2-logit paired difference when a subtype is absent in both members of a pair with unequal denominators, which can
flip R4's direction; (C-2) the primary estimand (median + BCa) does not match the primary test (signed-rank/
Hodges–Lehmann), BCa under-covers at n = 10 (0.927 vs exact 0.945, and wider) and at n = 5 excludes 0 in 7.5 % of null
runs while serving as Aim 2's only significance criterion; (C-3) the four-way verdict rule is arithmetically
incoherent — "reproduced" is unattainable below ~9 usable pairs after BH over 11, "not reproduced" needs a CI inside
±0.5 when the attainable width is ~1.4, and the three annotation-sanity rows pad the BH family and so change the
scientific targets' verdicts. Ten Major findings, incl. the 23-vs-10 "unpaired" contrast sharing 10 patients, GEE
sandwich SEs at 10 clusters with no small-sample correction, unweighted rank test despite 3-fold precision differences
between patients, an optimistic power statement (simulated power at a 1-logit shift: 0.785 idealised, 0.505 at
N_normal = 37, 0.345 at N = 20; 0.12/0.065 under multiplicity), non-numeric C3/C4/R2/R5a pass rules, unspecified
PyDESeq2 dispersion/Cook's/independent-filtering and no usable-pair rule for expression targets, and all four trap
tests unconnected. Verified sound: patient-level inference throughout, no pooling of cohorts or core/border,
compositional handling, pre-specified exclusions, circularity awareness, exploratory labelling, and the stated minimum
attainable p-values (re-derived: 0.0625 / 0.03125 / 0.00195 at n = 5/6/10).
Negative results / dead ends: BCa was checked in the hope it was adequate at n = 10 — it is not better than the exact
Walsh-average interval on any criterion I tested (coverage, width, cost), so the "BCa is standard" defence does not
survive simulation. Statsmodels is not installed on this machine, so the GEE small-sample Type-I check (M-2) was
scoped but not run; it is left as a follow-up for whoever installs the analysis environment.
Next: study-designer amends §3, §6, §7.0, §7.2, §7.3, §7.4, §7.5, §7.6, §8 and logs each change in §13; PI answers the
five questions (esp. the R4 co-primary and the Aim-2 vocabulary); repository initialised and plan thresholds moved
into `config/` before the `g1-plan-approved` tag; then a short re-check (not a full round) can confirm the changes.
Files: `docs/stats-audit/plan-round-1.md`, `qc/stats-audit/plan_r1_sims.py`, `qc/stats-audit/plan_r1_sims.log`.
