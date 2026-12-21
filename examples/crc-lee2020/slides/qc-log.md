# Slides QC log

Decks are built by `slides/build_deck.py` and exported by `slides/export.sh` (`make slides`). Every slide of both decks was
rendered (pptx -> pdf with LibreOffice -> png at 1600 px wide) and looked at as an image, in contact sheets of four at roughly
final on-screen size and, where text was close to a limit, singly. Four render-and-fix rounds were done per language (the layout
was shared, so most fixes applied to both).

Fonts: Latin text Arial (rendered here by the metric-compatible Liberation Sans); Traditional Chinese text Noto Sans CJK TC
(SIL Open Font License, installed in this environment, nothing embedded); the commands box on the reproduce slide Courier New.
On a computer without Noto Sans CJK TC, PowerPoint substitutes another Traditional Chinese font, so line breaks in the zh-TW deck
may shift slightly; the PDF and the PNGs are the reference rendering.

Automated checks run on both .pptx files (python-pptx): 26 slides in each, speaker notes on every slide with the separator line
"=====================================", spoken part 90-109 words (English) and 126-199 Chinese characters (zh-TW), smallest font on any slide 12 pt
(footers and table cells; body text 18 pt or larger except gate labels 14 pt, role boxes 16 pt, commands 16 pt, table cells 14-16 pt),
`validate.py` of the pptx skill passes for both files, core properties author and last-modified-by "bioinfo-research-team".
Wording lint inside `build_deck.py` (fails the build with `--strict`): "reproduced" only with "deviation analysis" and "A3" in the same paragraph;
no "confirmed", "validated", "proved", "significant", "expansion", no 證實/驗證/證明/顯著/擴增; "replication" only in a negated sentence; no SPP1 fold-change number.
The "Must not be written" column of slide 22 quotes forbidden phrases on purpose and is excluded from the lint.

## English deck: crc-lee2020_walkthrough.en.pptx / .pdf / img/en/slide-01.png ... slide-26.png

Date: 2026-12-21. Looked at: all 26 slides.
Issues found and fixed:
- Figure crops cut through neighbouring sections (slivers of the next heading) on the scorecard and Aim 3 slides: crop boundaries re-chosen from the blank bands between sections; the R4 panel crop also picked up the forest-plot axis of panel B, fixed.
- Figures were too small to read when a whole figure was placed on one slide: figures are split into section crops (controls A, B, C, D, E; composition; R4 plus annex; expression; scorecard in two parts; Aim 3 A+B, C+D, E), with the rows' blank gaps removed; nothing is redrawn.
- Role boxes broke "biostatistician" across two lines: roles now in two rows of four.
- Closing slide: second line of each point overflowed its box: boxes enlarged.
- Reproduce slide: commands wrapped: comments shortened, box widened.
- Literal asterisks (markdown italics) printed on one slide: removed. A tick-mark glyph produced font warnings in the PDF: replaced by the word "passed".
- Titles of one and two lines sat at different heights: titles are top-anchored.
Remaining imperfections (not fixed): text inside the original figures is 6-8 pt at slide size (the figures were designed for print; the PNGs are linked from the README); the table slides leave white space at the bottom; slide 7's title leaves the word "pairs" alone on its second line.
Spot checks against tables: C6 p = 0.0039 = `c6_summary_SMC.tsv` sign_test_p_one_sided 0.00390625; R7 +2.47 [+1.78, +3.28] = `deviation_A3_scorecard.tsv` effect 2.465, ci 1.777-3.283; R10 rho 0.575 = `aim1_correlation_targets.tsv`/scorecard.
Human visual check: PENDING

## Traditional Chinese deck: crc-lee2020_walkthrough.zh-TW.pptx / .pdf / img/zh-TW/slide-01.png ... slide-26.png

Date: 2026-12-21. Looked at: all 26 slides.
Issues found and fixed:
- Same layout fixes as the English deck.
- English fragments inside Chinese sentences ("17 of 22", "to" between two numbers, a table header "Cohort"): replaced by Chinese forms.
- Titles that left one character alone on a second line: zh titles set at 26 pt.
- No tofu boxes or missing glyphs seen on any slide (CJK, the minus sign, rho, the superscript minus in 10-24 all render).
Remaining imperfections (not fixed): LibreOffice inserts a visible gap between full-width punctuation and adjacent Latin text or digits (for example before and after "（A3）"); this is a rendering habit, the text itself is correct. Tables that mix English file names with Chinese text wrap at slightly odd places. Figure text is English (figures were not redrawn); the slide text and notes give the Chinese term beside each first use.
Human visual check: PENDING
