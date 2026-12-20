# Aim 3 — implementation choices where the plan is silent (proposed, not decided)

Written 2026-12-19 by `charlene-analyst` while implementing `analysis/30_*` … `39_*` (Aim 3, exploratory).
Aim 3 is **hypothesis-generating only** (plan §7.6): nothing below can change a verdict, because Aim 3
issues none. Each point implements the **most literal reading** of `docs/study-plan.md` §7.6 and of the
frozen `config/config.yaml` (`aim3`, `ligand_receptor`, `gene_sets`, `populations`), is recorded in
`results/tables/aim3_decision_log.tsv`, and is listed here for the auditor.

Context: the pre-registered result of the study is "stopped at C6; no verdict issued" (plan amendment 3), so
every Aim-3 output is additionally labelled as part of the post-data deviation analysis (`-A3`,
column `deviation`). Aim 3 was written while the Aims 1–2 run was live, which is why its helpers live in
`analysis/lib_aim3/` and its tests in `tests_aim3/`: the trap gate hashes `analysis/lib/*.py`, `tests/*.py`,
`tests/trap_targets.toml`, `tools/make_trap_data.py` and `config/config.yaml`, and none of those was touched.

> **Added 2026-12-19 after the round-1 results audit and the G2 domain review.** Four reporting changes, no
> new analysis: (i) every ledger row now carries `criterion_and_what_was_shown`, which names the plan
> criterion that decided the row and separates "what was shown" from "what was not shown"; (ii) the 3d row
> states that it is inconclusive **by criterion** - plan §7.6 3d decides on R1's *verdict*, and under the C6
> STOP none was issued - while reporting the unchanged direction and the cluster-to-label match purity per
> resolution; (iii) every 3c row prints how many pairs were scorable and why, and the row states that 3c as
> specified is **not evaluable** in this paired design with these cell numbers (an unpaired tumour-only
> co-occurrence table is not in the plan's §7.6 3c specification and was therefore **not** run - it would
> need a plan amendment); (iv) the domain review's five interpretations enter the ledger as `H-1` ... `H-5`
> rows marked "proposed by the G2 domain review, not tested here", except `H-4`, which 3d bears on. The
> Aim-3 tests moved into the regular `pytest tests tests_aim3` run (`tests_aim3/conftest.py` was removed, see
> `_backup/INDEX.md`); the trap-gate semantics are unchanged, and `config/config.yaml` was not touched.

> **Added 2026-12-19 after the round-2 (final) results audit.** Text and label work only, plus one blanked
> column: the invalid 3c permutation p (**A3-13**), the written-down "vanishes after adjustment" rule with the
> attenuation wording (**A3-13b**), the 3b statement that the CMS share is 0 in every border sample by
> annotation construction so the zone cannot be separated from the border piece's tumour content, the 3d
> corrections (10 paired patients, the 9-pair §6-rule version beside it, the purity of every matched cluster,
> "re-uses the same data, not independent evidence"), the 3c ledger cell naming the scorable-pair counts, and
> the correction of a false claim in the Aim-1 decision log that Spearman's rho is invariant to the plan's
> continuity-corrected logit transform. **No ledger outcome, no verdict, no label and no other number
> changed; no table or column was renamed.**

