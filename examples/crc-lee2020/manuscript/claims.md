# Claim-to-evidence map for REPORT.md / REPORT.zh-TW.md

Every claim sentence in the two report files maps to a row below. Paths are relative to the project root;
`T:` = `results/tables/`, `S:` = `results/summary/`, `D:` = `docs/`.
Rounding rule, stated once: numbers are copied from the source table or summary at the precision those files
print them (effects and intervals to 3 significant figures, q and p as printed, exact p-values to two
significant figures with 0.001 as the cut-off); nothing is recomputed or re-rounded in the report.

Strength-of-wording rule applied throughout: because the pre-registered result is "not issued (C6 STOP)",
**no claim in either report is allowed "demonstrates", "confirms", "validates" or "significant"**. Allowed
verbs are "was", "showed", "is consistent with", "suggests", and for A3 rows the fixed phrase
"reproduced (deviation analysis, A3)". Claims downgraded for a further reason are marked **[downgraded]**.

## §1 Result box

| # | Claim sentence (abridged) | Evidence | Statistic | Wording allowed |
|---|---|---|---|---|
| 1.1 | Pre-registered result is "stopped at C6 — no verdict issued" | `T:c6_summary_SMC.tsv`; `T:reproduction_scorecard.tsv` (all 30 rows); `D:stats-audit/c6-stop-assessment.md` §3 | `c6_pass = False`; rule "n_used < 10 → n_down ≥ 7 and n_used ≥ 9" | Statement of record; no hedging needed |
| 1.2 | All 8 usable pairs in the expected direction; one-sided sign p = 0.0039; 6–7 of 7 genes down per pair | `T:c6_summary_SMC.tsv`, `T:c6_colonocyte_SMC.tsv`; per-gene counts from `D:stats-audit/c6-stop-assessment.md` §1 | n_used 8, n_pairs_down 8, `sign_test_p_one_sided` 0.00390625 | "was lower in every usable pair" |
| 1.3 | Two of ten declared pairs fell below the 20-cell minimum (SMC05-T 13, SMC08-N 18 epithelial cells) | `D:stats-audit/c6-stop-assessment.md` §1; `data/processed/sample_sheet.tsv` | counts as stated | Factual |
| 1.4 | The bar was miscalibrated by the team's own auditor (pair count instead of evidential strength; frozen 8/10 ≈ one-sided p 0.055, ~14× weaker) | `D:stats-audit/c6-stop-assessment.md` §1 and §2 ("This is a flaw in my round-2 recommendation") | 0.0547 vs 0.0039 | Factual, self-reported |
| 1.5 | Everything else is amendment-3 deviation analysis or exploratory | `D:study-plan.md` §7.0 C6 (amendment 3) and §14; every A3 table's `deviation` column | — | Required framing (domain review, may-say 1) |

## §2 Design

| # | Claim | Evidence | Statistic | Wording |
|---|---|---|---|---|
| 2.1 | Cohort sizes and pairing | `data/README.md` §3; `T:sample_sheet_checks.tsv`; `D:study-plan.md` §5.1 | SMC 23/33/63,689, 10 pairs; KUL3 6/18/27,414 | Factual |
| 2.2 | Patient is the unit; fractions are within-compartment and of recovered cells | `D:study-plan.md` §6; [squair2021pseudobulk], [zimmerman2021pseudorep], [buttner2021sccoda] | — | Design statement |
| 2.3 | What G1 froze (estimand, test, gene sets, controls, verdict lists, families, usable-pair bar) | `D:study-plan.md` §3, §6, §7.0–7.5; `config/config.yaml` | — | Factual |
| 2.4 | Three amendments, with date/tag, content, timing, decider | `D:study-plan.md` §14 rows amend-1/-2/-3; `D:stats-audit/plan-amendment-1.md`, `plan-amendment-2.md`, `c6-stop-assessment.md`; `PROJECT.md` decision log | — | Factual; amendment 3 explicitly labelled post-data |

## §3 Controls

