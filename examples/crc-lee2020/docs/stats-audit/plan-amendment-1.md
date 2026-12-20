# Statistical audit — 2026-12-19 — plan amendment 1 (control C8 detection rule; 20-cell minimum reading)

Scope: `docs/study-plan.md` (§6 numerator/denominator and inclusion thresholds, §7.0 C8 row, §8, §9 row 1, §12, §14),
`config/config.yaml` (`controls`, `inclusion`, `gene_sets.PAIR_IDENTITY`), `analysis/06_controls_c1_c8.py`,
`analysis/03_sample_sheet.py` (min-20 columns only), `results/tables/c8_sample_detection.tsv`,
`results/tables/c8_pair_identity.tsv`, `data/processed/sample_sheet.tsv` (cell-count columns only),
`notebook/LAB-NOTEBOOK.md` (last two entries). Commit `ea2d8f7`; working tree clean.
Not opened: any expression matrix, any pseudobulk table, any gene other than *XIST*, *RPS4Y1*, *DDX3Y*, and
`results/tables/cell_counts_by_sample.tsv` (subtype counts = composition-target numerators).
Verification script: `qc/stats-audit/plan_amend1_c8.py` → `qc/stats-audit/plan_amend1_c8.log`
(`python -I qc/stats-audit/plan_amend1_c8.py > qc/stats-audit/plan_amend1_c8.log`).

Verdict: AMENDMENT RECOMMENDED

## 0. Pre-registration check

