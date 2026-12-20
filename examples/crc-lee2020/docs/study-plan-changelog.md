# Study-plan change log — crc-lee2020

Revision history of `docs/study-plan.md` and `config/config.yaml`, moved out of the plan itself (round 3) to keep the
plan readable. The plan's §13 points here; the plan's §14 decision log keeps the *decisions* and their rationale,
while this file keeps the *row-by-row edits* and the audit/review item each one answers.

Source IDs: `C-n` / `M-n` / `Minor n` = `docs/stats-audit/plan-round-1.md`; `A–F` = `docs/domain-review.md`;
`Critical 1`, `Major 1–3`, `R2-Minor n` = `docs/stats-audit/plan-round-2.md`; `R3-Cn`, `R3-On` =
`docs/stats-audit/plan-round-3.md` conditions and optional items.

---

## Round 3 (2026-12-19) — answering `docs/stats-audit/plan-round-2.md` (REVISE BEFORE PROCEEDING)

| ID | What changed | Where |
|---|---|---|
| Critical 1 | §7.4 split into **§7.4.1 composition / §7.4.2 expression / §7.4.3 correlation / §7.4.4 annotation-sanity**, each an ordered first-match precedence list, so all 8 confirmatory and all 3 annotation-sanity targets have an operable rule yielding exactly one verdict under every outcome; a `verdict_rule_id` scorecard column records which row fired | §7.4, §10 |
| Critical 1 | **Family p named per target** in a table: R1/R4/R7 signed-rank p; R5b *SPP1* Wald p; R3/R9 Simes combination of within-set Wald p-values (R9 from the CD8-restricted version); R10/R11 Monte-Carlo permutation p | §7.3 item 1, config `de.family_p` |
| Critical 1 | **Expression bar is ≥ 7 of 10 complete pairs** (the 9/10 composition bar withdrawn for expression); `p_min_attainable` printed as `NA` for a parametric Wald p | §7.2, §7.4.2 |
| Critical 1 | **R9 set rule for a 3-gene set**: ≥ 2 of 3 up at within-set BH q < 0.05 with no gene significantly down | §7.4.2, config `de.gene_set_rule_R9` |
| Critical 1 | **"not reproduced" rule for expression targets** added: half the set significantly down, or every set gene's 95 % interval inside ±log2 1.5 (0.585) | §7.4.2, config `de.not_reproduced_log2fc_margin` |
| Critical 1 | **R10/R11 made operable**: minimum 20 of 23 usable tumours, two-sided Monte-Carlo permutation p with B = 10,000 and seed 20240101, reproduced / not reproduced / inconclusive rules | §7.2, §7.4.3, config `stats.spearman` |
| Critical 1 | **R11 gate made numeric**: *FAP* in `Myofibroblasts` > pooled `Stromal 1/2/3` in ≥ 2/3 of the tumours with both pseudobulks, `CAF_ACTIVATION` fallback below 50 % detection | §7.2, config `stats.R11_gate` |
| Critical 1 | **m fixed at 8**; an untested target (not testable, < 7 pairs, R11 gate failed) enters BH with p = 1 | §7.3 item 1, config `stats.families.m_fixed`, `untested_p` |
| Major 1 | **`n_used` defined as pairs passing inclusion minus zero-in-both pairs**, used by the 9/10 bar, `p_min_attainable` and `ci_level_exact` | §6, §7.2, §7.4.1, config `stats.usable_pairs_counted_after_zero_drop` |
| Major 1 | **Attainability screen changed from `> 0.05` to `> 0.05/m`** (0.00625 at m = 8; coincides with `n_used ≤ 8`) | §7.3 item 4, config `stats.p_min_screen` |
| Major 1 | **Explicit precedence order** of the eight composition verdicts; new labels ***inconclusive (nominal only)*** (interval excludes 0 in the predicted direction but q ≥ 0.05) and ***inconclusive (control failed)*** (C2 or C8 failed) | §7.4.1, config `stats.verdict_precedence` |
| Major 1 | Row-overlap fixes: transform-sensitive takes precedence over estimator-sensitive; "±0.5" replaced by the unambiguous "entirely inside (−0.5, +0.5)"; an estimate of exactly 0 has no sign; "a gating control failed" removed from the underpowered row | §7.4.1 |
| Major 2 | **Count model replaced**: binomial GLM on (k, N − k) with **patient as a fixed effect**, quasi-binomial scale (`fit(scale="X2")`), t(df_resid) Wald interval, zero-in-both pairs dropped; **fitted for every composition target**, not only where zero counts occur | §3, §7.2, config `stats.count_model` |
| Major 2 | **Usability criteria** (`converged`, \|β_class\| < 10, finite SE < 5) and a **Mantel–Haenszel stratified odds-ratio fallback** with the CMH p and an "not estimable" interval when the MH ratio is infinite; `count_model_used` scorecard column | §7.2, §10, config `stats.count_model.usable_if`, `fallback` |
| Major 2 | Beta-binomial and `BinomialBayesMixedGLM` demoted to an optional sensitivity row with priors stated; `trigger_zero_count_members` deleted | §3, §7.2, config |
| Major 3 | **C4 is a non-gating flag**: `abs(hl) >= 0.5 OR n_majority_sign >= ceil(0.8 * n_used)`, defined for both cohorts (8/10 SMC; 4/5 core, 5/6 border KUL3); the ±0.25 equivalence margin and the `<= 7 same-sign pairs` rule are withdrawn as unattainable (passes in ≤ 6.7 % of null runs; the new rule in 79–89 %) | §7.0 C4, §6, config `controls.C4_gating`, `C4_flag_*` |
| Major 3 | **Stress-adjusted sensitivity replaces the stress-gene-excluded version**: `~ patient + stress + class` with the centred compartment `DISSOC_STRESS` score, reported unconditionally; **the main analysis is the verdict of record**; new label ***inconclusive (stress-sensitive)*** is the only route from stress to a verdict | §7.2, §7.4.2, §9 risk 6, config `de.stress_sensitivity` |
| R2-Minor 1 | Interval level rule = **smallest attainable level ≥ 0.95** (max where none reaches 0.95, n = 5); levels for n = 7, 8, 9 added (0.9531, 0.9609, 0.9609); `n_used ≤ 4` → *not testable* | §3, §7.2, §7.5, config `stats.attained_ci_level` |
| R2-Minor 2 | Precision weight corrected to the **pair difference**: `w = 1/(v_T + v_N)`, `v = 1/(k+0.5) + 1/(N−k+0.5)` per member; zero-in-both pairs excluded | §7.2, config `stats.precision_weights` |
| R2-Minor 3 | **No family-level BH in the annotation-sanity family** (R2/R5a produce no p; R8's BH is within its 6-gene set); ***label-unclear*** outcome added; KUL3 bar = ≥ 4 of 5 core; the SMC samples R2/R5a use are named | §7.3 item 2, §7.4.4, §7.2 |
| R2-Minor 4 | **No BH in KUL3**: the confirmatory family is computed for SMC only; `usable_pairs_for_verdict_kul3` renamed `pairs_required_consistency_kul3` with the border value 6 | §7.3 item 1, config `inclusion` |
| R2-Minor 5 | **C3 support genes named for all three populations** (`SPP1_TAM_CORE` minus *SPP1*; `CONTRACTILE_PRIMARY`; `TREG_CANONICAL`) and the 90th-percentile rule restated as "exceeds the maximum of the sibling subtypes" | §7.0 C3, config `controls.C3_*` |
| R2-Minor 6 | **C6 denominator rule when fewer than 10 epithelial pairs are usable**: `n_pairs_down >= ceil(0.8 * n_used)` with `n_used >= 9`; at `n_used <= 8` C6 cannot pass | §7.0 C6, config `controls.C6_*` |
| R2-Minor 7 | **One named trend test**: Page's L (repeated ordered classes); `page_or_jonckheere` removed from config | §7.6 3b, config `aim3.trend_test.method` |
| R2-Minor 8 | `refit_cooks: false` added alongside `cooks_filter: false`; unshrunken log2FC stated as the inference statistic; GEE's z-to-t reference stated as a script-side step | §7.2, config `de.refit_cooks` |
| R2-Minor 9 | The two method `[CITATION NEEDED]` items are **formally accepted as domain knowledge pending a verified citation** (no matching key in `refs/references.bib`), so they no longer block G1; frozen lists unchanged | §7.1, §10 limitation 10, §11, §14 |
| R2-Minor 10 | Exploratory family: R6, sensitivity rows and annexes carry **nominal p only**; `spearman.ci_used_for_verdict: false` scoped to R10/R11; 3c "most patients" → ≥ 8 of 10 SMC and ≥ 4 of 5 KUL3 core pairs | §7.3 item 3, §7.6 3c |
| R2-Minor 11 | A point estimate of exactly 0 has no sign → Aim 2 *inconclusive*; the KUL3 consistency label is computed even when the SMC verdict is *not testable* or *underpowered by design* | §7.5 |
| PI questions | The audit's four questions adopted at the auditor's recommended option and folded into §12 as **P9** (expression ±0.585 margin; R10/R11 ≥ 20 of 23) and **P10** (C4 as a flag; stress-covariate sensitivity), keeping §12 at ten items | §12 |
| Housekeeping | Round-2 change log moved out of the plan into this file; the plan keeps a one-paragraph pointer; limitation 11 added (stress cannot be excluded, only flagged); scorecard column list extended | §13, §10 |
| Declined | Nothing from Critical 1 or Major 1–3 and none of the 11 Minor items was declined or softened. Two wording choices deviate from the audit text: *transform-sensitive* is given precedence over *estimator-sensitive* when both signs disagree (the audit left the tie open), and the *inconclusive (control failed)* row names C2/C8 for composition targets and C3 for expression targets separately rather than as one list | §7.4.1, §7.4.2 |
| R3-C1 | Row 5 "a sign disagrees" → "a sign **fails to agree** with the sign of HL (disagreeing, or exactly 0, incl. MH with numerator = denominator)"; the two sub-clauses use "fails to agree" accordingly; row 8 → "**Everything else** (typically: …)"; "an estimate of exactly 0 has no sign" stated once for all four lists; §7.4.2 row 4 HL sign = "the same sign as the predicted (positive) direction"; task-8 grid gains C = 0 and W = 0 cases | §7.4 preamble, §7.4.1 rows 5 and 8, §7.4.2 row 4, §11 task 8, config `stats.sign_agreement_rule`, `stats.zero_estimate_has_no_sign` |
| R3-C2 | §3 "not testable at n_used ≤ 4" restricted to the KUL3 consistency label; SMC n_used < 9 governed by §7.4.1 row 2 | §3, config `inclusion.min_n_used_for_interval_scope` |
| R3-C3 | C8 unresolved after re-derivation: pair not dropped, every paired target *inconclusive (control failed)*, sensitivity without the pair at nominal p only; same wording in §7.4.1 row 3 and §9 risk 1 | §7.0 C8, §7.4.1 row 3, §9 risk 1, config `controls.C8_on_unresolved` |
| R3-C4 | §7.4.2 row 3 → "C2 failed for the compartment, or C8 failed, or C3 failed for `SPP1+` (R5b only)"; vacuous R3/R9 clause deleted; config comment updated | §7.4.2 row 3, config `stats.verdict_precedence_expression` comment |
| R3-C5 | C3 inequality → `ambient_epi > max(sibling ambient_epi)`; evaluated in every sample with population pseudobulk ≥ 20 cells; population fails in a cohort if it fails in any evaluable sample; per-sample results a column. §7.0 C3 failure action aligned with C4/C11 (R5b control failed, R5a not testable) | §7.0 C3, §12 P11, config `controls.C3_ambient_epi_inequality`, `C3_aggregation: any_evaluable_sample`, `C3_min_cells_evaluable` |
| R3-C6 | R10/R11 at n_used < 20: permutation p computed, reported and entered into BH with its computed p; only an R11 gate failure enters with p = 1 | §7.3 item 1, §7.4.3 row 2, config `stats.spearman.below_min_n` |
| R3-C7 | Two-sided permutation p defined: `b = #{|ρ*| ≥ |ρ_obs|}`, p = (b + 1)/(B + 1), tumour labels of one fraction permuted, average ranks for ties | §7.2 correlation bullets, §7.4.3 preamble, config `stats.spearman.two_sided: abs_rho`, `permute`, `ties` |
| R3-C8 | **Config bug fixed**: `R11_gate.min_fraction_of_tumours: 0.6667` (failed 12/18 and 14/21) deleted and replaced by `rule_integer: "3*n_pass >= 2*n_both"`; "*FAP* detected" = ≥ 1 *FAP* UMI in the myofibroblast pseudobulk | §7.2 R11 gate, config `stats.R11_gate.rule_integer`, `fap_detected` |
| R3-C9 | NA set gene enters within-set BH and Simes with p = 1, k = full set size (5 / 3), neither up nor down, no interval; *SPP1* NA → R5b enters the family with p = 1 | §7.4.2 preamble, config `de.na_gene_p: 1.0`, `de.set_size_k: full` |
| R3-C10 | Stress-adjusted model not fittable or NA for a needed gene → adjusted set rule not met → *inconclusive (stress-sensitive)* | §7.2 stress-adjusted bullet, §7.4.2 row 5, config `de.stress_sensitivity.on_fit_failure_or_na` |
| R3-C11 | Annotation-sanity counting rules (a)–(e): patient supports iff tumour sample supports, unevaluable tumour = not supporting, contributing samples = evaluable tumour samples; numeric R5a support-gene rule; R8 sample set and complete pair; R8 KUL3 rule (≥ 4 of 6 genes higher incl. *FOXP3*/*IKZF2*, consistent at ≥ 4 of 5); R5a under a C3 failure → *not testable* (§7.4.4 row 1, §9 risk 3, §7.0 C3 failure action) | §7.2 R2/R5a/R8 rows, §7.4.4 row 1 and counting rules, §9 risk 3, config `populations.annotation_sanity_bars.*` |
| R3-C12 | R10/R11 in KUL3: ρ reported descriptively, no consistency label | §7.5, config `stats.spearman.kul3` |
| R3-C13 | For R5b, "does not meet the set rule" in the stress-adjusted model = adjusted *SPP1* log2FC ≤ 0 | §7.4.2 row 5, config `de.stress_sensitivity.R5b_set_rule_not_met` |
| R3-C14 | Sensitivity 5 "secondary to the GLMM" → "secondary to the co-primary fixed-effects GLM"; the duplicated `inconclusive_underpowered` in the expression list kept, distinguished by `verdict_rule_id` 7.4.2-2 vs 7.4.2-7 | §7.2 Sensitivity 5, §7.4.2, config `stats.verdict_rule_id_format` and list comments |
| R3-O1 | **Declined.** The audit offers two different symmetric forms (require adjusted *SPP1* Wald p < 0.05 for R5b, or relax R3/R9 to a sign-based rule) and does not choose between them, so adopting it would leave a design choice that the audit text does not fix; the current asymmetric rule is operable as written (C13). Recorded as PI item P12, which the PI may overrule before the tag | §12 P12 |
| R3-O2 | **Adopted** (one-line note with exact text): when §7.4.1 row 4 fires with the interval inside (0, 0.5), `notes` carries "effect below the minimal interesting effect"; verdict unchanged | §7.4.1 row 4, config `stats.reproduced_below_mie_note` |
| R3-O3 | **Declined.** Not a clarification but a conditional change of precedence ("if the PI prefers…, move 6(a) above 5"); the current order already yields exactly one verdict | — |
| R3-O4 | **Adopted** (one line, method fixed): a Clopper–Pearson 95 % interval for b/B is reported beside each permutation p; never a verdict input | §7.2 correlation bullets, config `stats.spearman.report_mc_ci` |
| R3 PI questions | C3 aggregation set to the audit's strict rule (P11); O1 declined (P12); both recorded as overrulable defaults; §12 now twelve items; §14 row added | §12, §14 |

---

## Round 2 (2026-12-19) — answering `docs/stats-audit/plan-round-1.md` and `docs/domain-review.md`

| ID | What changed | Where |
|---|---|---|
| C-1 | Zero-in-both pairs now contribute Δ = 0 exactly, counted in `n_pairs_zero_both`; zero-in-one pairs reported separately with denominators; count model (beta-binomial / binomial GLMM, statsmodels) co-primary where ≥ 2 zero-count members, sign agreement required | §3, §6, §7.2, §7.4, §10, config `stats` |
| C-2 | Estimand = Hodges–Lehmann pseudomedian; interval = exact Walsh-average with attained level printed; BCa demoted to a sensitivity row; KUL3 interval no longer acts as a test | §3, §7.2, §7.4, §7.5, §10 (`ci_level_exact`) |
| C-3 | Annotation-sanity family split off (m = 3) with label-consistent / label-inconsistent vocabulary; confirmatory family restated as m = 8; `p_min_attainable` from the realised pair count; usable-pair bar 9/10 (7–8 inconclusive by design); "not reproduced" defined as interval inside (−0.5, +0.5) or excluding 0 in the opposite direction | §7.3, §7.4, §6, §4 |
| M-1 | Unpaired secondary is now 13 tumour-only patients vs 10 normals | §6, §7.2 |
| M-2 | GEE demoted to secondary with `cov_type="bias_reduced"` and t(n_clusters − p); GLMM/beta-binomial is the primary count model | §7.2, config `stats.gee` |
| M-3 | Precision-weighted estimate reported for every composition target; per-pair logit SEs and parent-cell counts as columns; *inconclusive (estimator-sensitive)* if signs disagree | §6, §7.2, §7.4, §10 |
| M-4 | §8 rewritten around the simulated power table; R4 in SMC pre-declared power-limited | §8 |
| M-5 | C3, C4, R2, R5a rules made numeric; every control pass rule is a single inequality on a named column; C2 says which compartments may swap | §7.0, §7.2 |
| M-6 | PyDESeq2 fully specified: dispersion on the full filtered matrix, BH within the frozen set afterwards, Cook's and independent filtering disabled, NA genes listed, complete-pair rule (≥ 7/10) and pair counts reported | §7.2, config `de` |
| M-7 | Gene-set scoring fixed once: mean of per-gene z-scores within compartment on log1p-CP10K pseudobulk, per-gene values always reported; 3c scores z-scored and depth-adjusted | §7.1, §7.6 3c, config `scoring` |
| M-8 | Trap gate: `proportions`, `de`, `de_from_cells` must be connected and passing before any verdict is written; `make baseline` before reruns | §11.9, §9 risk 9, config `tests` |
| M-9 | Stress-gene-excluded analysis reported **unconditionally** for every expression target; no data-dependent promotion anywhere (C3/Aim 3c handled the same way) | §7.0 C4, §7.2, §9 risk 6 |
| M-10 | 3b at 5 complete triples with support = 4 of 5; 3a support requires CI excluding 0 and a one-sided leave-one-out range; Aim-3 tables carry `n_used`, `p_min_attainable`, LOO range | §7.6 3a, 3b |
| Minor 1 | `zero_method="wilcox"`, tie fallback = exact sign-flip permutation, realised n recorded and used for `p_min_attainable` | §7.2, config `stats.wilcoxon` |
| Minor 2 | `config/config.yaml` rewritten: PyDESeq2 replaces `pseudobulk-edgeR`, all plan thresholds, gene sets, LR pairs, seeds and test options added | config (whole file) |
| Minor 3 | Stated explicitly that `p_min_attainable` uses the realised, not the design, n | §7.3 |
| Minor 4 | R9 reports the T-cell subtype composition per sample beside the gene effects (proportion-shift vs within-population decomposition) | §7.2 R9 |
| Minor 5 | C6 at exactly 7/10 is now a failure | §7.0 C6 |
| Minor 6 | Spearman CI is reported but never used for a verdict; exact permutation p is the primary uncertainty statement | §7.2 |
| Minor 7 | Fig. 6 separates annotation-sanity rows and names the inconclusive-by-design count in the caption | §10 |
| Minor 8 | `SPP1+A/B` pooling stated to happen at the cell level before the denominator | §7.2 |
| Minor 9 | The two method `[CITATION NEEDED]` items kept and listed for `literature-scout` | §7.1, §11 |
| A1 | `CAF_ACTIVATION` = FAP, POSTN, CTHRC1, INHBA, MMP11; collagen and *TGFB1* to the annex; R3 wording changed | §7.1, §7.2 R3, config |
| A2 | `SPP1_TAM` split into `SPP1_TAM_CORE` (scored) and `SPP1_TAM_ANNEX` (reported); C3 and R5a use the core set | §7.1, §7.0 C3, §7.2 R5a |
| A3 | *CCL8*, *CCL11*, *PI16* added to `NORMAL_FIBRO`; *APOE* moved to its annex | §7.1, config |
| A4 | *IKZF2* added to `TREG_CANONICAL` (removed from the annex); R8 rule = ≥ 4/6 with at least one of *FOXP3*/*IKZF2* | §7.1, §7.2 R8 |
| A5 | Six genes added to `DISSOC_STRESS`; *IL1B* conflict with `LR_FROZEN` handled in 3c | §7.1, §7.6 3c |
| A6 | `AMBIENT_HB` annex added | §7.1, config |
| A8 | `CONTRACTILE_ANNEX` extended with *DES*, *RGS5*, *NOTCH3* and read as a pericyte/SMC contamination check caveating R1, R10, R11 | §7.1, §7.2 R2 |
| B1 | C4 pass rule = equivalence (max \|CI bound\| < 0.25) **and** ≤ 7 of 10 same-sign pairs; the "CI contains 0" clause dropped as it rewards low power *(superseded in round 3: Major 3)* | §7.0 C4 |
| B2 | C4 computed within each of Epithelial, Stromal, Myeloids, T cells; all-cell score descriptive only; failure flags that compartment | §7.0 C4, §9 risk 6 |
| B3 | C7 added as a non-gating descriptive arm-deviation control, feasible from the pseudobulk tables plus an NCBI `gene_info` gene→arm table; dropped with a limitation if that file is unavailable | §7.0 C7, §5.3, §10 limitation 9, §11.1 |
| B4 | C8 pair-identity control added (XIST / RPS4Y1 / DDX3Y; discordance = STOP) | §7.0 C8, §9 risk 4, §11.4 |
| B5 | C2 requires rank 1 for *CD3D* in T cells and *LYZ* in Myeloids; top-2 allowed only between Stromal and Epithelial | §7.0 C2 |
| C2 (domain) | `Unknown`, KUL3 generic `Epithelial cells` and `Unspecified Plasma` excluded from numerator and denominator; per-sample percentage reported; retained-Unknown sensitivity; 5-pp completeness flag | §6, §7.2, §10 |
| C3 (domain) | `SPP1+A`/`SPP1+B` rows additionally report median UMI per cell and `AMBIENT_EPI` | §7.2 |
| C4 (domain) | Top markers of `Stromal 1/2/3` requested as a descriptive output | §11.5 |
| C5 (domain) | R9's verdict taken from the CD8-restricted version; both all-T versions reported beside it | §7.2 R9 |
| C6 (domain) | R11's *FAP* gate falls back to the `CAF_ACTIVATION` score if *FAP* is detected in fewer than half the myofibroblast pseudobulks | §7.2 |
| D1 | Integrin pairs rewritten as obligate complexes scored by the minimum of chains; *ITGB3* added; *ITGB1* flagged with its detection fraction; list reduced to 8 pairs | §7.1, §7.6 3c, config |
| D2 | CCL17–CCR4 and CCL22–CCR4 **removed**, with a statement that the DC→Treg route is not testable with this taxonomy (chosen over extending the sender set: simpler and more honest) | §7.1, §7.6 3c |
| D3 | CXCL12–CXCR4 gets pooled `Stromal 1/2/3` as a second sender, both rows reported | §7.6 3c, config |
| D4 | `TGFB_RESPONSE` annex added as a receiver-side readout for the TGFB1 pair | §7.1, §7.6 3c |
| D5 | IL1B–IL1R1 read only with the compartment-wise C4 myeloid score; inconclusive if C4 fails in Myeloids | §7.6 3c |
| E (3a–3d) | `Unknown` percentage and `frac_epithelial` added as 3a covariates (ρ before/after); border malignant-epithelial share and `COLONOCYTE_TERMINAL` reported in 3b; depth adjustment, cell counts and a label-shuffling permutation null in 3c; stress/cell-cycle/IG-TR genes excluded from HVGs and two resolutions in 3d | §7.6 |
| E1 | Aim 3a's novelty claim narrowed to "not tested in these cohorts with these labels" in view of `pelka2021hubs` | §2, §7.6 |
| F1 | Tip-like EC fraction and IgG/IgA plasma ratio added as descriptive, non-gating positive controls outside the three compartments | §7.0, §10 Fig. 2 |
| F2 | `frac_epithelial` and `frac_cells_with_CMS_subtype` added to the sample sheet, Fig. 1 and 3a | §6, §11.3, §7.6 3a |
| F3 | "Normal mucosa" provenance named explicitly in limitation 4 and as PI item P8 | §10, §12 |
| F4 | Implausibility-list rule added as risk 11 | §9 |
| F5 | Leave-one-patient-out range of the primary estimand reported for R1, R4, R7 (reported, not a verdict rule) | §7.2, §10 |
| n-consistency fixes | KUL31-T exclusion propagated: KUL3 core n = 5, 5 complete triples, 3b support 4 of 5, R6 at n = 5 | §6, §7.2, §7.6 3b |
| Declined | Nothing from the Critical, Major or Must-fix sets. Two Should-fix items are **partly** adopted: doublet rate is not added as a 3a covariate (per-cell doublet scores do not exist for inherited labels — recorded as limitation 1 instead), and the `TGFB_RESPONSE` set is frozen but **unverified** and so is annex-only until its `[CITATION NEEDED]` resolves | §7.6 3a, §7.1 |


## Amendment 1 (2026-12-19, after data acquisition; tag `g1-plan-amend-1`)

| ID | What changed | Where |
|---|---|---|
| A1-C8 | Pair-identity control given a numeric sex-call rule (the frozen row had none; the 1-UMI default flagged 7 of 22 pairs from stray UMIs). Source: `docs/stats-audit/plan-amendment-1.md` | plan controls table row C8; config `controls.C8_*` |
| A1-MIN | The 20-cell composition minimum is stated to count usable parent cells (the denominator of the estimand); the retain-excluded sensitivity applies it to all compartment cells | plan inclusion bullet; config `inclusion.min_parent_cells_counts` |

---

## Amendment 2 (2026-12-19, pre-outcome; tag `g1-plan-amend-2`)

Source: `docs/stats-audit/plan-amendment-2.md`. Decided before any target outcome, subtype count or expression value was read; exact plan text and config keys are in that file's section 3.

| ID | Decision | Reason |
|---|---|---|
| A2-D1 C2 gene lists; "should be absent" rule | **CHANGE.** Lists frozen verbatim from the domain-brief table (decisive *CD3D*, *LYZ*, *COL1A1*, *EPCAM*; should-be-absent lists as given). A should-be-absent marker passes iff `marker_rank >= 3` **or** its pooled CP10K is ≤ 0.1 × the top compartment. The lenient swap is restricted to Stromal↔Epithelial as written. Exact text in §3.1 | The literal rank rule ranks a compartment by contamination **among the non-expressing compartments**, so it fails on ambient RNA and doublets. In synthetic runs with vague priors, T cells fail C2 in 96–97 % of runs without any mislabelling. Under the completed rule the rate is ≤ 0.3 %, and 15 % genuine lineage contamination still fails in ≥ 99.5 % of runs (log) |
| A2-D3 C3 z-scope | **CHANGE (via D13).** Cohort-wide z is kept, but over eligible pseudobulks only (≥ 20 cells, excluded labels removed) | The analyst's "ordering unchanged" claim is false for multi-gene scores. Per-gene SD weights depend on the scope, and tiny or `Unknown` pseudobulks inflate the sibling maximum |
| A2-D4 C7 numeric definition | **CHANGE.** Same-compartment pooled-normal reference (for epithelium this is the plan's normal-mucosa epithelial reference). Autosomal arms only, IG/TR excluded. Genes with reference CP10K ≥ 1. log2((x+1)/(ref+1)) centred by the pseudobulk median. ≥ 20 genes per arm; deviating iff \|arm median\| ≥ 0.2. Per-sample comparison; cohort statement by strict majority. Exact text in §3.2 | Without an expression filter the arm median is pinned at ≈ 0 by non-expressed genes. Synthetic 1.5× gain: 0.021 over all genes vs 0.461 over expressed genes. The "no evidence of aneuploidy" sentence would then be produced by construction. The epithelial reference for immune or stromal compartments measures cell identity, not copy number. Sex chromosomes differ by patient sex |
| A2-D9 Operand of "reverses sign" | **CHANGE.** For R3/R9: the **mean of the stress-adjusted unshrunken log2FCs over the set genes with non-NA statistics** ≤ 0 (0 within tolerance counts as reversed). For R5b: unchanged (adjusted *SPP1* log2FC ≤ 0) | The analyst's "sum of signs > 0" is implied by the set rule (≥ 3/5 up and none down gives a sum ≥ 1), so the clause would be a no-op. The mean log2FC is the natural set direction |
| A2-D12 Count-model trap | **CHANGE (gate wiring).** Unit tests accepted as the trap, but they must gate: add trap `count_model` (the two `test_stats.py` count-model tests) to `tests.required_connected_traps`, and the gate must require `pytest_exitstatus == 0` | §11 task 10 says this trap must PASS before any verdict. At present a failing count-model test would not block |
| A2-D13 (new) Sibling sets and z-scope for all scored comparisons | **CHANGE.** Siblings and comparators = other `Cell_subtype` labels of the parent minus the excluded labels and the population's own labels, with pseudobulk ≥ 20 cells in that sample. z across exactly the eligible pseudobulks entering the comparison. Exact text in §3.3 | The plan's 20-cell pseudobulk minimum and the excluded-label rule apply to every pseudobulk; the code ignores both in C3, C4, C6 and R2 |
| A2-D14 (new) R11 gate eligibility | **CHANGE.** "Tumours having both pseudobulks" = both groups ≥ 20 cells, in tumours with ≥ 200 cells | A 2-cell "pseudobulk" is not a pseudobulk under §7.2. The code counts any group |
| A2-D15 (new) Blocking factor for `~ patient + population` (R8, R2 annex) | **CHANGE.** The block is the **sample** (`~ sample + population`), the pairing unit defined in §7.4.4(c) | With both tumour and normal samples per patient, a patient block leaves tissue-level baselines in the residual |
| A2-D16 (new) R5b "significantly down" | **CHANGE (clarification).** R5b's set is {*SPP1*}: down iff *SPP1* log2FC < 0 and raw Wald p < 0.05 (BH of one gene = p) | The code applies BH over the 4-gene `SPP1_TAM_CORE` |
| A2-D17 (new) Zero tolerance; `n_used` | **CHANGE.** \|estimate\| ≤ 1e-8 has no sign. `n_used` = number of non-zero paired differences (the realised signed-rank n). Count model and weighted estimate drop zero-in-both pairs only | A GLM on symmetric data returned −2.2e-16 and acquired a sign (log). An exact non-zero-count tie is dropped by the rank test but informative for the count model |
| A2-D18 (new) R12 row | **CHANGE.** R12 = "k of 3 of R1/R4/R7 with §7.5 label *directionally consistent* (primary contrast)", with the three labels listed. No label of its own | The code invents a sign-only label (all three agree / some / none) that ignores intervals and *not testable* |
| A2-Key `controls.C2_markers` (+ C2 rule keys) | **ADD to frozen config** (§3.6) | Required by D1 |
| A2-Key `controls.C7_*` | **ADD** (§3.6) | Required by D4 |
| A2-Key `tests.trap_status_file` | **ADD**, with `trap_gate_requires` (content hash, exit status) | D12, defect M-6 |
| A2-Key `reporting.confidence_from_targets_doc` | **ADD.** Values checked against `docs/reproduction-targets.md` and identical to the aim configs | §10 column; freezes the labels |
| A2-Key `stats.unpaired_interval_level_rule` | **ADD** | D5 |

**Declined:** a pooled DE annex for R5a (D8 alternative); running C6 as a gate in KUL3 (D6 alternative); demoting the C2 should-be-absent rule to a reported flag (D1 alternative).

---

## Amendment 3 (2026-12-19, POST-DATA; tag `g1-plan-amend-3`)

Source: `docs/stats-audit/c6-stop-assessment.md`; decided by the PI. The pre-registered outcome stays "stopped at C6".

| ID | What changed | Where |
|---|---|---|
| A3-C6 | Deviation-analysis re-evaluation of C6 (`n_used >= 8`, `n_pairs_down >= ceil(0.8 n_used)`, one-sided sign p <= 0.0547); mandatory `-A3` labelling of every downstream output | plan §7.0 C6 row, §14; `config: controls.C6_amendment3` |

**Declined:** analysing epithelium-independent targets only; lowering the 20-cell minimum; treating C6 as passed without the deviation label.
