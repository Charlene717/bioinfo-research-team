# Figures

Five figures (PNG, 300 dpi, 180 mm wide), one Python script each in `figures/scripts/`; `figures/scripts/_common.py` is the shared palette and helper module (import only).

| Figure | Script | Output |
|---|---|---|
| 1 Design and controls | `fig1_design_and_controls.py` | `output/fig1_design_and_controls.png` |
| 2 Composition (SMC) | `fig2_composition_smc.py` | `output/fig2_composition_smc.png` |
| 3 Expression (SMC) | `fig3_expression_smc.py` | `output/fig3_expression_smc.png` |
| 4 Scorecard and KUL3 consistency | `fig4_scorecard_and_validation.py` | `output/fig4_scorecard_and_validation.png` |
| 5 Aim 3 exploratory | `fig5_aim3_hypotheses.py` | `output/fig5_aim3_hypotheses.png` |

Regenerate everything from the project root: `make figures` (runs `figures/scripts/fig*.py` with `python`). One figure: `python figures/scripts/fig2_composition_smc.py`.

Rules: matplotlib only (Agg), reads only `results/tables/*.tsv` and `data/processed/sample_sheet.tsv`, no statistic is recomputed; every script checks its input columns and exits with a message naming the missing table or column. Every figure carries the footer "Pre-registered result: stopped at control C6 (no verdict). Panels show a post-data deviation analysis (A3)" (Figure 5 adds "Aim 3: exploratory, hypothesis only"). Legends: `legends.md`; rendered-image checks: `qc-log.md`; interactive page spec (not built): `interactive-page-spec.md`.
