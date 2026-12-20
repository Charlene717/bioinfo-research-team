# Interactive results page - specification (draft, not built)

One self-contained HTML file, English / Traditional Chinese toggle (all labels, banners and tooltips in both languages; numbers and gene names never translated), no server, data embedded as JSON generated from `results/tables/` at build time. No statistic is recomputed in the browser.

## Mandatory banners (both languages, always visible, not dismissible)
1. Top banner: "Pre-registered result: STOPPED at control C6 - no verdict issued. Everything on this page is a post-data deviation analysis (amendment 3, labels suffixed A3)." / 繁中 equivalent.
2. On every Aim 1 and Aim 2 view: "Deviation analysis (A3): not a pre-registered reproduction. KUL3 is a consistency check with no test."
3. On the Aim 3 view and the ledger: "Exploratory, hypothesis only. No mechanism is established."
4. Footer on every view: the figure footer line; data are public and de-identified; fractions are of recovered cells.
5. Wherever R5b / SPP1 appears: "Direction only: the normal baseline is zero in most samples." No fold change shown. Wherever R1 / R4 appear: "Read direction, not size."

## Views and feeding tables
| View | Content | Tables |
|---|---|---|
| Scorecard browser | one row per target x cohort x contrast; columns side by side: pre-registered verdict (always "not issued (C6 STOP)"), deviation verdict or consistency label (A3), effect, interval, n pairs, family, notes; filter by family and cohort; core and border never pooled; not-testable rows greyed with reason; no tally, no stars | `deviation_A3_scorecard`, `reproduction_scorecard` (pre-registered columns) |
| Composition explorer | choose R1, R4, R7 and a sensitivity analysis; paired per-patient points, HL and exact interval, numerators per arm, excluded pairs and reason; R4 post-hoc annex toggle (lighter, labelled) | `aim1_composition_per_patient`, `aim1_composition_estimates`, `aim2_composition_estimates`, `aim1_posthoc_r4_restricted`, `aim1_posthoc_spp1_positive_cells` |
| Expression per-gene explorer | gene search; main versus stress-adjusted log2FC with Wald interval for the cohort and contrast chosen; annex genes behind a toggle; SPP1 shown as direction only | `aim1_expression_per_gene`, `aim2_expression_per_gene`, `aim1_expression_targets`, `aim2_expression_targets` |
| Controls | C6 pairs and the failed rule text, C2 grid, C3, C4, C5, C7 tiles | `c6_*`, `c2_*`, `c3_*`, `c4_*`, `c5_*`, `c7_*`, `controls_status_*` |
| Aim 3 ledger | hypotheses with status exactly as in the ledger (contradict / inconclusive / `not run` shown as untested) plus the qualifier line (3a: leave-one-out instability, uninformative about absence; 3c: not evaluable as specified; 3d: by criterion, no verdict issued), what was shown and not shown, what would falsify it, validation experiment; 3a-3d plots as in Figure 5 (3b panel pairs the fractions with `frac_epithelial` and `colonocyte_terminal_score`; CMS share is not shown as a malignant share). 3c per-row scorability from `aim3_exploratory_3c_pairs`; its `p_permutation_nominal` is NA by design and is never displayed | `aim3_exploratory_hypothesis_ledger`, `aim3_exploratory_3a_associations`, `aim3_exploratory_3a_kul3_sign_consistency`, `aim3_exploratory_3b_per_patient`, `aim3_exploratory_3b_trend`, `aim3_exploratory_3b_border_tumour_content`, `aim3_exploratory_3c_pairs`, `aim3_exploratory_3d_r1_recomputed`, `aim3_exploratory_3d_label_match` |

Interaction: hover shows the source table and column; every number links to its table row id; a "copy citation" button copies table name and row. Colours and shapes as in the static figures (normal blue circle, tumour vermillion square, border orange diamond; Okabe-Ito); colour-blind safe; text at least 9 px.

## Additional mandatory texts (from the final audit)
- Expression view and scorecard: gene-set score effects are in z units standardised within each cohort, so overlap between cohorts is a heuristic; no model-based p value is displayed (the patient-level k of n pairs is shown instead); SPP1: "direction only; 6 of 9 normal pseudobulks have 0 SPP1 UMI" (values read from `aim1_expression_targets`).
- 3b view: "CMS share is 0 in every border sample by annotation construction; epithelial share mixes normal and malignant epithelium; the colonocyte score reads tumour-like in 4 of 6 border pieces, so the ordering cannot be separated from tumour content."
- 3d view: "same data - a label-robustness check, not independent evidence"; 10 paired patients, 9 under the 20-cell minimum; all matched-cluster purities listed.
- 3a view: percentile bootstrap interval (no level stated unless the table records one); "attenuated, not vanished" for myofibroblast-Treg.
- Not-built status: this page has not been implemented; no number on it may be typed by hand.