`git diff g1-plan-approved -- docs/study-plan.md config/` is empty, and no `g1-plan-amend-*` tag exists. The plan and
config are exactly as frozen. The C8 row as frozen says "*XIST* and *RPS4Y1*/*DDX3Y* pseudobulk detection status
agrees" and gives **no numeric detection rule**. `config: controls` has only `C8_discordant_pairs_max: 0` and
`C8_on_unresolved`. The 1-UMI threshold is a command-line default of `06_controls_c1_c8.py` (`--min-umi 1`, "not a
config key"). It is not a pre-specified rule. So this is a gap in the frozen plan, and §7.0's requirement that "every
pass rule … is one numeric inequality on a named column" is not met for C8. Closing the gap is a **post-data
amendment to a control**. It must be logged as a deviation (§14) and tagged `g1-plan-amend-1`, and the superseded
1-UMI result stays in the record.

**Unblinding: I agree that defining the rule now unblinds no target.** The two C8 tables hold only the raw UMI and
CP10K of *XIST*, *RPS4Y1* and *DDX3Y* and each sample's total UMI. None of these is an outcome, a numerator or a
denominator of any reproduction target (R1-R12) or of controls C2-C7. Sex is not a covariate in any model. The
sample-sheet columns used in §6 below are compartment-level cell counts (`n_ct_*`, `n_parent_usable_*`). These are
denominators already visible in the annotation metadata before G1. No subtype count was opened.

## 1. Mis-pairing or an inadequate detection rule? — The rule

Per-sample signals (all-cell pseudobulk): `X = XIST_cp10k`, `Y = RPS4Y1_cp10k + DDX3Y_cp10k`.

- **The signal is cleanly bimodal in all 51 samples.** 27 samples are XIST-dominant: X = 0.605-3.637 CP10K, Y at most
  0.00118 CP10K (at most 3 UMI), and the smallest X/Y ratio among those with any Y UMI is 634. 24 samples are
  Y-dominant: Y = 2.23-6.07 CP10K in the 19 paired samples (0.090-6.07 counting the tumour-only ones), X at most
  0.100 CP10K (at most 39 UMI), and the smallest Y/X ratio is 39.7 (KUL28-N).
- **Every patient has one sex across all of its samples** (tumour, normal and border). This holds for all 29 patients
  (log, "Patient consistency").
- **The 1-UMI rule fails because of stray molecules, not because the pairing is wrong.** 24 of 51 samples carry 1-39
  UMIs of the opposite-sex gene among 0.74-51 million UMIs. That is at most 0.10 CP10K, which is 6-fold to more than
  1,000-fold below the sample's own dominant signal. Each of the 7 "discordant" pairs comes from a stray count in one
  member only:

| Pair | Source of 1-UMI "discordance" |
|---|---|
| KUL21 T-N | KUL21-T: 1 *DDX3Y* UMI (female, X = 3.44) |
| KUL21 B-N | KUL21-B: 1 *DDX3Y* UMI (female, X = 3.64) |
| KUL28 B-N | KUL28-N: 39 *XIST* UMI = 0.100 CP10K (male, Y = 3.98) |
| KUL31 T-N | KUL31-N: 6 *XIST* UMI = 0.007 CP10K (male, Y = 3.88) |
| KUL31 B-N | same KUL31-N stray |
| SMC08 T-N | SMC08-N: 4 *XIST* UMI = 0.0045 CP10K (male, Y = 4.53) |
| SMC10 T-N | SMC10-T: 1 *RPS4Y1* UMI (female, X = 2.17) |

The other 15 pairs were "concordant" under the 1-UMI rule partly by chance. For example, both SMC03 samples carry
1-3 Y UMIs, so both read "XIST + Y detected". A presence/absence call on an all-cell pseudobulk of millions of
molecules mostly measures ambient or index-hopping noise. **Conclusion: the C8 failure is a detection-rule failure.
There is no evidence of mis-pairing.** The orchestrator's figures are confirmed. One correction: the lowest Y-high
paired sample is 2.23 CP10K (SMC04-T), not 2.2-6.1 exactly.

## 2. Proposed rule (one rule, numeric, pre-specifiable)

Per sample, from the all-cell raw-UMI pseudobulk, CP10K = gene UMI ÷ sample total UMI × 10⁴:

```
X = XIST_cp10k ;  Y = RPS4Y1_cp10k + DDX3Y_cp10k
sex_call = "F"   if  X >= 0.3  and  X >= 10 * Y
           "M"   if  Y >= 0.03 and  Y >= 10 * X
           "NC"  otherwise   (no call)
pair discordant  iff  {call_a, call_b} == {"F", "M"}
pair unverifiable iff  call_a == "NC" or call_b == "NC"     (not discordant)
C8 passes        iff  n_discordant_pairs == 0
```

- **Stray UMIs.** A call requires the dominant gene to clear an absolute floor *and* to exceed the other gene
  10-fold. A few stray molecules can therefore never create a call, and they cannot reverse one.
- **Tumour biology.** Loss of Y in a male tumour lowers Y toward the floor. Loss or reduction of *XIST* in a female
  tumour lowers X. Either way the sample drops to **NC**. It is never assigned the opposite sex, because the other
  gene is still near zero. An NC member makes the pair **unverifiable**, not discordant. That pair is listed in the
  Fig. 1 column with its X and Y values, does **not** STOP the analysis, and changes no verdict. C8 cannot test
  such a pair, and the report says so.
- **Mixed signal.** If both genes are high, the 10-fold dominance condition fails and the sample is NC. This is
  reported as "mixed" in the table, because it would suggest cross-sample contamination. That would be a finding
  for the data engineer, not a C8 failure.
- **Scope.** The rule applies to every declared pair: 16 tumour–normal (10 SMC, 6 KUL3) and 6 border–normal. This
  includes KUL31, whose tumour fails the 200-cell threshold, because identity is checked whether or not a sample is
  used. Unpaired samples get a descriptive call only.

### Result on the 22 declared pairs

| Pair | Type | Call (a / b) | 1-UMI rule | Proposed rule |
|---|---|---|---|---|
| SMC01 | T-N | F / F | concordant | concordant |
| SMC02 | T-N | M / M | concordant | concordant |
| SMC03 | T-N | F / F | concordant | concordant |
| SMC04 | T-N | M / M | concordant | concordant |
| SMC05 | T-N | F / F | concordant | concordant |
| SMC06 | T-N | M / M | concordant | concordant |
| SMC07 | T-N | F / F | concordant | concordant |
| SMC08 | T-N | M / M | **discordant** | concordant |
| SMC09 | T-N | M / M | concordant | concordant |
| SMC10 | T-N | F / F | **discordant** | concordant |
| KUL01 | T-N | F / F | concordant | concordant |
| KUL19 | T-N | F / F | concordant | concordant |
| KUL21 | T-N | F / F | **discordant** | concordant |
| KUL28 | T-N | M / M | concordant | concordant |
| KUL30 | T-N | M / M | concordant | concordant |
| KUL31 | T-N | M / M | **discordant** | concordant |
| KUL01 | B-N | F / F | concordant | concordant |
| KUL19 | B-N | F / F | concordant | concordant |
| KUL21 | B-N | F / F | **discordant** | concordant |
| KUL28 | B-N | M / M | **discordant** | concordant |
| KUL30 | B-N | M / M | concordant | concordant |
| KUL31 | B-N | M / M | **discordant** | concordant |

**n_discordant_pairs = 0, n_unverifiable_pairs = 0, so C8 PASSES** under the proposed rule. The 1-UMI rule gave 7
discordant pairs. SMC has 5 female and 5 male matched patients; KUL3 has 3 and 3.

**Tumour-only samples (13 SMC, in no pair).** These get a descriptive call only; it is not gating and enters no
test. 7 are F and 6 are M. Two male tumours have low Y signal and no *XIST*: SMC16-T (Y = 0.090, 3.0-fold above the
floor) and SMC21-T (Y = 0.354). Both are called M. Their weak Y is compatible with partial loss of Y in tumour cells
diluted by Y-intact stromal and immune cells. This is a descriptive observation, not a finding; no LOY claim is made.
A tumour-only sample falling to NC would simply be reported as NC.

## 3. Why the rule is not tuned to produce a pass, and what would still have failed

- **The pass does not depend on the parameter values.** For a paired female sample to be called M, the dominance
  factor would have to be ≤ 0.0016. For a paired male sample to be called F, it would have to be ≤ 0.025. So **no
  choice of floors with a dominance factor ≥ 1 can produce a discordant pair from these data.** The parameters only
  decide how many members are NC. In a grid of 240 combinations (X floor 0.11-0.6, Y floor 0.0013-2.4, factor 1-39),
  n_discordant is 0 every time. n_unverifiable is 0 everywhere except the extreme Y floor of 2.4, which is just
  above SMC04-T's 2.23 and gives 1 unverifiable pair.
- **Gaps between the thresholds and the modes** (in fold):

| Threshold | Gap to the high mode | Gap to the low mode |
|---|---|---|
| X ≥ 0.3 | lowest XIST-high 0.605: 2.0× above | highest stray XIST 0.100: 3.0× below |
| Y ≥ 0.03 | lowest paired Y-high 2.23: 74× above (lowest tumour-only, SMC16-T 0.090: 3.0×) | highest stray Y 0.00118: 25× below |
| ratio ≥ 10 | smallest female X/Y 634: 63× above | smallest male Y/X 39.7 (KUL28-N): 4.0× above |

  **Honest caveat:** the gap is orders of magnitude only for Y and for the female ratio. The *XIST* gap is just
  6-fold in total, because one male normal (KUL28-N) carries 39 stray *XIST* UMIs. The X floor therefore sits at
  about the geometric midpoint, not far from either mode. This does not affect the pass (see the first bullet). It
  means only that a female sample with *XIST* reduced 2-fold below the lowest observed level would become NC.
- **Round values set from the gaps, not from a pass search.** The thresholds are round numbers inside the empty
  regions between the modes. They were chosen knowing that the 1-UMI rule failed, so this is a data-informed
  amendment. The safeguard is the parameter-invariance shown above plus keeping the 1-UMI result in the record.
- **What would still have made C8 fail.** Any declared pair in which one member shows the female pattern seen
  in every female sample here (X ≥ 0.3, Y ≤ X/10, e.g. X = 1.5 and Y = 0.001) and the other the male pattern
  (Y ≥ 0.03, X ≤ Y/10). In the declared design, a wrong pairing is caught when it joins opposite-sex patients:
  **50 of 90 (56 %) cross-patient tumour–normal combinations in SMC, 18 of 30 (60 %) in KUL3 core and 18 of 30
  (60 %) in KUL3 border** would be flagged discordant. Same-sex mis-pairings are invisible to C8. That limitation is
  inherent to a sex-gene check and should be stated in the Fig. 1 legend.

## 4. Exact text for the orchestrator to apply

### 4a. Replacement C8 row of the §7.0 controls table (replace the whole row)

```
| **C8** | **Pair identity** (amended 2026-12-19, amendment 1; `docs/stats-audit/plan-amendment-1.md`) | Per sample, from the all-cell raw-UMI pseudobulk with CP10K = gene UMI ÷ sample total UMI × 10⁴ (`PAIR_IDENTITY` set): `X = XIST_cp10k`, `Y = RPS4Y1_cp10k + DDX3Y_cp10k`. `sex_call = F` iff `X >= 0.3 and X >= 10*Y`; `sex_call = M` iff `Y >= 0.03 and Y >= 10*X`; otherwise `NC` (no call; "mixed" noted when both floors are met). A declared pair is **discordant iff one member is F and the other M**; a pair with an NC member is **unverifiable**, not discordant. **Pass rule: `n_discordant_pairs == 0`**, evaluated on every declared tumour–normal and border–normal pair, including pairs that fail the 200-cell threshold. Unpaired samples receive a descriptive call only. The superseded ≥ 1-UMI detection status is kept as a descriptive column | **STOP** and re-derive the pairing before any paired test. If a pair remains discordant after re-deriving the pairing from the annotation table, **the pair is not dropped**: every paired target (composition and expression) receives *inconclusive (control failed)* under §7.4.1 row 3 / §7.4.2 row 3. A sensitivity analysis without the pair may be reported with nominal p only. An **unverifiable** pair (NC member, compatible with loss of Y or of *XIST* in tumour) does not stop the analysis and changes no verdict; it is listed with its X and Y values. Reported as a column of Fig. 1 (C8 detects only opposite-sex mis-pairing) |
```

### 4b. `config/config.yaml`, section `controls`

Replace the existing line `C8_discordant_pairs_max: 0 …` with the block below. Keep `C8_on_unresolved` unchanged.

```yaml
  C8_signal_x: XIST_cp10k                       # all-cell raw-UMI pseudobulk; CP10K = UMI / total_umi * 1e4
  C8_signal_y: [RPS4Y1_cp10k, DDX3Y_cp10k]      # summed
  C8_x_min_cp10k: 0.3                           # F requires X >= 0.3
  C8_y_min_cp10k: 0.03                          # M requires Y >= 0.03
  C8_dominance_fold: 10                         # F requires X >= 10*Y; M requires Y >= 10*X
  C8_call_rule: "F iff X >= 0.3 and X >= 10*Y; M iff Y >= 0.03 and Y >= 10*X; else NC"   # amendment 1
  C8_discordant_rule: "one member F and the other M"
  C8_nc_member: unverifiable_not_discordant     # no STOP, no verdict change; listed in the Fig. 1 column
  C8_scope: all_declared_pairs                  # tumour-normal + border-normal, incl. pairs failing min200
  C8_unpaired_samples: descriptive_call_only
  C8_discordant_pairs_max: 0                    # pass iff n_discordant_pairs == 0
```

`analysis/06_controls_c1_c8.py` must then read these keys and drop the `--min-umi` default as the decision rule. It
may keep writing `XIST_detected`/`Y_detected` (1 UMI) as descriptive columns. It must write `sex_call` per sample and
`call_a`, `call_b`, `discordant`, `unverifiable` per pair, plus `n_unverifiable_pairs` in `c8_summary.tsv`. Add a
regression test (`tests/test_regression_c8_rule.py`) with four synthetic cases: stray UMI → concordant;
opposite-sex swap → discordant; LOY tumour → NC/unverifiable; both genes high → NC/mixed.

### 4c. Decision-log row (§14)

```
| 2026-12-19 (amend-1, post-data, control only) | **C8 given a numeric rule** (sex call F iff XIST CP10K ≥ 0.3 and ≥ 10× summed RPS4Y1+DDX3Y CP10K; M iff Y ≥ 0.03 and ≥ 10× XIST; else no call; discordant only if F vs M; no-call member = unverifiable, not discordant) and **the 20-cell composition minimum stated to count usable parent cells** (deviation 1) | The frozen C8 row had no detection rule; the engineer's ≥ 1-UMI default flagged 7/22 pairs from 1–39 stray UMIs although every patient is cleanly one sex; no parameter value with fold ≥ 1 can create a discordant pair from these data; only sex-gene counts and compartment totals were seen, no target outcome (`docs/stats-audit/plan-amendment-1.md`) | biostatistician (proposed), orchestrator (applied) |
```

If the PI prefers to keep the 20-cell clarification out of this amendment (§6), delete the words from "and **the
20-cell…" to "(deviation 1)" and add a separate row later. I recommend keeping it here; see §6.

## 5. Recommendation

**Amendment recommended.** Once the orchestrator has applied 4a-4c, committed, and tagged `g1-plan-amend-1`, and
`06_controls_c1_c8.py` has been re-run under the config rule and reproduces n_discordant_pairs = 0 and
n_unverifiable_pairs = 0, C8 passes and **Aim 1 may proceed**. C1 has already passed. C2-C7 are computed in the
analysis phase as planned.

Because the plan is PI-approved, the PI should be told of the amendment before the tag. That notification, not a re-audit,
is what the procedure needs. I recommend that the Fig. 1 legend and the limitations name C8's 1-UMI result
(7/22 discordant) and the amendment, so the deviation is visible to a reader.

## 6. Data engineer's question: does the 20-cell minimum count usable parent cells or all compartment cells?

**The plan sentences.** §6: "A sample enters a composition target only if its **parent compartment has ≥ 20
cells** (primary)". Two lines earlier: "`Cell_subtype == "Unknown"` cells, and KUL3's generic `Epithelial cells`
and `Unspecified Plasma` labels, are **excluded from both the numerator and the parent-compartment denominator** of
every composition target." Read literally, "parent compartment has ≥ 20 cells" does not say which count is meant, so
**the plan is ambiguous.**

**The estimand settles it: usable parent cells.** The primary estimand (§3) is the logit of k / N, where N is the
parent-compartment denominator with excluded labels removed (§6). §8 justifies the 20-cell threshold by the sampling
SE of that empirical logit ("0.85 at N = 20"). That is a statement about the denominator actually used. So the
primary threshold applies to `n_parent_usable_<compartment>` (compartment cells minus excluded labels). In the
pre-specified sensitivity that **retains** excluded labels in the denominator, the threshold applies to that
sensitivity's denominator (all compartment cells). General form: **the minimum applies to the denominator of the
analysis in which it is used.** `analysis/03_sample_sheet.py` already implements the primary reading
(`passes_min20_* = n_parent_usable_* >= 20`).

**It matters, so it belongs in this amendment.** In the three target compartments, exactly one sample changes
status. **SMC05-T Myeloids has 20 cells in total but 16 usable**, so it passes under the all-cells reading and fails
under the usable reading. This changes the usable SMC pair count for every Myeloids-parent target (the `SPP1+`
targets) by one, possibly from 10 to 9, which sits on the 9/10 verdict bar. Stromal and T cells change nowhere, and
at ≥ 50 no target compartment changes. In Epithelial, the 5 KUL3 border samples have 0 usable cells (only the
generic label). No composition target uses Epithelial as parent, so this has no effect.

The choice is verdict-relevant. It is being made before any subtype count is seen: I did not open
`cell_counts_by_sample.tsv`, and the `SPP1+` count of SMC05-T is unknown to me. It should therefore be fixed now, in
the same amendment. Proposed text to append to the §6 bullet "A sample enters a composition target only if its
parent compartment has ≥ 20 cells (primary)…":

```
 The count is the **usable parent cells** (compartment cells minus the excluded labels above), i.e. the denominator
 of the estimand; in the sensitivity analysis that retains excluded labels in the denominator, the same minimum is
 applied to all compartment cells (amendment 1).
```

and to `config: inclusion`:

```yaml
  min_parent_cells_counts: usable_parent_cells   # compartment cells minus excluded labels (primary); the
                                                 # retain-excluded sensitivity applies the minimum to all compartment cells (amendment 1)
```

The 20-cell **pseudobulk** minimum for expression targets (`min_cells_per_pseudobulk`) counts the cells in the
pseudobulk group itself. It is unaffected by this clarification.

## Verified OK

- Plan and config unchanged since `g1-plan-approved` (empty diff).
- CP10K values in `c8_sample_detection.tsv` equal UMI ÷ total_umi × 10⁴ (spot-checked: SMC01-N 2869/18,435,782 ×
  10⁴ = 1.556; KUL28-N 39/3,890,311 × 10⁴ = 0.100).
- Pair table matches the sample sheet: 10 SMC matched pairs, 6 KUL3 tumour–normal pairs (including KUL31, flagged
  below min200) and 6 border–normal pairs. The 22 pairs in `c8_pair_identity.tsv` are exactly these.
- Sex is consistent across all samples of each of the 29 patients.

## Questions for the PI

1. Do you accept that C8 is amended after the 1-UMI result was seen, with the 1-UMI result kept and reported as a
   deviation? The alternative is to leave C8 failed, which would make every paired target *inconclusive (control
   failed)* on a technical artefact.
2. Should the 20-cell clarification go into amendment 1, as recommended (it can move SMC05-T out of the Myeloids
   targets), or into a separate amendment?
