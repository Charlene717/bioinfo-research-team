# Figure QC log

One block per figure and revision. The figure designer records the rendered-image check; only the PI (or a named person) replaces `PENDING` after looking at the figure.

<!--
## fig1 — YYYY-MM-DD
- Files: figures/output/fig1.pdf, fig1.png
- Rendered-image check: labels legible at print size; no clipping; legend colours match; n shown; two numbers spot-checked against results/tables/...
- Issues fixed: ...
- Human visual check: PENDING
-->

## fig1_design_and_controls — 2026-12-19
- File: figures/output/fig1_design_and_controls.png (rendered, opened and read at 180 mm width)
- Checked: schematic text fits boxes; C6 pairs (8, all lower in tumour) and "8 of 10 usable" match c6_summary_SMC; C2 grid hatches 3 ten-fold-only markers (matches c2_marker_sanity_SMC); C7 17 of 22 matches c7_summary_SMC; footer present.
- Issues fixed: overlapping captions and clipped text in the first render; panel letters moved; long labels shortened. Remaining: about 15 mm of empty space at the bottom; 2 of 10 declared C6 pairs are not drawn (no scores in the table).
- Human visual check: PENDING

## fig2_composition_smc — 2026-12-19
- File: figures/output/fig2_composition_smc.png
- Checked: n and HL per panel match aim1_composition_estimates (R1 9 pairs, R4 8, R7 10); hollow markers = zero numerators; annex D lighter and dashed; "uninformative, not negative" box on R4.
- Issues fixed: clipped right-hand text, overlapping n label and axis, annex y label collision.
- Human visual check: PENDING

## fig3_expression_smc — 2026-12-19
- File: figures/output/fig3_expression_smc.png
- Checked: SPP1 drawn as arrows, no magnitude printed; 6 of 9 zero-UMI normals matches aim1_expression_targets; per-gene values match aim1_expression_per_gene (spot check FAP, CTLA4).
- Issues fixed: title overflow, legend spacing, note overlapping the footnote. Per-gene k of n not available in the tables (gene-set score k of n shown).
- Human visual check: PENDING

## fig4_scorecard_and_validation — 2026-12-19
- File: figures/output/fig4_scorecard_and_validation.png
- Checked: header band states "NOT ISSUED (C6 STOP)"; every SMC verdict carries "(A3)"; R1 SMC +5.07 and KUL3 core R1 +3.70 match deviation_A3_scorecard; not-testable rows greyed; R5b arrow only.
- Issues fixed: label/cohort column overlap, clipped verdict text (wrapped), overflow of the bottom notes. Block spacing is tight but legible.
- Human visual check: PENDING

## fig5_aim3_hypotheses — 2026-12-19
- File: figures/output/fig5_aim3_hypotheses.png
- Checked: 3a n = 19 and rho values match aim3_exploratory_3a_associations; ledger statuses match the ledger (contradict, inconclusive, not run shown as untested); footer includes "exploratory, hypothesis only".
- Issues fixed: overlap of KUL3 sign text with panel B, caption collisions, ledger overlapping footer. Bootstrap interval level is not recorded in the 3a table, stated as such in the panel.
- Human visual check: PENDING

## Revision 2026-12-19 (final tables) - all five figures re-rendered and re-read
- Fig 1: height 236 -> 225 mm, empty bottom band removed. Fig 2: counts now "n of 10 declared pairs used; k higher in tumour" below the axes (no collision), "hollow circles", annex D labelled "post hoc, nominal, changes no verdict". Fig 3: R5b strip title reads "direction only; 6 of 9 normal pseudobulks have 0 SPP1 UMI" from the table; no p values printed. Fig 4: expression axis "z units, within-cohort" plus the cohort-overlap heuristic note. Fig 5: A (covariate wording, attenuated not vanished, percentile bootstrap), C (colonocyte score plotted beside epithelial share; CMS-share and 4 of 6 caveat), D (10 paired patients x 2 resolutions, all purities, same-data caveat), E (qualified statuses).
- Human visual check: PENDING (all five figures)
