# Interactive results page

`crc-lee2020-results.html` is one self-contained file (no server, no external requests). It has an English / Traditional Chinese switch (English is the default) and eight tabs: Overview, Controls, Scorecard, Composition, Expression, Correlations, Aim 3 hypotheses, Methods & limits. Every tab shows the banner "Pre-registered result: STOPPED at positive control C6 - no verdict issued"; everything else on the page is a post-data deviation analysis (amendment 3, labels A3) or exploratory.

Every chart has a "numbers behind this chart" table with a CSV download. Every view lists its source tables (`results/tables/*.tsv`). Nothing is recomputed in the browser; the only arithmetic is counting rows for a tile. SPP1 (R5b) is shown as direction only and no model-based p value is displayed.

## Rebuild
```
make interactive          # from the project root
```
This runs `_source/make_data.py` (reads only `results/tables/*.tsv` and `data/processed/sample_sheet.tsv`, writes `_source/data.json`) and then `_source/build.py` (joins `shell.html`, `charts.js`, `views.js`, `data.json`). Never edit the built HTML; edit `_source/views.js` (views and all bilingual strings, defined once with `D(key, en, zh)`), `shell.html`, `charts.js` or `make_data.py`, then rebuild.

## Layout
- `crc-lee2020-results.html` - the product.
- `_source/` - build sources (engine copy with project views, `make_data.py`, `data.json`).
- `_versions/` - kept copies of earlier builds (dated file names).

## Changes to the engine copy
Condition colours renamed to neutral names (`--case` tumour, `--ctl` normal, `--bord` border; Okabe-Ito); demo data and demo views removed; unused demo charts (volcano, grid and theme charts) removed; downloads use the browser's own file save only; default language English; a banner and footer added to the page shell.

## Notes
Table text (notes, hypotheses, caveats) is shown in English as exported; labels, banners and controls are bilingual. "Copy citation" buttons from the draft spec were not built; hovering a point shows its source table.