| # | Claim | Evidence | Statistic | Wording |
|---|---|---|---|---|
| 3.1 | C1 passed, 100 % one-to-one match in both cohorts | `T:c1_label_join_SMC.tsv`, `c1_label_join_KUL3.tsv`; `data/README.md` §3 | `n_join_mismatches = 0` | "passed" (a pre-registered control) |
| 3.2 | C8: 0 of 22 pairs discordant; the 1-UMI default had flagged 7 of 22 from 1–39 stray UMIs; parameter-invariant over a 240-combination grid; same-sex mis-pairing undetectable | `T:c8_pair_identity.tsv`, `c8_sample_detection.tsv`; `D:stats-audit/plan-amendment-1.md` §1–§3 | 0 discordant, 0 unverifiable | "passed under the amended rule", with the honest note |
| 3.3 | C2 passed in all six compartments; three should-be-absent markers passed only by the 10-fold clause (MS4A1 0.024/0.727; CD3D 0.21/12.8; EPCAM 0.31/13.9 CP10K) | `T:c2_marker_sanity_SMC.tsv`, `c2_summary_SMC.tsv`; `S:aim-1.md` §3 | values as printed | "passed", with the clause named (plan §7.0 C2 requires it) |
| 3.4 | Under the literal pre-amendment rule T cells and myeloids would have failed on ambient RNA alone | `D:stats-audit/plan-amendment-2.md` §2.1; `qc/stats-audit/plan_amend2_c2_fragility.log` | ~96 % of synthetic runs | "would have failed" — synthetic, indicative only **[downgraded: invented priors]** |
| 3.5 | C3 failed for Myofibroblasts in 1 of 8 evaluable samples; the only qualifying comparator was Pericytes, which share the contractile genes; not evidence against the label | `T:c3_summary_SMC.tsv`, `c3_ambient_annex_SMC.tsv`; `D:domain-review.md` "C3 ambient annex" | 1/8; SPP1+ 21, Treg 26 pass | "failed its frozen rule" + "carries little information" (domain review wording) |
| 3.6 | C4 flagged four compartments and the stress score is lower in tumour (−0.62, −1.04 with 9/9 one sign, −0.48, −0.64); the flag cannot manufacture a tumour-high result; no equivalence claimed | `T:c4_summary_SMC.tsv`; `S:aim-1.md` §3; `D:domain-review.md` A3 | values as printed | "cannot account for"; equivalence explicitly disclaimed (plan limitation 11) |
| 3.7 | C5: `Anti-inflammatory` absent from SMC as pre-declared; R6 not testable there | `T:c5_patient_coverage_SMC.tsv`; `D:study-plan.md` §7.2 R6 | 0 patients in both classes | "not testable", never "absent population" |
| 3.8 | C7 pattern as expected in 17 of 22 evaluable tumours | `T:c7_summary_SMC.tsv` | 17/22, strict-majority rule | "behaved as expected"; surrogate, not copy-number calling |
| 3.9 | Tip-like EC fraction lower in tumour (HL −1.40, 6 of 6 pairs); read as label semantics; not evidence of depletion | `T:descriptive_positive_controls_SMC.tsv`; `S:aim-1.md` §3; `D:domain-review.md` A1; `T:aim1_posthoc_ec_markers.tsv` | HL −1.396 [−2.12, −0.838], p 0.03125 | Negative result about the control's premise **[downgraded: domain review forbids "tip-like ECs are depleted"]** |

## §4 Deviation analysis (Aims 1–2) — scorecard table and prose