| # | Plan / config point | Problem | Literal reading implemented | What a different decision would change |
|---|---|---|---|---|
| **A3-1** | §4 deliverable "`results/tables/exploratory_*.tsv`" and §11 task 9 ("every Aim 3 output file name carries the prefix `exploratory_`") vs the orchestrator's request for `results/tables/aim3_*.tsv` | The two naming rules conflict | Prefix **`aim3_exploratory_`** (`config/aim-3.yaml: reporting.table_prefix`), so the name carries both the aim and the word `exploratory` | File names only. If the auditor prefers the literal `exploratory_` prefix, change the one config value and re-run; no number changes |
| **A3-2** | §7.6 3a "partial Spearman" | No estimator is named | Pearson correlation of the residuals of the **ranked** variables after least-squares regression on the **ranked** adjustment set | A recursive partial-correlation formula gives the same quantity for a single covariate; with five adjustment columns the rank-residual form is the standard one |
| **A3-3** | §7.6 3a covariates `log(parent compartment cells)` and the per-compartment `Unknown` percentage | Both are compartment-specific, but a pairwise correlation involves two compartments | Both compartments of the pair enter (two columns each), plus `log(total cells)` and `frac_epithelial`; `n_covariate_columns(_informative)` is reported per row | Using only one compartment, or all three, changes the adjusted rho. The unadjusted rho is reported beside it in every row |
| **A3-4** | §7.6 3c "the z-scored log-normalised pseudobulk ligand expression **in the sender**" | The z-scope is not named for 3c | Per population, across that population's eligible pseudobulks in the contrast (the amendment-2 rule: z over the pseudobulks entering the comparison) | A cohort-wide z over all populations would mix population identity into the score |
| **A3-5** | `config: ligand_receptor.require_all_chains_detected` | "Detected" has no threshold | **≥ 1 raw UMI** in that pseudobulk — the same definition the frozen config uses for *FAP* in the R11 gate | A higher bar would drop more obligate-complex rows to "not scorable" |
| **A3-6** | §7.6 3d "marker-based matching to the authors' labels" | No operational matching rule | Each cluster takes the **plurality** author `Cell_subtype`, with the purity of the match and the full label composition reported; the cluster-marker table is reported beside it | A marker-score matching could assign a cluster differently; the purity column makes a weak match visible. The row is a sensitivity analysis and may never replace the author labels |
| **A3-7** | §7.6 3a adjustment set | A covariate that is constant across patients makes the rank design singular, which would make the whole partial unavailable | A numerically constant covariate is **dropped** (relative tolerance 1e-10) and the number of informative covariate columns is reported | Keeping it returns NaN for that pair; no real covariate is expected to be constant |
| **A3-8** | §7.3 item 3 "BH is applied **within Aim 3's four analyses only**" vs "nominal p only" everywhere in Aim 3 | The two sentences pull in opposite directions | Both are produced: the **nominal p is the reported statistic everywhere**, and a BH q **within** 3a and within 3c is added as a column (`q_BH_within_3a_exploratory`, `q_BH_within_3c_exploratory`) that decides nothing | If the auditor wants no q at all in Aim 3, delete the two columns; no ledger row depends on them |
| **A3-9** | §7.6 3c "paired tumour vs normal comparison with the §7.2 composition machinery" | The §7.2 machinery is built for counts (k, N); 3c compares scores | The paired **difference of scores** is used with the §7.2 *test* machinery: exact signed-rank, Hodges-Lehmann, exact Walsh interval. The count model and the precision weights (which need k and N) are not applicable and are not reported | Nothing else in §7.2 can apply to a score difference |
| **A3-10** | §7.6 3c permutation null "shuffles sender/receiver population labels within sample" | The shuffled set is not defined | Within each sample the (sender, receiver) assignment is drawn from the population pairs that are **scorable in that sample**; the statistic is the mean score and p = (b + 1)/(B + 1) | A null that shuffles patients would test a different hypothesis (and would not control for sample-level depth) |
| **A3-11** | §7.6 3a "sign consistency in KUL3 core samples (n ≤ 6, descriptive)" | No method named | Spearman rho on the same logit fractions across the eligible KUL3 **core** samples, sign only, no p and no interval | None: the sign is one input to the 3a support criterion, exactly as the plan asks |
| **A3-12** | §7.6 3b "the three fractions per patient across the three classes" | Whether a triple must pass the composition inclusion thresholds | Complete triples whose three samples pass the 200-cell and 20-parent-cell rules; the others (KUL31) are listed with their counts and contribute no statistic, as §7.6 3b requires | A looser rule would let a 75-cell sample drive Page's L |
| **A3-13** | §7.6 3c permutation null (implemented under A3-10) | The implemented null is on the **wrong scale**: it draws score *levels* per `sample:role`, while the decision statistic is the mean *tumour-minus-normal difference* (stats-audit round 2, A1) | `p_permutation_nominal` is set to **NA in every 3c row**, with the note "permutation null drew score levels while the statistic is a tumour-minus-normal difference; not a valid p; not reported"; the fragment is removed from the ledger text and the column is dropped from the `aim-3.md` table. The column itself is kept so that no table changes shape. The depth-adjustment and pair-count parts of the support rule are untouched | **No ledger outcome depends on it**: every 3c row already fails the ≥ 8/10 SMC and ≥ 4/5 KUL3 pair counts. A valid null would draw case-minus-control differences of the alternative population pairs within patient — a new post-data analysis, not run, and it would need a plan amendment |
| **A3-13b** | §7.6 3a "an association that vanishes after adjustment" (the plan's contradiction clause) | "Vanishes" has no operational definition in the plan, and the implemented reading was never written down (stats-audit round 2, A3) | Implemented as: the **unadjusted** bootstrap interval excludes 0 and the **adjusted** one does not. Recorded here as the implemented rule. Because that fires on attenuation as well as on disappearance, the ledger text now prints the point estimates (partial ρ, unadjusted ρ, leave-one-out range) and the covariate count with the residual df, and says "attenuated, not vanished" where that is what the numbers show | The 3a row's `contradict` label is unchanged: it is independently triggered by the plan's other clause, the leave-one-out sign flip of the myofibroblast–SPP1+ pair. A stricter "vanishes" rule (e.g. a sign change) would leave the label identical here |

## Not a deviation, recorded for completeness

* **Vocabulary guard.** Aim-3 tables and `results/summary/aim-3.md` are rejected if they contain any word of
  `config/aim-3.yaml: forbidden_vocabulary` (plan §7.6, §9 risk 13). The word "mechanism" is deliberately
  **not** on that list, because the plan requires the disclaimer `mechanism established: NO` in every ledger
  row; the Aim-3 texts are worded so that no banned word is needed even for a disclaimer.
* **Evidence level.** Every Aim-3 table carries `evidence_level = exploratory (hypothesis only)`.
* **C3 / C4 consequences.** A C3 failure makes the affected 3c rows descriptive (`descriptive_only_c3`), and
  the single exploratory consequence of a C4 flag is that *IL1B*–*IL1R1* stays inconclusive while `Myeloids`
  is flagged (`inconclusive_c4_myeloid_il1b`). Both are read from `controls_status_<COHORT>.tsv`.
* **3d may be dropped.** A pre-flight estimate from the h5ad shape decides; a drop is written to
  `aim3_exploratory_3d_dropped.tsv` and to the ledger ("not run"), never silently omitted (plan §7.6 3d,
  §9 risk 8).