| # | Claim | Evidence | Statistic | Wording |
|---|---|---|---|---|
| 4.1 | R1 HL 5.07 [4.02, 5.99] at 0.9609, 9 pairs, q 0.00625, verdict reproduced (deviation analysis, A3) | `T:deviation_A3_scorecard.tsv` R1; `T:aim1_composition_estimates.tsv`; `S:aim-1.md` §4 | as printed; rule `7.4.1-4-A3` | "reproduced (deviation analysis, A3)" only; **never without the qualifier** |
| 4.2 | R1 per-arm numerators 0–4 (normal) vs 12–120 (tumour), zero in 4 of 9 normals; magnitude depends on the continuity correction; annotation circularity | `T:aim1_composition_per_patient.tsv`; `S:aim-1.md` §7 R1 caveats; `D:domain-review.md` A2 | counts as printed | Direction only; **no fold change, no "expansion"** **[downgraded from the paper's "expanded"]** |
| 4.3 | R1's numerators were seen by the auditor before amendment 3 | `D:stats-audit/c6-stop-assessment.md` §0; `S:aim-1.md` §7; notebook | — | Factual disclosure, required on every R1 row |
| 4.4 | R4 HL 0.42 [−0.23, 1.37], 8 pairs, q 0.38, inconclusive (underpowered by design) | `T:deviation_A3_scorecard.tsv` R4; `S:aim-1.md` §4 | rule `7.4.1-2-A3`; p_min 0.0078 > screen 0.00625 | "inconclusive by design"; **never "not reproduced"** |
| 4.5 | R4 is uninformative, not negative: normal `SPP1+` cells carry no *SPP1* (0.00 log1p-CP10K in 7 of 10 normals; counts 35…0) | `T:aim1_annotation_sanity_per_sample.tsv`; `T:aim1_posthoc_spp1_positive_cells.tsv`; `D:domain-review.md` B2 | as printed | "uninformative, not negative" (domain review must-not-say 15) |
| 4.6 | Post-hoc transcript-restricted R4: HL 2.71 [2.17, 3.28], 10 of 10 pairs, nominal p 0.00195 | `T:aim1_posthoc_r4_restricted.tsv` | as printed | **Labelled post hoc, nominal, beside the primary row** |
| 4.7 | R7 HL 2.47 [1.78, 3.28] at 0.9512, 10 pairs, q 0.0039; higher in all ten pairs; normal 1.6–4.2 % vs tumour 4.4–81 %; leave-one-out 2.27–2.60 | `T:deviation_A3_scorecard.tsv` R7; `T:aim1_composition_per_patient.tsv`; `D:domain-review.md` control 6 | as printed | "reproduced (deviation analysis, A3)" |
| 4.8 | R3 score HL 1.55 [1.12, 1.97]; 5 of 5 genes up; normal fibroblast programme reciprocally down; *POSTN* only casualty of stress adjustment | `T:aim1_expression_targets.tsv`, `aim1_expression_per_gene.tsv`; `D:domain-review.md` controls 3–4, A3 | as printed; 9/9 pairs, exact p 0.0039 | "reproduced (deviation analysis, A3)"; magnitudes quotable for R3 genes |
| 4.9 | R5b: *SPP1* direction only; 0 UMI in 6 of 9 normal pseudobulks, ≤ 9 in any; direction robust under leave-one-out, stress adjustment and the SPP1+-excluded annex; TREM2/APOE/APOC1 up, C1QA/B/C flat | `T:aim1_expression_per_gene.tsv`; `T:aim1_posthoc_spp1_excluded_myeloid.tsv`, `aim1_posthoc_spp1_excluded_per_sample.tsv`; `D:domain-review.md` B1 | log2FC withheld by rule | **No fold change may be quoted anywhere** (round-1 Major 3; domain review must-not-say 14) |
| 4.10 | R9 score HL 1.32 [0.85, 1.87], 10 of 10, exact p 0.00195; composition explains a large share of the all-T change; within-CD8 decomposition not computable | `T:deviation_A3_scorecard.tsv` R9; `T:aim1_r9_decomposition.tsv`; `T:aim1_posthoc_cd8_decomposition.tsv` | shares 0.64 (CTLA4), 0.53 (TIGIT) composition | Direction only; "individually more exhausted" stays a hypothesis **[downgraded: domain review hypothesis 12]** |
| 4.11 | R10 ρ 0.575 (bootstrap 0.061–0.883), 19 of 23 tumours, q 0.0164; R11 ρ 0.317 [−0.155, 0.689], q 0.207; both inconclusive by design irrespective of p; |ρ| ≥ 0.46 needed at n = 19; FAP gate evaluable in 6 of 23 | `T:aim1_correlation_targets.tsv`; `T:aim1_r11_fap_gate.tsv`; `S:aim-1.md` §7 | as printed; rule `7.4.3-2-A3` | "neither support nor evidence against"; **not a nominal result** |
| 4.12 | R2 4 of 10 pairs with 5 evaluable tumours; R5a 7 of 10 with 9 evaluable; R8 6 of 6 genes up | `T:aim1_annotation_sanity_summary.tsv`; `S:aim-1.md` §5 | as printed | Evaluability outcomes, not evidence about the paper |
| 4.13 | Expression family p values are model-based; R3 driven by *CTHRC1*, R9 by *CTLA4*; distribution-free floor 0.0039 / 0.00195 | `T:deviation_A3_scorecard.tsv` notes; `D:stats-audit/round-1.md` Major 3 | 1.45e-34, 4.15e-32, 2.96e-24 vs 0.0039 | Must appear with the caveat; **never "significant"** |
| 4.14 | KUL3: R1 core 3.70 [3.18, 6.78] and border 4.20 [2.06, 6.34]; R3 core 1.51, border 1.57 — four directionally consistent rows | `T:scorecard_KUL3.tsv`; `T:aim2_composition_estimates.tsv`, `aim2_expression_targets.tsv` | rule `7.5-consistent-A3` | "directionally consistent (A3)"; **never "replicated" / "replication"** |
| 4.15 | KUL3 R4, R7, R5b, R9 not testable (4, 4, 4 and 2 core pairs); not testable is an inclusion outcome; R4 core estimates 4.09 [2.38, 5.53] | `T:scorecard_KUL3.tsv`; `S:aim-2.md` §4 and §7 | as printed | "inclusion outcome, not a null" |
| 4.16 | R12 counts 1 of 3 sign agreements | `T:scorecard_KUL3.tsv` R12; `S:aim-2.md` §4 | 1 of 3 | Descriptive summary row, no label of its own |
| 4.17 | Cohort differences can never be attributed to biology | `D:study-plan.md` §6 confounder table; `S:aim-2.md` vocabulary box | — | Prohibition, stated as such |
| 4.18 | The pre-registered deliverable holds only "not issued (C6 STOP)" | `T:reproduction_scorecard.tsv`; `D:stats-audit/round-2.md` §1 Major 1 | 30 of 30 rows | Factual |

## §5 Aim 3

| # | Claim | Evidence | Statistic | Wording |
|---|---|---|---|---|
| 5.1 | 3a partial ρ 0.309 / 0.467 / −0.173; intervals span zero; leave-one-out sign unstable for 2 of 3; ledger "contradict (leave-one-out instability clause; uninformative about absence)" | `T:aim3_exploratory_3a_associations.tsv`; `T:aim3_exploratory_hypothesis_ledger.tsv`; `S:aim-3.md` 3a | as printed | Hypothesis only; "uninformative about absence" must accompany "contradict" |
| 5.2 | Myofibroblast–Treg is attenuated, not vanished (0.55 → 0.47; 6–7 covariate columns, 11–12 residual df) | `S:aim-3.md` 3a; `D:stats-audit/round-2.md` A3 | as printed | "attenuated, not vanished" (audit-mandated wording) |
| 5.3 | 3b monotone in 4 of 5, 1 of 4, 3 of 3; Page's L 69 / 53 / 42; ledger inconclusive | `T:aim3_exploratory_3b_trend.tsv`; `S:aim-3.md` 3b | as printed; p_min printed beside | Page's L is a summary statistic, not evidence |
| 5.4 | 3b cannot separate zone from tumour content (CMS share 0 in every border sample by annotation construction; colonocyte score tumour-like in most scored border pieces) | `T:aim3_exploratory_3b_border_tumour_content.tsv`; `D:stats-audit/round-2.md` A2 | as printed | Required caveat |
| 5.5 | 3c not evaluable as specified: ≤ 2 scorable SMC pairs per row, 0 KUL3 core pairs; no myofibroblast row can be scored | `T:aim3_exploratory_3c_pairs.tsv`; `S:aim-3.md` 3c | as printed | "not evaluable", never "co-occurrence is absent" |
| 5.6 | The 3c permutation p is blank by design (null on score levels, statistic on differences) | `T:aim3_exploratory_3c_pairs.tsv` (`p_permutation_nominal` = NA); `D:stats-audit/round-2.md` A1 | — | Factual |
| 5.7 | 3d: direction unchanged in 10 paired patients at both resolutions; 9 pairs under the cell minimum (HL 5.48 / 5.33, nominal p 0.0039); purities 0.84 / 0.91, 0.95, 0.99; same-data robustness check | `T:aim3_exploratory_3d_r1_recomputed.tsv`, `3d_label_match.tsv`; `D:stats-audit/round-2.md` A4 | as printed | "label-robustness check, not independent evidence" |
| 5.8 | H-1…H-5 are proposed but untested ("not run"; H-4 inconclusive, tied to 3d) | `T:aim3_exploratory_hypothesis_ledger.tsv`; `D:domain-review.md` H-1…H-5 | — | Hypotheses on the record only |
| 5.9 | Mechanism established: no | every ledger row's `mechanism_established` column | NO | Must be explicit |

## §6 Process

| # | Claim | Evidence | Wording |
|---|---|---|---|
| 6.1 | The full text was never obtained; all targets are abstract-level; the standing rule that followed | `D:reproduction-targets.md` "Read this first"; `refs/literature-review.md` "Evidence limits"; `PROJECT.md` decision log; notebook (full-text rule entry) | Factual, self-reported failure |
| 6.2 | C8 had no detection rule in the frozen plan | `D:stats-audit/plan-amendment-1.md` §0 | Factual |
| 6.3 | 18 plan gaps closed before unblinding; literal C2 rule ~96 % failure; literal C7 could not detect a 1.5× arm gain (median 0.021) | `D:stats-audit/plan-amendment-2.md` §1 (D1–D18), §2.1–2.2; `qc/stats-audit/plan_amend2_c2_fragility.log`, `plan_amend2_code_checks.log` | Synthetic rates are indicative only |
| 6.4 | 20 code defects (9 Major, 11 Minor) found before the first run | `D:stats-audit/plan-amendment-2.md` §4 | Factual |
| 6.5 | C6 STOP and the PI's choice of option A + labelled deviation analysis | `D:stats-audit/c6-stop-assessment.md` §3; `PROJECT.md` decision log | Factual |
| 6.6 | Blinding breach: the C3 annex exposed R1 numerators to the auditor before amendment 3 | `D:stats-audit/c6-stop-assessment.md` §0; `S:aim-1.md` §7 R1; notebook | Factual disclosure |
| 6.7 | Count-model intervals were 5–30× too narrow (R4's wrongly excluded 0); verdict-neutral; fixed and re-run | `D:stats-audit/round-1.md` Major 2; `D:stats-audit/round-2.md` §1; `T:aim1_composition_estimates.tsv` (`ci_*_count`) | "verdict-neutral" is the audit's own finding |
| 6.8 | A commit made with `git add -A` mislabelled history | notebook (round-2 fixes entry) | Factual, no history rewrite |
| 6.9 | Independent recomputation matched the pipeline (0 of 39 composition fields mismatched; SPP1 exact; R3 within 1e-4; identical q) | `D:stats-audit/round-1.md` "Verified OK"; `qc/stats-audit/results_r1_*.log` | Factual |

## §7–§8 Limitations and reproduction

| # | Claim | Evidence |
|---|---|---|
| 7.1 | Limitations 1–11 | `D:study-plan.md` §10 limitations 1–11; `S:aim-1.md` §10 (annotation circularity; one-arm floors); `D:domain-review.md` "Citations still needed" |
| 7.2 | What would change the conclusions | `D:domain-review.md` H-4 and "Questions for the PI"; `S:aim-1.md` §8 "Story"; `D:study-plan.md` §10 |
| 8.1 | Make targets, order, and the `make test` precondition | `Makefile`; `S:aim-1.md` §2 (trap-gate decision-log row) |
| 8.2 | Environment and recorded versions; seed 20240101 | `environment.yml`; `results/logs/environment-versions.json`; `config/config.yaml`; notebook (re-run entry) |
| 8.3 | Runtime and memory: h5ad build 4 min 16 s at 2.65 GB peak; Aims 1–2 6.8 min; Aim 3 1.8 min | `data/README.md` §3; notebook (run entries) |
| 8.4 | Script 10 exits 4 by design | `Makefile` (analysis target); `D:study-plan.md` §7.0 C6 amendment 3; `analysis/lib/aim.py` mode layer |

## Claims deliberately NOT made

Taken from `D:domain-review.md` "Not supported — must not be written" and the plan's vocabulary rules; the reports
contain none of these: any "reproduced" without the A3 qualifier; any count of reproduced targets as the study's
result; any SPP1 fold change or the numbers 10.1 / 9.3 / 7.26 as effect sizes; "SPP1+ macrophages are not enriched
in tumour" or "R4 failed to reproduce"; "tip-like endothelial cells are depleted in colorectal tumours"; any M1/M2
or pro-to-anti-inflammatory shift; "expansion" of any population; any claim about cells per unit tissue,
co-localisation, interaction, causation or prognosis; any attribution of an SMC/KUL3 difference to biology;
"tissue handling did not differ between tumour and normal"; the word "replication" for KUL3; and any Aim-3 row
stated as a finding.
