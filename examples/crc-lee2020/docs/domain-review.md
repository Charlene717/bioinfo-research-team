# Domain review — crc-lee2020

Written by `domain-expert`. One dated section per review; earlier sections are never rewritten.

---

## 2026-12-19 — Plan review (pre-G1)

**Verdict: CONCERNS** — the design, the unit of replication, the compositional handling and the honesty framing are
biologically sound and unusually careful. The concerns are concentrated in **§7.1 (frozen gene sets)**, in the
**pass rule of technical control C4**, and in the **sender assignments of `LR_FROZEN`**. Because §7.1 states that the
gene sets are "fixed here, never edited after G1", these must be corrected *before* the tag, not afterwards.

Scope of this review: `docs/study-plan.md` (DRAFT 2026-12-19), checked against `docs/domain-brief.md`,
`docs/reproduction-targets.md`, `refs/literature-review.md` and the keys present in `refs/references.bib`.
No data, count matrix or expression value was read.

> **Citation status.** `refs/references.bib` is no longer empty (the note at the top of `docs/domain-brief.md` is
> stale and should be refreshed when the brief is next touched). Keys used below all exist in the `.bib`. Biological
> statements not tied to a key are labelled **domain knowledge (unverified)** or **hypothesis**, and the papers that
> would verify them are listed as `[CITATION NEEDED: …]` at the end of this section for `literature-scout`.

---

### Positive controls (expected → observed, with table/figure reference)

No data analysed; this column records what the plan has pre-specified and what I judge it should pre-specify.
"Observed" is filled at the results review.

| # (brief) | Expected | Covered by the plan? | Observed |
|---|---|---|---|
| 1 Terminal colonocyte markers down in tumour epithelium | Down in ≥ 8/10 SMC pairs | **Yes — C6, STOP gate** (Fig. 2) | pending |
| 2 Inferred CNV burden in tumour epithelium only | present in tumour epithelium, flat in immune/stromal | **Dropped** (§7.0 note) — see concern B3; a cheap pseudobulk substitute is proposed | pending |
| 3 CAF activation genes up in tumour fibroblasts | Up | Yes — R3, but the **scored set is not an activation set** (concern A1) | pending |
| 4 Normal lamina propria fibroblast program down/diluted | Down | Annex only (`NORMAL_FIBRO`) — acceptable as an annex, but see concern A3 | pending |
| 5 SPP1+/TREM2+ TAM fraction up in tumour myeloid | Up | Yes — R4 (primary), R5a/R5b | pending |
| 6 Treg fraction of T cells up in tumour | Up | Yes — R7 (primary) | pending |
| 7 CD8 exhaustion program up in tumour | Up | Partly — R9 uses a 3-gene checkpoint set on **all** T cells, not on CD8 (concern C5) | pending |
| 8 Tip-like EC fraction up in tumour | Up | **Not pre-specified** — see concern F1 (cheap, independent, and the only positive control in the plan that is not in one of the three target compartments) | pending |
| 9 IgG/IgA plasma-cell ratio up in tumour | Up | **Not pre-specified** — see concern F1 | pending |
| 10 Dissociation program should NOT differ tumour vs normal | No systematic difference | Yes — C4, but the **pass rule is biased towards passing** and the score is composition-confounded (concerns B1, B2) | pending |
| 11 Every population present in ≥ 2 patients per class | Yes | Yes — C5 | pending |

The plan's gating-control design is good: C1 (join), C2 (marker rank), C6 (differentiation loss) are the right three
hard stops, and making C6 a **STOP all biology** gate rather than a reported statistic is the correct call — loss of
terminal colonocyte differentiation is as close to a guaranteed result as CRC transcriptomics offers
[`guinney2015cms`; and the general CRC literature in `refs/literature-review.md` §3].

---

### Biological concerns (numbered; location → concern → why → how to check)

#### A. Frozen gene sets (§7.1)

**A1 — `CAF_ACTIVATION` is two-fifths pan-fibroblast collagen and one-fifth a gene fibroblasts barely express. MUST FIX.**
Location: §7.1 `CAF_ACTIVATION = FAP, COL1A1, COL1A2, POSTN, TGFB1`; decision rule in R3 ("≥ 3/5 genes up at
BH q < 0.05, no gene significantly down").
Concern: *COL1A1* and *COL1A2* are **pan-fibroblast structural genes**, not activation genes — normal colonic lamina
propria fibroblasts express them at high level, and they are simultaneously the heaviest fibroblast ambient species
in a dissociated gut library (domain brief artefact 2). *TGFB1* in scRNA-seq is expressed predominantly by myeloid and
lymphoid cells, not by fibroblasts, and is poorly captured (**domain knowledge (unverified)**; the plan already flags
it). The practical consequence is that **R3's "≥ 3/5" rule can be satisfied by *COL1A1* + *COL1A2* + *POSTN* alone**,
i.e. by total collagen mass / ambient load rather than by CAF activation — and *COL1A1*/*COL1A2* are also already in
`ECM_CORE`, so the same two genes decide two targets. Meanwhile the genes that are genuinely tumour-restricted in CRC
fibroblasts (*FAP*, *CTHRC1*, *INHBA*, *COL10A1*, *MMP11*) are split across the scored set and the unscored annex.
Why it matters: R3 is the plan's test of positive control 3, and `qi2022fap` defines the comparator population by
*FAP*; a positive R3 driven by collagen would be reported as "CAF activation reproduced" when it is not evidence of
activation.
How to check: the proposed set is still frozen pre-hoc and has the same size, so nothing about the inference changes.
**Exact change to the plan text (§7.1):**
```
CAF_ACTIVATION        FAP, POSTN, CTHRC1, INHBA, MMP11
CAF_ACTIVATION_ANNEX  COL10A1, THBS2, COMP, TGFB1, COL1A1, COL1A2
```
and in §7.2, R3, replace the parenthetical "*TGFB1* flagged (low capture, ambient-prone)" with
"*TGFB1*, *COL1A1* and *COL1A2* are reported in the annex only: they are pan-fibroblast / myeloid-dominated genes and
cannot separate activation from fibroblast mass or ambient collagen." Keep "≥ 3/5 up at BH q < 0.05 with no gene
significantly down".

**A2 — `SPP1_TAM` as frozen is a generic macrophage set; only four of its ten genes are state-specific. MUST FIX.**
Location: §7.1 `SPP1_TAM`; used in C3's pass rule and in R5a's verdict ("`SPP1_TAM` support genes elevated").
Concern: *C1QA/B/C* mark **all** tissue-resident macrophages, including the tolerogenic normal-mucosa population and
the KUL3 `Anti-inflammatory` label; *CD68* is pan-myeloid; *FN1* is high in fibroblasts and in tumour epithelium and
is ambient-prone in exactly the libraries where *SPP1* is; *MMP9* is shared with neutrophils and with ambient.
Scoring these ten together makes the set rank highest in whichever myeloid subtype is most "macrophage-like", which
is not the question R5a asks. C3's own rule already names the right four genes (*SPP1*, *TREM2*, *APOE*, *APOC1*), so
the fix is to make the frozen set agree with the gate.
**Exact change to the plan text (§7.1):**
```
SPP1_TAM_CORE         SPP1, TREM2, APOE, APOC1
SPP1_TAM_ANNEX        C1QA, C1QB, C1QC, CD68, FN1, MMP9   # pan-macrophage / ambient-prone; reported, not scored
```
and in §7.2 R5a replace "`SPP1_TAM` support genes (*TREM2*, *APOE*, *APOC1*)" with "`SPP1_TAM_CORE` support genes
(*TREM2*, *APOC1*, *APOE*)"; in C3 replace "`SPP1_TAM`" wherever the score is computed with "`SPP1_TAM_CORE`".
Note for interpretation: *APOE* is the weakest of the four here because it is also a normal-fibroblast and a
resident-macrophage gene (see A3); *TREM2* and *APOC1* carry most of the lipid-associated-TAM specificity
[`qi2022fap`; `bill2023cxcl9spp1`].

**A3 — the same gene is a "normal fibroblast" marker and a "SPP1 TAM" marker. SHOULD FIX.**
Location: §7.1 `NORMAL_FIBRO = ADAMDEC1, APOE, CXCL14` vs `SPP1_TAM` (contains *APOE*).
Concern: *APOE* appears in both sets, and *ADAMDEC1* is expressed by intestinal **macrophages and dendritic cells** as
well as by lamina propria fibroblasts (**domain knowledge (unverified)**,
`[CITATION NEEDED: ADAMDEC1 cellular source in human colon — Smillie 2019 Cell PMID 31348891 / Kinchen 2018 Cell PMID 30270042]`).
So two of three genes in a three-gene set are shared with the myeloid compartment, which is precisely the compartment
whose ambient RNA increases in tumour. Only *CXCL14* is fibroblast-restricted here.
Change: add *CCL8*, *CCL11* and *PI16* to `NORMAL_FIBRO` (all are lamina propria / adventitial fibroblast genes named
in the domain brief or standard in colon mesenchyme taxonomies, **unverified**) and move *APOE* to an annex, so that
the annex is not decided by two macrophage-shared genes. This is "should", not "must", because `NORMAL_FIBRO` is
reported as an annex and does not carry a verdict.

**A4 — `TREG_CANONICAL` can be satisfied without any Treg-specific gene. SHOULD FIX.**
Location: §7.1 `TREG_CANONICAL = FOXP3, IL2RA, CTLA4, TIGIT, TNFRSF18`; R8 verdict "≥ 3/5 up at BH q < 0.05", with
*FOXP3*'s individual failure explicitly not counted against the target.
Concern: with *FOXP3* excused, the remaining four are all **activation-inducible on conventional CD4 T cells** and
*CTLA4*/*TIGIT* are also high on exhausted CD8 T cells, which make up a large share of the tumour T-cell comparator
(domain brief, T/NK table; `zhang2018tcell`). R8 could therefore pass on a mislabelled activated-CD4 cluster — which
is exactly the implausible observation the brief lists. The Treg-specific axis is *FOXP3* + *IKZF2* (Helios), plus
*IL2RA*-high.
Change: `TREG_CANONICAL  FOXP3, IL2RA, CTLA4, TIGIT, TNFRSF18, IKZF2` with verdict "≥ 4/6 up at BH q < 0.05, **of
which at least one of *FOXP3* or *IKZF2***". Remove *IKZF2* from `TREG_ANNEX`. This keeps the plan's tolerance for
sparse *FOXP3* capture while preventing a pure-activation pass.

**A5 — `DISSOC_STRESS` content is reasonable; two additions. NOTE.**
The list is a faithful rendering of the warm-digestion immediate-early/heat-shock program
`[CITATION NEEDED: van den Brink 2017, Nat Methods, doi:10.1038/nmeth.4437 — already flagged in the plan]` and every
symbol is a current HGNC symbol. Optional additions that increase sensitivity without changing its meaning: *EGR2*,
*EGR3*, *HSPA6*, *HSPH1*, *PPP1R15A*, *RHOB*. Not a must-fix. One real conflict worth recording: *IL1B* and *CXCL8*
are dissociation-inducible (domain brief artefact 1) **and** *IL1B* is a frozen ligand in `LR_FROZEN` — see D5.

**A6 — gene-symbol audit. NOTE.** I checked every symbol in §7.1 against current HGNC usage from domain knowledge:
all are current approved symbols, with no withdrawn or aliased entries (notably *SELENOP* is used rather than the
withdrawn *SEPP1* in the brief, and *CMKLR1*, *RARRES2*, *TNFRSF18*, *HAVCR2*, *ENTPD1*, *MS4A12*, *PHGR1*, *PIGR*
are all current). `AMBIENT_EPI` and `AMBIENT_IG` are well chosen for gut libraries; *HBB*/*HBA1*/*HBA2* (the third
ambient species named in the brief) are **not** in `AMBIENT_EPI` — consider an `AMBIENT_HB` annex, since blood content
plausibly differs between a tumour piece and endoscopic normal mucosa (NOTE, not must-fix).

**A7 — `COLONOCYTE_TERMINAL` is a good positive-control set. NOTE.** *CA1*, *CA2*, *MS4A12*, *AQP8*, *GUCA2A*,
*GUCA2B*, *CEACAM7* are the correct species-correct human colon terminal-differentiation genes and *MS4A12* in
particular is colon-restricted. No change requested. The one caveat is C-level, not gene-level: see B3.

**A8 — `CONTRACTILE_ANNEX` / R2 comparator restriction: endorsed. NOTE.**
The §7.2 R2 change (comparator restricted to `Stromal 1/2/3`; *ACTG2*/*MYH11* moved to an unscored annex) is
**correct and is the single most important gene-set decision in the plan**. *ACTA2*/*TAGLN*/*MYL9* cannot separate
myofibroblasts from pericytes or smooth muscle, and smooth-muscle abundance is a readout of how much muscularis
mucosae the piece contained, not of disease (domain brief, stromal table). I would add one line to R2: the annex
should be **read as a contamination check** — if *MYH11*/*DES*/*RGS5*/*NOTCH3* are also elevated in `Myofibroblasts`,
the label contains pericytes/SMC and R1 and R11 inherit that. **Exact addition to R2's "Statement and decision"
cell:** "The annex (*ACTG2*, *MYH11*) is read together with *DES*, *RGS5* and *NOTCH3* as a pericyte/smooth-muscle
contamination check on the `Myofibroblasts` label; elevation of these in `Myofibroblasts` is reported as a caveat on
R1, R10 and R11." (SHOULD FIX — cheap, and it is the check the brief asks for.)

#### B. Controls and the STOP gate (§7.0)

**B1 — C4's pass rule rewards low power. MUST FIX.**
Location: §7.0 C4, "Pass = paired tumour−normal difference has a 95% CI containing 0".
Concern: with n = 10 the CI will contain 0 for all but very large differences, so the control **passes by default**
and the plan's safety net for its single biggest technical confounder (tumour tissue needs harsher digestion than
normal mucosa — domain brief artefact 1) never fires. A control whose failure mode is invisible is not a control.
The sensitive readout at n = 10 is **sign concordance**, not the CI.
**Exact change to the plan text (§7.0, C4 "Pass rule"):** "Pass = the paired tumour−normal difference has a 95% CI
containing 0 **and** fewer than 8 of 10 pairs share the same sign **and** |median paired difference| < 0.25
log-normalised units. The median difference, its CI and the sign count are reported in Fig. 2 whether or not the
control passes." (Thresholds are pre-specified here and are a judgement call — the biostatistician should sanity-check
0.25; the sign-count rule is the part I consider essential.)

**B2 — the dissociation score is computed over all cells, so it is composition-confounded. MUST FIX.**
Location: §7.0 C4, "`DISSOC_STRESS` score per sample (mean of log-normalised pseudobulk of the frozen list, **all
cells**)".
Concern: the stress program's amplitude differs by an order of magnitude between cell types (myeloid and fibroblast
high, epithelial and plasma low — **domain knowledge (unverified)**). Tumour and normal samples differ substantially
in composition, so an all-cell score will differ between classes even with identical handling, and conversely a real
handling difference can be masked by a composition shift in the opposite direction. The score must be computed
**within compartment**.
**Exact change to the plan text (§7.0, C4 "Control"):** "`DISSOC_STRESS` score per sample **computed separately
within each of `Epithelial cells`, `Stromal cells`, `Myeloids` and `T cells`** (mean of log-normalised pseudobulk of
the frozen list), with the all-cell score reported alongside as a descriptive only. The pass rule is applied to each
of the four compartment-wise scores; failure in any of Stromal, Myeloids or T cells flags the expression targets of
that compartment." Correspondingly in §9 risk 5, replace "expression targets flagged" with "the expression targets of
the affected compartment flagged".

**B3 — dropping the inferred-CNV control is acceptable, but C6 is partly circular and a cheap substitute exists. SHOULD FIX.**
Location: §7.0 note, "Dropped … inferred copy-number burden … C2 + C6 replace it".
Assessment: **dropping `infercnvpy` is the right call** at 8 GB / 2 cores, and the plan is honest about it (§9 risk,
limitation 7). C2 + C6 do cover the two failure modes that matter most here — a broken label join and a broken
sample→`Class` mapping. But C6 is weaker than it looks: in these datasets the tumour epithelium is partly labelled
with CMS1–4 `Cell_subtype` values that **only occur in tumour samples**, so "terminal colonocyte markers lower in the
tumour epithelial pseudobulk" is in part guaranteed by the annotation rather than by the data, and C6 therefore
cannot detect a within-sample label corruption that preserves the Class mapping.
A substitute for the dropped control that **is** feasible at this memory budget, because it needs no per-cell
inference: a **pseudobulk chromosome-arm expression profile** — mean log-normalised expression per chromosome arm for
each (sample × compartment) pseudobulk, with the pooled normal-mucosa epithelial pseudobulk as reference. Expected:
tumour epithelial pseudobulks show arm-level deviations (in CRC most commonly gains of 7p/8q/13q/20q and losses of
8p/17p/18q — **domain knowledge (unverified)**,
`[CITATION NEEDED: CRC arm-level copy-number landscape — TCGA Network 2012, Nature, doi:10.1038/nature11252]`),
while immune and stromal pseudobulks from the same samples are flat. This is a handful of groupby operations on
tables the plan already builds in task 5 of §11.
**Exact change to the plan text (§7.0):** add a row
"**C7** | Pseudobulk arm-level expression deviation | Tumour `Epithelial cells` pseudobulks deviate from the pooled
normal-mucosa epithelial reference on more arms than `Myeloids`/`T cells`/`Stromal cells` pseudobulks from the same
samples do | Does not stop; a failure is reported as 'no transcriptomic evidence of aneuploidy in the labelled tumour
epithelium' and caveats every epithelial statement",
and in the dropped-control note replace "C2 + C6 replace it as the label/condition sanity check" with "C2 + C6 + C7
replace it; C7 is a pseudobulk, not a per-cell, surrogate and detects only arm-scale signal."

**B4 — no control on the patient pairing itself. SHOULD FIX.**
Location: §7.0, C1 checks that each `Sample` maps to one `Patient` × `Class`, but nothing checks that the two samples
called a matched pair really come from the same person.
Concern: the entire primary analysis is paired. A mis-pairing of two samples would not be caught by C1 (the join is
internally consistent), by C2 (markers fine) or by C6 (direction still right on average). Sex-chromosome expression
is a free internal consistency check even though sex is not in the metadata: within a declared pair, *XIST* and
*RPS4Y1*/*DDX3Y* status must agree.
**Exact change to the plan text (§7.0):** add a row "**C8** | Pair identity | Within each declared matched pair,
*XIST* and *RPS4Y1*/*DDX3Y* pseudobulk status (expressed / not expressed) agrees between the two samples |
Discordant pair → **STOP** and re-derive the pairing before any paired test." Report as a column of Fig. 1.
(Note: this uses no clinical sex variable and reveals nothing beyond what the public matrices already contain.)

**B5 — C2's "top 2 of compartments" is lenient for the B/plasma-vs-T distinction. NOTE.** For `Myeloids`, `T cells`
and `Stromal cells` — the three compartments that gate Aims 1–3 — "ranks first or in the top 2" is adequate. I would
expect first place, not top 2, for *CD3D* in `T cells` and *LYZ* in `Myeloids`; a top-2 result there is itself worth
a sentence in the results.

#### C. Reproduction targets as operationalised (§7.2)

**C1 — within-compartment denominators match the biological claims. NOTE (endorsed).**
`Myofibroblasts`/`Stromal cells`, `SPP1+`/`Myeloids`, `Regulatory T cells`/`T cells` are the right denominators for
R1, R4, R7 and are the denominators the comparator literature uses (`qi2022fap` reports SPP1+ as a percentage of
myeloid cells). Confining "overall fraction of all cells" to a descriptive annex is correct given dissociation-yield
bias (domain brief artefact 8).

**C2 — the `Unknown` Cell_subtype (2,181 cells in SMC) is not mentioned anywhere in the plan. MUST FIX.**
Location: §5.1 caveats, §7.2 denominators — no handling rule exists.
Concern: 2,181 cells is ~3.4% of the discovery cohort, and these cells carry a `Cell_type` but no usable
`Cell_subtype`. Whether they sit **inside or outside** the denominator changes every R1/R4/R7 fraction, and — this is
the biological point — `Unknown` is very unlikely to be distributed at random: low-UMI, ambient-dominated and
doublet-like cells concentrate there, and tumour samples generate more of them. If `Unknown` cells are kept in the
parent-compartment denominator, a tumour-vs-normal difference in annotation failure rate translates directly into a
spurious shift in every within-compartment fraction, in the **same direction for all three targets** — which is also
the exact artefact that would manufacture the Aim-3a three-way correlation.
**Exact change to the plan text (§7.2, "Inclusion" row of the composition table):** add
"`Cell_subtype == 'Unknown'` cells are **excluded from the numerator and from the parent-compartment denominator**
for all composition targets; the per-sample count and percentage of `Unknown` cells within each parent compartment is
reported as a column of the scorecard, and a pre-specified sensitivity analysis retains them in the denominator. If
the `Unknown` percentage differs between tumour and normal by more than 5 percentage points within a parent
compartment, every composition target in that compartment carries an annotation-completeness flag."
Add the same exclusion rule for the KUL3 generic `Epithelial cells` (2,812) and `Unspecified Plasma` labels where
they fall inside a parent compartment used as a denominator.

**C3 — pooling `SPP1+A` and `SPP1+B` in KUL3 is defensible, and the plan handles it correctly. NOTE.**
It is the only definition comparable with the SMC `SPP1+` label; splitting would test a distinction that does not
exist in the discovery cohort (domain brief artefact 7, myeloid table). Keeping each alone as a pre-specified
sensitivity row is the right safeguard, and the brief's open question 4 — whether A and B differ by anything other
than depth and ambient content — is answered descriptively by those two rows. One addition I would make, at NOTE
level: report **median UMI per cell and `AMBIENT_EPI` score for `SPP1+A` and `SPP1+B` separately**, because if A
(103 cells) is simply the low-depth tail of B, pooling is not merely defensible but required.

**C4 — narrowing R2's comparator to `Stromal 1/2/3` is sensible and well justified. NOTE (endorsed).** See A8. The
residual caveat is that the domain brief cannot map `Stromal 1/2/3` onto a consensus fibroblast taxonomy, so R2 tests
"myofibroblast vs generic fibroblast", which is what R2 claims. The analyst should record the top markers of each of
`Stromal 1/2/3` as a descriptive output (§11 could ask for this explicitly) — otherwise the comparator stays a black
box and the Aim-3d re-clustering has nothing to match against.

**C5 — R9's checkpoint statement is tested in the wrong population. SHOULD FIX.**
Location: §7.2 R9 — `TCELL_CHECKPOINT` (*CTLA4*, *TIGIT*, *PDCD1*) in **all** `T cells`, tumour vs normal, with a
Treg-removed version as the verdict-bearing analysis.
Concern: the established biology (domain brief positive control 7) is exhaustion **in CD8+ T cells**
[`zhang2018tcell`]. Pooling CD4, CD8, Th17, Tfh, γδ and NK dilutes the CD8 effect with populations whose checkpoint
expression moves for other reasons, and the Treg-removed version still contains activated CD4 and Tfh, which express
*CTLA4* and *PDCD1*. The author labels make a CD8-restricted version essentially free.
**Exact change to the plan text (§7.2, R9 "Groups and design"):** "All `T cells` per sample (as now); **and the same
restricted to `CD8+ T cells`**; and the all-T version with `Regulatory T cells` removed. The verdict is taken from
the **`CD8+ T cells`** version, with the two all-T versions reported beside it." If the team prefers not to change the
verdict-bearing analysis after the statistician has reviewed the family, adding the CD8-restricted row as a
pre-specified annex is an acceptable second-best.

**C6 — the `FAP` gate on R11 is sensible and should be slightly strengthened. SHOULD FIX.**
Location: §7.2, "Gate for R11".
Assessment: requiring *FAP* pseudobulk in `Myofibroblasts` to exceed the pooled `Stromal 1/2/3` comparator before R11
is read as a test of `qi2022fap` is exactly right, and the fallback wording ("not testable as a test of `qi2022fap`")
is the honest one. `qi2022fap`'s own warning — that its *MFAP5+* myofibroblast subset was **higher in adjacent normal
tissue** — is correctly carried into H0 and into R1's two-sided framing, and this is the plan's best piece of
contrary-evidence handling.
Strengthening: *FAP* is sparsely captured in 3' data, so a single-gene gate can fail for technical reasons.
**Exact change:** "before R11 is interpreted, *FAP* pseudobulk expression in `Myofibroblasts` must exceed that in the
pooled `Stromal 1/2/3` comparator; if *FAP* is detected in fewer than half the myofibroblast pseudobulks, the gate is
evaluated on the `CAF_ACTIVATION` set score instead and this substitution is recorded in §12."

**C7 — R6's reclassification is correct. NOTE.** `Anti-inflammatory` is absent from SMC, so a "failure" there is an
annotation fact; moving R6 to the exploratory family and testing it in KUL3 only is the right handling, and the plan
is right to add that this must not count against the paper. I endorse the brief's position that **M1/M2 language is
avoided** — "pro-/anti-inflammatory" is a label, not a polarity, and the Discussion must not read it as one.

#### D. Frozen ligand–receptor list (§7.1 `LR_FROZEN`, used in Aim 3c)

All eleven pairs are real, documented ligand–receptor relationships with correct gene symbols. The problems are
**sender/receiver assignment** and **receptor-complex handling**, not the pairs themselves.

| Pair | Real interaction? | Plausible sender → receiver among the three populations | Already published for CRC (→ confirmation) | Flag |
|---|---|---|---|---|
| SPP1–CD44 | Yes | `SPP1+` → Myofibroblast / Treg (both express *CD44*) | Yes [`qi2022fap`; `bill2023cxcl9spp1`] | *SPP1* is the plan's own named ambient risk |
| SPP1–ITGAV | Yes (RGD) | `SPP1+` → Myofibroblast | Yes [`qi2022fap`] | **single chain of a heterodimer — D1** |
| SPP1–ITGB1 | Yes (as α5β1 / αvβ1) | `SPP1+` → Myofibroblast | Yes | **ITGB1 is near-ubiquitous — D1, highest false-positive risk in the list** |
| SPP1–ITGB5 | Yes (αvβ5) | `SPP1+` → Myofibroblast | Yes | single chain — D1 |
| CCL17–CCR4 | Yes | **Not plausible from any of the three** — see D2 | Treg recruitment by DC is published generally | **D2** |
| CCL22–CCR4 | Yes | **Not plausible from `Myofibroblasts`; weak from `SPP1+`** — see D2 | as above | **D2** |
| CXCL12–CXCR4 | Yes | Fibroblast → Treg / `SPP1+` | Yes, widely | **sender is probably `Stromal 1/2/3`, not `Myofibroblasts` — D3** |
| TGFB1–TGFBR1 | Yes | `SPP1+` → Myofibroblast / Treg | Yes [`qi2022fap`; `tauriello2018tgfb` (mouse)] | complex + activation-gated — D4 |
| TGFB1–TGFBR2 | Yes | as above | as above | complex + activation-gated — D4 |
| IL1B–IL1R1 | Yes | `SPP1+` → Myofibroblast | Yes [`qi2022fap`] | **dissociation-inducible ligand — D5** |
| RARRES2–CMKLR1 | Yes (chemerin) | Myofibroblast → `SPP1+` | Yes [`qi2022fap`] | proteolytic activation required; *RARRES2* also epithelial/ambient |

**D1 — integrin receptors are scored as single chains. MUST FIX.** Integrins signal only as αβ heterodimers;
*ITGB1* in particular is expressed by essentially every cell in the dataset, so "SPP1–ITGB1" will return a positive
co-occurrence score in every patient and every class, which the plan would then have to interpret. The canonical
osteopontin integrins are αvβ3, αvβ5 and α5β1 — note that **ITGB3, the αvβ3 partner, is absent from the list while
ITGB5 is present without a stated α partner**.
**Exact change to the plan text (§7.1):** replace the four SPP1 pairs with
```
LR_FROZEN (Aim 3c)    SPP1-CD44, SPP1-(ITGAV+ITGB5), SPP1-(ITGAV+ITGB3), SPP1-(ITGA5+ITGB1),
                      CCL17-CCR4, CCL22-CCR4, CXCL12-CXCR4, TGFB1-(TGFBR1+TGFBR2),
                      IL1B-IL1R1, RARRES2-CMKLR1
```
and add to §7.6 3c: "For receptors that are obligate complexes (integrin αβ pairs, TGFBR1+TGFBR2), the receiver score
is the **minimum** of the chains' log-normalised pseudobulk expression, and a pair is scored only where **both**
chains are detected; *ITGB1* is additionally flagged as near-ubiquitous and any *ITGB1* result is reported with the
fraction of all pseudobulks in which it is detected." This reduces the list from 11 to 10 pairs, which the plan should
note in §7.3 if the exploratory BH family counts pairs.

**D2 — CCL17/CCL22 have no plausible sender among the three populations. MUST FIX.**
*CCL17* and *CCL22* in human tumours are produced predominantly by **mature/migratory *LAMP3*+/*CCR7*+ dendritic
cells**, with much lower expression in macrophage states, and they are **not** fibroblast genes
(**domain knowledge (unverified)**,
`[CITATION NEEDED: cellular source of CCL17/CCL22 in human tumours — e.g. a LAMP3+ DC single-cell paper, and Cheng 2021 Cell PMID 33545035]`).
Aim 3c restricts senders to `Myofibroblasts`, `SPP1+` and `Regulatory T cells`. As written, the two CCR4 pairs will
return near-zero sender expression and be reported as "no support" — a **negative result that carries no information**
about the Treg-recruitment hypothesis the aim is pre-registering. Worse, the Lee taxonomy has only a single merged
`cDC` label (domain brief, myeloid table), so the real sender cannot be resolved here even in principle.
**Exact change to the plan text (§7.6, 3a→3c sender list):** "For the two CCR4 pairs only, the sender set is extended
to include `cDC` (`Cell_type == Myeloids`), because *CCL17*/*CCL22* in human tumours are produced mainly by mature
dendritic cells rather than by macrophages or fibroblasts; the single merged `cDC` label cannot resolve the mature DC
state, so a null result for these two pairs is reported as **uninformative about DC-mediated Treg recruitment**, not
as evidence against it." If the team prefers to keep the sender set closed, the alternative acceptable fix is to
**remove CCL17–CCR4 and CCL22–CCR4 from `LR_FROZEN`** and state in §7.6 why the DC→Treg route is not testable with
this taxonomy. Either is fine; leaving them in with macrophage/fibroblast senders and no caveat is not.

**D3 — CXCL12's sender is probably not the myofibroblast label. SHOULD FIX.** In colon, *CXCL12* is a feature of
specific fibroblast populations rather than of the contractile myofibroblast state (**domain knowledge (unverified)**,
same `[CITATION NEEDED]` as A3). Restricting the sender to `Myofibroblasts` risks a null for the pair most likely to
be a genuine fibroblast→Treg positioning route. Change: for CXCL12–CXCR4, add pooled `Stromal 1/2/3` as a second
sender and report both rows.

**D4 — TGFB1 transcript is the weakest possible proxy for TGF-β signalling, and a better orthogonal readout is free. SHOULD FIX.**
TGF-β1 is secreted latent and activated post-translationally (integrin αvβ6/αvβ8, thrombospondin), so *TGFB1* mRNA in
a sender says little, and *TGFB1* is myeloid/lymphoid-dominated in the first place. The plan already says this.
Addition: score a **TGF-β response signature in the receiver** (*SERPINE1*, *TGFBI*, *COMP*, *THBS1*, *SMAD7*,
*SKIL* — **unverified** as a set; `[CITATION NEEDED: a validated TGF-β response signature usable in human fibroblasts]`),
which is a downstream readout rather than a ligand-transcript proxy, and is the one place in Aim 3c where the data
could in principle distinguish "ligand present" from "pathway engaged". Pre-specify it as a frozen annex set
`TGFB_RESPONSE` in §7.1 if it is added at all.

**D5 — the IL1B ligand is dissociation-inducible, which couples 3c to C4. SHOULD FIX.** *IL1B* and *CXCL8* rise with
warm digestion (domain brief artefact 1), and tumour tissue is digested harder. A tumour-high IL1B–IL1R1 score is
therefore a predicted consequence of the technical confounder, independent of biology.
**Exact change (§7.6, 3c "Alternatives"):** append "and, for IL1B–IL1R1 specifically, dissociation-induced *IL1B*: this
pair's result is read only together with the compartment-wise C4 myeloid stress score, and is reported as
inconclusive if C4 fails in `Myeloids`."

#### E. Exploratory analyses — most likely non-biological explanation of a positive result (§7.6)

The plan's own alternative-explanation lists are good. The following are what I would add; the plan's **wording stays
at hypothesis level throughout** (§7.6 preamble, the "mechanism established: NO" ledger column, and §9 risk 10), and
I found **no sentence in the plan that states a mechanism**. That part needs no change.

| Analysis | Most likely non-biological explanation of a positive result | Covered by the plan? |
|---|---|---|
| **3a** three-way patient-level association | **Annotation-failure rate per sample** (the `Unknown` fraction of C2 above) and per-sample **doublet rate**: both vary with tissue quality and both would move all three within-compartment fractions in the same direction, exactly mimicking the hypothesis. Secondarily, tumour purity, and ambient load. | Partly — the plan adjusts for log(total) and log(parent) cells, which does **not** capture annotation-failure or doublet rate. **Add the per-compartment `Unknown` percentage as a fourth adjustment covariate** and report ρ before and after. |
| **3b** normal → border → core trend | "Border" is a **sampling category**, not a pathologist-defined invasive front (domain brief artefact 5); a monotone ordering can be produced simply by how much tumour tissue each border piece happened to contain, which is also readable from the epithelial / `COLONOCYTE_TERMINAL` content of that sample. | Partly. **Add:** report each border sample's malignant-epithelial share and `COLONOCYTE_TERMINAL` score alongside the three fractions, so a reader can see whether "border" behaves as a dose of tumour content rather than as a distinct zone. With n = 6 and this confound, 3b is at best descriptive — which the plan already says. |
| **3c** LR co-occurrence | **Ambient RNA** (named), plus the **product/minimum score's dependence on pseudobulk depth**: both factors rise with cell number in the group, so a pair can "increase in tumour" purely because tumour pseudobulks are built from more cells. | Not covered. **Add:** score is reported against the number of cells in each contributing pseudobulk, and a permutation null is built by shuffling the sender/receiver population labels within sample. |
| **3d** stromal re-clustering | Any disagreement with the author labels is at least as likely to come from **parameter choice (resolution, HVGs, cell-cycle and stress genes in the HVG set)** as from the labels being wrong; with ~5,900 cells the myofibroblast/pericyte boundary is exactly where resolution choice bites (A8). | Partly. **Add:** exclude `DISSOC_STRESS`, cell-cycle genes and *IG*/*TR* families from HVG selection for 3d, and report the result at ≥ 2 resolutions. |

**E1 — one framing point on novelty. NOTE.** The plan is right that `qi2022fap` re-used these same two accessions, so
R4, R11 and most of 3c are **confirmation by construction** and must be written as such — the brief says this and the
plan repeats it. The only place novelty can live is the patient-level quantitative structure in 3a. I would make one
wording tightening in §7.6 3a: "untested in what we retrieved" should also be qualified by the fact that
`pelka2021hubs` performed programme co-variation across 62 patients in CRC, which is a more powerful version of the
same question with a different annotation; 3a is therefore "not tested **in these cohorts with these labels**", a
narrower claim than the plan currently implies.

#### F. Biologically important omissions (§ general)

**F1 — no positive control outside the three target compartments. SHOULD FIX.** Every gating control except C6 is
computed inside Stromal / Myeloid / T cells — the compartments the hypotheses are about. Two controls from the domain
brief that are cheap, independent and in *other* compartments were not carried into the plan: **tip-like EC fraction
of endothelial cells up in tumour** (brief control 8) and **IgG+/IgA+ plasma-cell ratio up in tumour** (brief control
9). Both use labels present in both cohorts, both need only the composition machinery the plan already builds, and a
failure of both alongside passing C2/C6 would point at something the current control set cannot see.
**Exact addition (§7.0 or as two descriptive rows of §7.2):** "**Descriptive positive controls (not gating):** tip-like
EC as a fraction of endothelial subtypes, and IgG+ Plasma / (IgG+ Plasma + IgA+ Plasma), per sample, tumour vs matched
normal, reported in Fig. 2 with the same paired estimand but **no verdict and no entry in any multiplicity family**.
The IgG/IgA ratio is read together with the `AMBIENT_IG` score (domain brief, positive control 9)."

**F2 — epithelial content per sample is not a reported covariate, although it drives every denominator. SHOULD FIX.**
Tumour purity / epithelial share determines how many stromal, myeloid and T cells are recovered, and the plan's own
Aim-3a text names it as a concern but then addresses it only through log(total cells). The malignant-epithelial share
of each sample is a one-line computation from the annotation table.
**Exact addition (§11, task 3 of `data-engineer`):** add `frac_epithelial` and `frac_cells_with_CMS_subtype` to
`data/processed/sample_sheet.tsv`, and report them as columns of Fig. 1 and as a candidate adjustment in 3a.

**F3 — "normal mucosa" provenance is unresolved and bounds the whole comparison. NOTE (for the PI).** How far from
the tumour the normal sample was taken, and whether it was endoscopic or surgical, is not in the metadata and
materially changes what "normal" means — field-effect mucosa adjacent to a tumour is not healthy colon. The plan
lists unmeasured clinical confounders (limitation 4) but does not name this one. I would add it to limitation 4
explicitly: "and the anatomical distance and sampling route of the 'normal mucosa' samples, which is not recorded in
either series".

**F4 — no pre-specified implausibility list in the plan. SHOULD FIX.** The domain brief has a list of observations
that should be treated as artefact first (SPP1+ higher in normal; CAF genes higher in normal fibroblasts; Tregs with
uniformly zero *FOXP3*/*IL2RA*/*CTLA4*/*TNFRSF4*; myofibroblasts with broad *PTPRC*; CMS-labelled cells in normal
samples; effects that vanish when one patient is dropped; near-perfect negative correlations between fractions). None
of it is referenced in the plan, so the rule "if we see X, we check Y before believing it" is not pre-committed and
will be decided after the results are seen.
**Exact addition (§9, as risk 11):** "| 11 | An observation on the domain brief's implausibility list appears
(`docs/domain-brief.md`, 'Observations that would be biologically implausible') | Not a stop | The named artefact
check for that observation is run and reported **before** the result is interpreted; the result is reported with the
artefact check beside it, whichever way the check comes out |".

**F5 — leave-one-patient-out is pre-specified for Aim 3 but not for Aim 1. SHOULD FIX.** The brief flags
"a tumour-vs-normal effect that disappears when any single patient is dropped" as implausible; at n = 10 this is a
real risk for R1, R4 and R7, and the exact signed-rank test is itself sensitive to one pair. Add leave-one-patient-out
recomputation of the primary estimand (range over the 10 refits) as a reported column of the scorecard for R1, R4 and
R7 — not as a verdict rule, just as a reported number.

---

### Interpretations (each labelled hypothesis, with supporting keys and a test that could falsify it)

No data have been analysed, so these are the interpretations the plan should be prepared to make or reject. Each is a
**hypothesis**, none is a mechanism, and each is pre-committed here so that it cannot be reverse-engineered from the
results.

**H-A (hypothesis).** The myofibroblast / SPP1+ macrophage / Treg triad co-varies across patients because the three
populations occupy one physical niche, so patients with more of one have more of all three
[`qi2022fap`; `pelka2021hubs`; `lee2020lineage`].
*Falsifying observation:* the partial Spearman coefficients in 3a collapse towards zero once per-sample annotation
quality (`Unknown` fraction), doublet rate and epithelial share are adjusted for; or any ρ flips sign on
leave-one-patient-out.
*Test that would settle it:* spatial transcriptomics or multiplex IHC scoring triads per field — i.e. wet-lab or
archival-tissue work, and a decision for the PI and a pathologist, not for this project.

**H-B (hypothesis).** The association, if present, is driven by the fibroblast→macrophage direction (TGF-β, IL-1,
chemerin) with the Treg component downstream, rather than by a Treg-initiated route [`qi2022fap`; `tauriello2018tgfb`
(mouse)].
*Falsifying observation:* these data cannot falsify it — dissociated transcriptomes carry no direction. This is
recorded here precisely so that the Discussion does not present 3c as directional evidence.
*Test that would settle it:* co-culture with SPP1 or TGF-β blockade, or conditional perturbation in a mouse model.

**H-C (hypothesis).** `SPP1+A` and `SPP1+B` in KUL3 differ mainly in library depth and ambient content rather than in
state (domain brief open question 4).
*Falsifying observation:* A and B differ in `SPP1_TAM_CORE` genes after matching on UMI depth and `AMBIENT_EPI`.
*Test:* already in the plan as the two sensitivity rows plus the depth/ambient columns requested in C3 above.

**H-D (hypothesis).** Any tumour-high result in the checkpoint target (R9) is partly a composition effect of the Treg
and exhausted-CD8 fractions rather than a per-cell state shift [`zhang2018tcell`].
*Falsifying observation:* the CD8-restricted, Treg-excluded version of R9 retains the effect.
*Test:* the C5 change above makes this testable within the plan.

---

### Questions for the PI / collaborators

1. **(Clinical)** Is a colorectal pathologist available to say what "tumour border" means in the KUL3 sampling
   protocol? Aim 3b's entire interpretation depends on whether border is a zone or a mixture, and this is not a
   question the data can answer.
2. **(Clinical)** How was "normal mucosa" taken relative to the tumour in each cohort (distance, endoscopic vs
   surgical)? See F3. If this is unknowable from the publications, it must be named as a limitation rather than left
   implicit.
3. **(Decision)** For §12, I support the recommended defaults D1–D7 on biological grounds, with one reservation on
   **D2**: a 20-cell myeloid denominator means R4's normal-side fraction can be 0/20, and `SPP1+` is genuinely rare
   in normal mucosa (`qi2022fap` reports ~0.68% of myeloid cells). The continuity correction handles the arithmetic,
   but the biological reading of "0 of 23 myeloid cells" is close to "we did not look", and the 50-cell sensitivity
   will drop most normal samples. My recommendation is to accept the default **and** to pre-commit that R4's SMC
   verdict is reported with the per-sample normal myeloid counts printed in the figure, not only in the table.
4. **(Decision)** D5's |Δ_logit| = 0.5 is a statistical judgement; biologically I note only that for R4 the expected
   effect is several logit units, so the threshold matters mainly for R1 and R7.
5. **(Scope)** Does the PI want the two descriptive positive controls in F1? They cost almost nothing and they are the
   only check in the plan that is independent of the three target compartments.

---

### Citations still needed (for `literature-scout`)

The plan's own two are already flagged (`van den Brink 2017` dissociation genes; `Young & Behjati 2020` ambient RNA).
In addition, this review relies on four statements that are domain knowledge and are not supported by any key
currently in `refs/references.bib`:

- `[CITATION NEEDED: cellular source of ADAMDEC1 and CXCL12 in human colon mesenchyme / myeloid cells — Smillie 2019, Cell, PMID 31348891; Kinchen 2018, Cell, PMID 30270042]` (concerns A3, D3)
- `[CITATION NEEDED: cellular source of CCL17 / CCL22 in human tumours (LAMP3+/CCR7+ mature DC) — Cheng 2021, Cell, PMID 33545035]` (concern D2)
- `[CITATION NEEDED: arm-level copy-number landscape of CRC — TCGA Network 2012, Nature, doi:10.1038/nature11252]` (concern B3)
- `[CITATION NEEDED: a validated TGF-β response signature applicable to human fibroblasts]` (concern D4)
- `[CITATION NEEDED: Treg functional heterogeneity and prognosis in CRC — Saito 2016, Nature Medicine, doi:10.1038/nm.4086]` (cited in the domain brief, still absent from the `.bib`; needed before any Treg-function wording)

Until these resolve, the statements they support are labelled **domain knowledge (unverified)** in this review and
must not be cited in the plan, results or report.

---

### Summary table of classifications

| Class | Items |
|---|---|
| **Must fix before G1** | A1 (`CAF_ACTIVATION` composition), A2 (`SPP1_TAM` split), B1 (C4 pass rule), B2 (C4 computed within compartment), C2 (`Unknown` Cell_subtype handling), D1 (integrin heterodimers), D2 (CCL17/CCL22 sender) |
| **Should fix** | A3, A4, A8, B3, B4, C5, C6, D3, D4, D5, E (four added alternative explanations), F1, F2, F4, F5 |
| **Note** | A5, A6, A7, B5, C1, C3, C4, C7, E1, F3 |

---

## 2026-12-19 — Results review — Aims 1–2

**Verdict: PLAUSIBLE WITH CAVEATS.** The pattern as a whole is the pattern colorectal-cancer single-cell biology
predicts: a near-complete turnover of the fibroblast programme from lamina propria (*ADAMDEC1*, *PI16*, *CXCL14*,
*CCL8*) to activated CAF (*FAP*, *CTHRC1*, *INHBA*, *MMP11*, *POSTN*, *COL10A1*, *COMP*, *THBS2*), a *SPP1*/*TREM2*/
*APOC1*/*APOE* lipid-associated TAM programme appearing in tumour myeloid cells, a Treg expansion, and a textbook CD8
checkpoint/exhaustion programme (*CTLA4*, *HAVCR2*, *PDCD1*, *LAYN*, *ENTPD1*, *LAG3*, *CXCL13*). Nothing on the
domain brief's implausibility list is reproduced in a direction that suggests a broken pipeline or a swapped `Class`
column. The caveats are about **magnitude and about what the author labels mean**, not about direction: three of the
headline numbers (R1 logit 5.07, R5b log2FC 10.1, the IgG/IgA ratio 7.26) are at or near arithmetic floors/ceilings
created by labels that are effectively absent from one arm, and one descriptive positive control (tip-like EC) came
out in the **opposite** direction to the brief's prediction.

Scope: `results/summary/aim-1.md`, `aim-2.md`, `docs/stats-audit/c6-stop-assessment.md`, and the Aim-1/2 tables named
below. `results/tables/aim3_*` was **not** read (Aim 3 is reviewed later). Every number quoted here is copied from a
table; none is recomputed.

> **Status of everything below.** The study's pre-registered result is **`not issued (C6 STOP)`**. Every target
> number discussed in this section belongs to the **post-data deviation analysis under plan amendment 3** (rule ids
> suffixed `-A3`). No sentence in this review may be re-used in a way that calls any of it a pre-registered
> reproduction, and the reproduction targets themselves are abstract-level readings of `lee2020lineage` (the full
> text was never obtained), so a "reproduced" label is a statement about our reading of the paper as much as about
> the data.

---

### Positive controls (expected → observed, with table reference)

Rows 1–11 are the domain brief's controls; the right-hand column is my biological reading, not a verdict.

| # | Expected | Observed (table) | Biologically sensible? |
|---|---|---|---|
| 1 | Terminal colonocyte markers down in tumour epithelium | 8/8 usable pairs down, per-pair 6–7 of 7 genes down, tumour at a floor (*CA1*, *GUCA2B*, *AQP8* near-absent) (`c6_colonocyte_SMC.tsv`; `c6-stop-assessment.md` §1) | **Yes — recovered, strongly.** This is the single most reliable fact in CRC transcriptomics [`guinney2015cms`]. The control failed only its usability clause |
| 2 | CNV burden confined to tumour epithelium | Replaced by C7 pseudobulk arm-level deviation: pattern as expected in 17 of 22 evaluable tumours (`c7_summary_SMC.tsv`, `c7_arm_deviation_SMC.tsv`); normal-mucosa epithelial arms sit at \|median log2 ratio\| ≈ 0.01–0.11, below the 0.2 threshold | **Yes, within what a pseudobulk surrogate can show.** Flat normal epithelium and flat immune/stromal arms are what a working label join looks like. It is arm-scale expression, not aneuploidy; it cannot speak to focal events or to individual cells |
| 3 | CAF activation genes up in tumour fibroblasts | All five `CAF_ACTIVATION` genes up: *INHBA* +5.94, *CTHRC1* +4.35, *MMP11* +3.85, *FAP* +3.07, *POSTN* +1.79 log2FC; annex *COL10A1* +5.81, *COMP* +4.26, *COL1A1* +2.91, *THBS2* +2.59 (`aim1_expression_per_gene.tsv`, R3) | **Yes — recovered, and in the right rank order.** The tumour-restricted genes (*INHBA*, *CTHRC1*, *MMP11*) move far more than the pan-fibroblast collagens, which is exactly what distinguishes activation from fibroblast mass; the A1 gene-set fix did its job [`qi2022fap`; `calon2015stroma`; `isella2015stroma`] |
| 4 | Normal lamina propria fibroblast programme down | `NORMAL_FIBRO` annex: *ADAMDEC1* −7.11, *PI16* −6.84, *CCL8* −4.14, *APOE* −3.28, *CXCL14* −2.33; *CCL11* −0.17 (ns) (same table) | **Yes — recovered.** A reciprocal loss of the normal programme is the other half of control 3 and makes the R3 result much harder to explain as ambient collagen |
| 5 | *SPP1*+/*TREM2*+ TAM state up in tumour | Fraction (R4): HL +0.42 logit, CI −0.23 to 1.37, 5/8 pairs concordant → inconclusive. Expression (R5b): *SPP1* +10.1, *TREM2* +2.83, *APOE* +2.76, *APOC1* +2.67, *FN1* +4.41, *MMP9* +1.59, *C1QA/B/C* flat | **Direction yes, by the expression route; the fraction route is broken by label noise in normal mucosa** — see concern **B2**, which I think is the most important finding of this review |
| 6 | Treg fraction of T cells up in tumour | R7 HL +2.47 logit, 10/10 pairs concordant, every normal sample 1.6–4.2 % and every tumour 4.4–81 % of T cells (`aim1_composition_per_patient.tsv`) | **Yes — recovered.** Unanimity across 10 patients with a 1.4–4.8 logit spread is consistent, not implausibly tight [`zhang2018tcell`] |
| 7 | CD8 exhaustion programme up in tumour CD8 | *CTLA4* +3.27, *PDCD1* +1.21, *TIGIT* +0.50; annex *HAVCR2* +4.00, *LAYN* +1.75, *ENTPD1* +1.38, *LAG3* +0.84, *CXCL13* +9.31 (R9, cd8_t_cells) | **Yes — recovered, and the internal rank order is right**: *HAVCR2*/*CTLA4*/*CXCL13* ≫ *TIGIT*, which is the published ordering for tumour-reactive CD8 in CRC [`zhang2018tcell`] |
| 8 | Tip-like EC fraction of EC up in tumour | **Opposite:** HL −1.40 logit, 6/6 usable pairs lower in tumour; tip-like is 58–92 % of EC in *normal* mucosa and 19–55 % in tumour (`descriptive_positive_controls_SMC.tsv`) | **No — and I do not think this is a pipeline error.** See concern **A1**: the author label almost certainly is not the *ESM1*+ angiogenic tip state |
| 9 | IgG/IgA plasma ratio up in tumour | HL +7.26 logit, 7/7 pairs up; 6 of 10 tumours have **zero** IgA+ plasma cells, normals are 0.2–15 % IgG | **Direction yes, magnitude uninterpretable** — at a ceiling. See concern **B4** |
| 10 | Dissociation programme should not differ | C4 flags Epithelial (HL −0.62), Stromal (−1.04, 9/9 one sign), T cells (−0.48), ALL (−0.64); Myeloids not flagged (+0.36, 5/9) (`c4_summary_SMC.tsv`) | **Flagged, but the direction is the reassuring one** — see concern **A3** |
| 11 | Every population in ≥ 2 patients per class | C5 passes for all target populations; `Anti-inflammatory` absent from SMC as pre-declared | Yes; the `Anti-inflammatory` absence is an annotation fact, not biology |

**C2 (the three 10-fold-clause passes).** T-cell *MS4A1* 0.024 vs 0.727 CP10K in B cells (30×), myeloid *CD3D* 0.21
vs 12.8 (61×), myeloid *EPCAM* 0.31 vs 13.9 (44×) (`c2_marker_sanity_SMC.tsv`). My reading: **this is an ordinary,
well-behaved ambient load, not a doublet problem.** A doublet-driven pass would show the foreign marker at a few per
cent of the source compartment's level, not at 1.6–2.3 %; and it would be accompanied by the rest of the foreign
lineage's programme, whereas *CD3D* in myeloid cells is not accompanied by a *TRAC*/*IL7R* block large enough to
change its compartment rank. The honest statement is "every compartment carries a measurable, low ambient load of the
other lineages' markers, 30–60× below the source compartment", and the one consequence that matters downstream is
that **myeloid libraries demonstrably contain epithelial transcripts** — which is precisely the artefact channel for
*SPP1* (concern **B1**).

**C3 ambient annex.** `Myofibroblasts` fails in 1 of 8 evaluable samples (SMC20-T), `SPP1+` and `Regulatory T cells`
pass in 21 and 26 (`c3_summary_SMC.tsv`). The failing comparison is weak for the reason the statistician flagged: in
most samples the only qualifying sibling is `Pericytes` (SMC07-T) or endothelium (`c3_ambient_annex_SMC.tsv`),
and **pericytes share *ACTA2*/*TAGLN*/*MYL9* with myofibroblasts by construction** (domain brief, stromal table), so
a "support score below the sibling median" against a pericyte sibling carries almost no information about whether the
myofibroblast label is ambient-dominated. I would report C3-Myofibroblasts as *inconclusive for lack of a valid
comparator* rather than as a failure, and say so in the text; as it stands a reader will read "C3 failed" as evidence
against the myofibroblast label when the comparator was its closest biological neighbour. (This is a wording request,
not a rule change — the frozen consequence stands.)

**C7 and the two descriptive positive controls** are covered in rows 2, 8 and 9 above. Control 8 coming out backwards
while controls 1–7 come out forwards is, in my judgement, the clearest single piece of evidence in the whole run that
the author labels are *states defined in these data*, not portable cell-type definitions.

---

### Biological concerns (numbered; location → concern → why → how to check)

#### A. What the labels mean (the dominant issue)

**A1 — `Tip-like ECs` is almost certainly not the angiogenic tip state, and the descriptive control should be read as
a label finding, not a biological one. MAJOR.**
Location: `descriptive_positive_controls_SMC.tsv`, rows `tip_like_ec_fraction`; brief positive control 8.
Observation: tip-like cells are the **majority** of endothelium in normal mucosa (SMC03-N 13/13, SMC05-N 96/104,
SMC10-N 85/101) and a minority in tumour. Why this is a label fact: genuine *ESM1*+/*APLN*+/*ANGPT2*+ tip cells are a
small, sprouting-front population; they cannot be 90 % of the endothelium of histologically normal colonic mucosa,
whose vasculature is dominated by *ACKR1*+/*PLVAP*+ postcapillary venules and capillaries (domain brief, stromal
table). The parsimonious reading is that the authors' `Tip-like ECs` label captures a general capillary/*PLVAP*+
state and their `Stalk-like ECs` label captures the venular one, so the fraction is a **capillary-vs-venular ratio**
and tumour EC are enriched for the venular/activated pole. A secondary contributor is the denominator: the control's
`N` is all endothelial subtypes, and tumour EC include proliferative and lymphatic cells.
How to check (cheap, descriptive, no rule change): print the pseudobulk CP10K of *ESM1*, *APLN*, *ANGPT2*, *NID2*,
*PGF* and of *ACKR1*, *SELE*, *PLVAP*, *VWF* for the `Tip-like ECs` and `Stalk-like ECs` pseudobulks of the SMC
tumours. If `Tip-like ECs` carries no *ESM1*/*APLN* signal, say so in one sentence and retire the brief's control 8
as untestable with this taxonomy. **Until that check exists, the final report must not present control 8 as a failed
biological expectation.**

**A2 — the `Myofibroblasts` label is effectively tumour-only, which caps what R1 can mean. CRITICAL for
interpretation (not for the numbers).**
Location: `aim1_composition_per_patient.tsv` (R1); `aim1_r11_fap_gate.tsv`; `aim1_annotation_sanity_per_sample.tsv`.
Observation: in the 10 matched normal samples the myofibroblast counts are 0, 0, 0, 0, 1, 1, 1, 1, 1, 4 against
25–730 stromal cells; in tumours they are 5–299 and in most tumours `Stromal 1/2/3` collapses to 1–13 cells
(SMC20-T: 299 myofibroblasts, 6 `Stromal 1/2/3`). R1's +5.07 logit is therefore an odds ratio near 160 and rests on
a population that is present in one arm and near-absent in the other.
Why it matters: normal human colonic mucosa **does** contain pericryptal *ACTA2*+ myofibroblasts (the crypt sheath);
their near-total absence from the normal samples is not credible as a tissue fact. Two non-exclusive explanations,
both annotation-side: (i) the label denotes the *activated CAF state* rather than the myofibroblast cell type, so
normal sheath cells live inside `Stromal 1/2/3`; (ii) **annotation circularity** — the labels were derived by
clustering tumour and normal cells together in these same data, so a cluster that arises only in tumour tissue will,
by construction, produce a near-perfect composition contrast. R1 is thus better described as "the stromal
compartment of tumour tissue is dominated by a cell state that is essentially absent from matched normal mucosa"
than as "myofibroblasts expand ~160-fold". `qi2022fap`'s warning is also live here: its *MFAP5*+ myofibroblast subset
was higher in adjacent normal, and `stromal_subtype_top_markers_SMC.tsv` shows `Stromal 3` is exactly an
*MGP*/*SFRP2*/**MFAP5**/*DPT*/*PI16*/*OGN* adventitial population — i.e. the Qi "normal-high" myofibroblast subset is
in this taxonomy a *Stromal* label, not a *Myofibroblast* one. The two papers are not in conflict; the labels are.
How to check: nothing new to compute — the numbers above are already in the tables. The requested action is a
reported sentence in the results text giving the per-arm myofibroblast cell counts beside the logit, and the §10
limitation that the label is condition-associated by construction. The Aim-3d re-clustering is the analysis that
could test (i) directly.

**A3 — C4's flags point the "safe" way, and that is itself informative. MINOR, but it should be stated.**
Location: `c4_summary_SMC.tsv`.
Observation: the stress score is **lower in tumour** in Epithelial (−0.62), Stromal (−1.04, 9/9 same sign), T cells
(−0.48) and ALL (−0.64); only Myeloids is positive and unflagged.
Is it plausible? Yes, and it argues against the confounder the brief feared. The brief's worry was that tumour tissue
needs harsher digestion and would therefore carry *more* immediate-early/heat-shock signal, manufacturing
tumour-high DE. The observed direction is the opposite, so the C4 flag cannot explain any tumour-high result; if
anything it biases R3/R9 *against* the reported direction. Two plausible readings, both benign: (i) a composition
effect inside each compartment — tumour stroma is dominated by the myofibroblast/CAF state and tumour T cells by
Tregs and exhausted CD8, and the immediate-early programme is highest in resident, quiescent cells, so the tumour
pseudobulk is diluted; (ii) normal mucosa, being thin and lamina-propria-rich, dissociates into a more stressed cell
population than a fibrotic tumour core. These cannot be separated here. The scored genes also overlap genuine biology
(*SOCS3*, *CCL2* appear among `Stromal 1` markers), so part of the stromal −1.04 is the loss of the
*ADAMDEC1*/*CCL8*/*SOCS3* lamina propria programme itself, not a handling difference. **What may not be said:** that
handling was equivalent between arms (the plan already forbids an equivalence claim). What should be said: the flag
fired in the direction that cannot generate the reported effects, and the stress-adjusted models leave every set rule
met — with the single exception of *POSTN*, which loses significance under adjustment (q 0.167) while *INHBA* and
*CTHRC1* get *larger*. That pattern is what one expects if the real signal is CAF activation and *POSTN* is the most
stress/stromal-mass-coupled member of the set.

#### B. The SPP1 story

**B1 — a *SPP1* log2FC of 10.1 in an all-myeloid pseudobulk is a floor artefact in its magnitude, though not in its
direction. MAJOR (magnitude only).**
Location: `aim1_expression_per_gene.tsv`, R5b; `c2_marker_sanity_SMC.tsv`.
A log2FC of 10 is a ~1,100-fold change, which no biologist should quote as an effect size for a secreted gene. Three
contributions, in what I judge to be descending order of size: (i) **a near-zero baseline** — in the matched normals
*SPP1* is 0 CP10K in the `SPP1+`-labelled pseudobulks of 7 of 10 samples (`aim1_annotation_sanity_per_sample.tsv`,
R5a rows), so the denominator of the ratio is set by the shrinkage prior, not by data; (ii) **composition inside the
pseudobulk** — the all-myeloid pseudobulk contains a tumour-only *SPP1*-high state, so the contrast mixes "more such
cells" with "more per cell" and the plan's own decomposition machinery was applied to R9 but not to R5b; (iii)
**ambient *SPP1* from malignant epithelium**, which C2 shows is a real channel (myeloid *EPCAM* at rank 2) and which
is specifically tumour-restricted because epithelial *SPP1* is a tumour feature.
What argues against (iii) being dominant, and this is the strongest evidence in the run: *TREM2* (+2.83) and *APOC1*
(+2.67) rise with *SPP1*, and **neither gene is expressed by colonic epithelium**, so they cannot be carried by
epithelial soup; meanwhile *C1QA/B/C* — pan-macrophage, and equally exposed to any myeloid-side ambient — are flat
(+0.18, +0.35, −0.02, all ns). An ambient-driven result would lift the whole macrophage programme, not a
lipid-associated subset of it. So: **the lipid-associated TAM programme is real; the number 10.1 is not an effect
size.** [`qi2022fap`; `bill2023cxcl9spp1`; `zhang2020myeloid`]
How to check: (a) apply the R9-style composition/within decomposition to *SPP1* in the myeloid compartment; (b)
report *SPP1* restricted to the `SPP1+` cells only, and separately in the non-`SPP1+` myeloid cells, per sample;
(c) report the per-sample `AMBIENT_EPI` score beside the *SPP1* log2FC, and the *SPP1*-to-*EPCAM* ratio in myeloid
versus epithelial pseudobulks — if *SPP1* were soup, the two ratios would track. All three are descriptive and change
no verdict.

**B2 — what reconciles R4 (inconclusive) with R5b (strongly up): the normal-side `SPP1+` cells do not express *SPP1*.
MAJOR — and this is the single most useful observation in this review.**
Location: `aim1_annotation_sanity_per_sample.tsv`, R5a normal rows; `aim1_composition_per_patient.tsv`, R4.
Observation: the normal samples do carry cells labelled `SPP1+` — 35 (SMC01-N), 28 (SMC04-N), 30 (SMC10-N), 19, 17,
10, 8, 7, 2, 0 — and in those pseudobulks *SPP1* log1p-CP10K is **0.00, 0.00, 0.34, 0.00, 0.00, 0.00, 0.49, 0.00,
0.00**. In the tumours the same label carries 1.85–4.96.
Interpretation: in normal mucosa the `SPP1+` label is a **misassignment** — resident *C1Q*/*APOE*-high tolerogenic
macrophages mapped onto the nearest tumour-derived cluster centroid. That single fact explains the whole R4/R5b
tension: R4's numerator in the normal arm is inflated by cells that have none of the defining transcript, which
shrinks the paired difference towards zero and lets 3 of 8 pairs (SMC01, SMC07, SMC09) go the *wrong* way, while
R5b — which asks about transcript, not label — sees the real contrast. Power is the secondary explanation (normal
myeloid denominators are 21–67 cells), not the primary one. The KUL3 side supports this: where myeloid recovery is
better, R4 is +4.09 (core) and +4.27 (border) logit, i.e. the large positive effect that SMC's label noise hides.
So **R4's "inconclusive" is an annotation-noise result, not evidence against tumour enrichment of SPP1+ TAM.**
How to check: a descriptive, clearly post-hoc re-tabulation of R4 restricted to `SPP1+`-labelled cells with ≥ 1
*SPP1* UMI, reported beside the primary row and never in place of it; plus the per-sample normal myeloid counts
printed in the figure, as the plan review already asked (plan-review question 3).

**B3 — R5a "label-unclear" is mostly an evaluability artefact, and its one genuine content is biologically
reasonable. MINOR.**
Location: `aim1_annotation_sanity_summary.tsv`.
R5a is 7 of 10 pairs supporting against a bar of 8 of 10, with only 9 evaluable tumour samples; in the two
non-supporting tumours (SMC01-T, SMC08-T) the sibling with higher *SPP1* is **`Pro-inflammatory`** in both cases.
That is not a label failure: *SPP1* is expressed across the tumour monocyte-to-macrophage continuum, and the
`Pro-inflammatory`/`SPP1+` boundary is a cut through a gradient, not a boundary between two identities (domain brief,
myeloid table). The `SPP1_TAM_CORE` support genes were elevated in every evaluable tumour sample. The honest sentence
is "the label is *SPP1*-highest in 7 of 9 evaluable tumour samples and carries *TREM2*/*APOE*/*APOC1* support in all
of them; in the remaining two the monocyte-like `Pro-inflammatory` label is higher, consistent with a continuum."

**B4 — the IgG/IgA ratio is at a ceiling and must be reported as direction only. MINOR.**
Location: `descriptive_positive_controls_SMC.tsv`. Six of ten tumour samples have an IgG fraction of exactly 1.000
(SMC02, 03, 06, 08, 10, and SMC02 at 18/18 cells), i.e. **zero IgA+ plasma cells**. Direction matches brief control
9 and is biologically expected — tumour tissue lacks the IgA-secreting lamina propria and the isotype shifts towards
IgG — but a ratio built on 11–139 plasma cells with a zero denominator produces a 7.26-logit "effect" that is
arithmetic, not biology. Zero IgA plasma cells in a colorectal tumour piece is itself not credible as a tissue
statement; entrapped normal mucosa alone should supply some. Report as "IgG+ plasma cells dominate the tumour plasma
compartment in every usable pair, with IgA+ plasma cells absent from six of them", with the `AMBIENT_IG` score beside
it, and no effect size.

#### C. Target-by-target plausibility (R1–R12)

| ID | Observed (SMC) | Direction plausible? | Magnitude plausible? | Artefacts that could produce the same result | Scepticism |
|---|---|---|---|---|---|
| **R1** | +5.07 logit, 9/9 concordant, KUL3 +3.70 core / +4.20 border | **Yes** — CAF/myofibroblast expansion is as close to established as CRC stroma gets [`qi2022fap`; `calon2015stroma`] | **No** — see A2; a label absent from one arm | annotation circularity (A2); stromal dissociation yield; compositional constraint (`Stromal 1/2/3` collapse is the mirror image); tumour-core vs normal-mucosa architecture | **High on magnitude, low on direction** |
| **R2** | 4 of 10 pairs; only **5** tumour samples evaluable; of those, 4 support | — (annotation sanity, not evidence about the paper) | — | **Evaluability, not contradiction**: the comparator `Stromal 1/2/3` has 2–7 cells in 5 of 10 tumours *because* R1 is large — the two targets are arithmetically coupled. Biologically, the rule is also unfair: `ECM_CORE` collagens are expressed as highly by `Stromal 2`/`Stromal 3` fibroblasts as by contractile myofibroblasts, and `Stromal 2` itself carries *MMP11*/*POSTN*/*TGFBI*/*MMP1* (`stromal_subtype_top_markers_SMC.tsv`) — i.e. the comparator is partly CAF-like. A contractile label failing to beat a collagen-rich comparator on collagen is expected biology | **"label-unclear" overstates the problem**; say "not evaluable in half the pairs" and give the comparator's markers |
| **R3** | set score +1.55; all 5 genes up; `NORMAL_FIBRO` reciprocally down | **Yes, strongly** | **Yes** — +1.8 to +5.9 log2FC on tumour-restricted CAF genes is the published range | ambient collagen (addressed: the non-collagen genes move most); fibroblast mass (addressed: reciprocal *ADAMDEC1*/*PI16* loss); dissociation stress (adjusted; *POSTN* only casualty); sampling of tumour core vs mucosa | **Low — the best-supported row in the run** |
| **R4** | +0.42 logit, CI crosses 0, 5/8 concordant | Direction unresolved **in SMC**; KUL3 +4.09/+4.27 | — | **B2: normal-side label misassignment**, then power (21–67 normal myeloid cells), then ambient | **Do not read as evidence against enrichment** |
| **R5a** | 7/10, bar 8/10 → label-unclear | — | — | See B3; evaluability + a genuine continuum with `Pro-inflammatory` | Low |
| **R5b** | *SPP1* +10.1 | **Yes** | **No — floor artefact** (B1) | ambient epithelial *SPP1*; composition-within-pseudobulk; zero baseline | **High on magnitude; the *TREM2*/*APOC1*-up, *C1Q*-flat pattern is what makes the direction credible** |
| **R6** | KUL3 only; `Anti-inflammatory` **down** −1.97 and `Pro-inflammatory` **down** −0.33 in tumour, n = 4 | The predicted direction (anti-inflammatory up) is **not** observed. I regard this as uninformative, not contradictory: the brief pre-declared the pro-/anti- dichotomy as not a trustworthy readout, the label does not exist in SMC, and both labels falling together is what a compositional denominator does when a third state (`SPP1+`) expands | — | compositional constraint (the `SPP1+` expansion mechanically depresses both); n = 4; label exists in one cohort only | Moderate; **must not be written as contradicting `lee2020lineage`**, and M1/M2 language stays out |
| **R7** | +2.47 logit, 10/10 | **Yes** [`zhang2018tcell`] | **Plausible** — normal 1.6–4.2 %, tumour 4.4–81 % of T cells; the top value (SMC06, 439/541) is extreme and that sample also has 43 % `Unknown` T cells | *FOXP3*-sparse activated CD4 inside the Treg label; T-cell recovery; the `Unknown` share differing by arm | **Low–moderate**; SMC06 deserves a leave-one-out note |
| **R8** | 6 of 6 `TREG_CANONICAL` genes up, *FOXP3* included | **Yes** — the A4 fix worked; this is a genuine Treg programme, not pure activation | Yes | — | Low |
| **R9** | CD8: *CTLA4* +3.27, *PDCD1* +1.21, *TIGIT* +0.50; annex *HAVCR2* +4.00, *CXCL13* +9.31 | **Yes — textbook** [`zhang2018tcell`; `pelka2021hubs`] | Mostly yes; *CXCL13* +9.3 is again a near-zero-baseline number | (i) **the CD8 label is a parent label containing the exhausted state**, so this is partly composition-within-CD8, which the decomposition shows for the all-T version (*CTLA4* 64 % composition, *TIGIT* 53 %, *PDCD1* 35 %) but was not run within CD8; (ii) *CXCL13* is shared with Tfh and with CD4 — in the CD8-restricted version that is less of a risk but ambient *CXCL13* in a *CXCL13*-rich tumour is not zero; (iii) dissociation-induced checkpoint expression (C4 direction argues against); (iv) *TIGIT* loses significance under stress adjustment | **Low on direction, moderate on "per-cell exhaustion"**: the data cannot separate "more exhausted CD8 cells" from "more exhaustion per CD8 cell", and the report must not claim the latter |
| **R10** | ρ 0.575, perm p 0.012, bootstrap CI 0.06–0.88, n = 19; KUL3 ρ −0.40 (n = 4) | Plausible as a niche co-variation [`pelka2021hubs`; `qi2022fap`] | — | shared per-sample yield, `Unknown` rate, doublet rate and tumour purity moving both fractions (plan review E/3a); the bootstrap CI nearly touches 0; KUL3 has the opposite sign at n = 4, which is uninformative but must be reported | **Moderate-high**; "inconclusive (underpowered by design)" is the right label and should stay |
| **R11** | ρ 0.317, p 0.181, CI −0.16 to 0.69; FAP gate passed 6/6 evaluable tumours (*FAP* higher in myofibroblasts in all 6) | Plausible, unresolved | — | as R10, plus the label-correspondence problem: the gate passed, but only 6 of 22 tumours had ≥ 20 cells in *both* stromal groups — i.e. the gate was evaluated in the minority of tumours that still have non-myofibroblast fibroblasts, which is a biased subset | Moderate-high; the gate's 6/22 evaluability belongs in the text |
| **R12** | 1 of 3 sign agreements countable (R1); R4 and R7 "not testable" | — | — | KUL3 inclusion thresholds, not biology. Note the awkward asymmetry: R4 and R7 are labelled "not testable" in KUL3 *despite* having effects of +4.09 and +3.07 with intervals excluding 0, purely because fewer than all eligible pairs survived zero-dropping. That is the plan working as written, but a reader will mis-read it as absence of signal | Report the estimates beside the "not testable" label |

**Cross-cutting artefacts I judge most likely to be doing real work in these numbers**, ranked: (1) annotation
circularity — the labels were defined on these same cells with tumour and normal clustered together, so any label
that is condition-associated gives a guaranteed composition result (R1, and the `SPP1+` normal-arm misassignment in
B2 is the same coin's other face); (2) one-arm floors and ceilings turning real effects into uninterpretable
magnitudes (R5b, R9 *CXCL13*, IgG/IgA, R1); (3) composition-within-pseudobulk masquerading as per-cell expression
(R5b, R9); (4) ambient epithelial RNA in myeloid libraries, demonstrated by C2 and relevant only to *SPP1*;
(5) tumour-core versus normal-mucosa architecture — the normal samples contain lamina propria, muscularis mucosae and
lymphoid follicles the tumour pieces do not, which is the honest explanation for part of the stromal, plasma-cell and
endothelial contrasts and cannot be separated from disease biology in these data; (6) dissociation stress, which the
C4 direction demotes to a minor worry here.

---

### What may and may not be said (plain sentences the report can re-use)

Each sentence is tagged. "(supported by the deviation analysis)" still means: post-data, amendment 3, not
pre-registered, and against abstract-level targets.

**May be said**

1. "The pre-registered result of this study is that it stopped at positive control C6 and issued no verdict; all
   target results below are a labelled post-data deviation analysis." (required framing, not a finding)
2. "Loss of terminal colonocyte differentiation in tumour epithelium was recovered in every usable matched pair
   (8 of 8), with 6–7 of 7 markers lower per pair." (supported by the deviation analysis — in fact by the controls,
   which are pre-registered)
3. "Tumour stroma showed higher expression of all five pre-specified CAF-activation genes (*FAP*, *POSTN*,
   *CTHRC1*, *INHBA*, *MMP11*) and reciprocally lower expression of the normal lamina propria programme
   (*ADAMDEC1*, *PI16*, *CXCL14*, *CCL8*)." (supported by the deviation analysis)
4. "The stromal compartment of tumour tissue was dominated by a cell state (`Myofibroblasts`) that is essentially
   absent from the matched normal mucosa, where 0–4 such cells were recovered per sample." (supported — and this is
   the wording that replaces any 'N-fold expansion' claim)
5. "Regulatory T cells were a higher fraction of T cells in tumour than in matched normal mucosa in all ten pairs,
   and the Treg label carried the canonical programme including *FOXP3*." (supported by the deviation analysis)
6. "Tumour CD8+ T cells expressed higher levels of every checkpoint and exhaustion-associated gene examined
   (*CTLA4*, *PDCD1*, *TIGIT*, *HAVCR2*, *LAG3*, *LAYN*, *ENTPD1*, *CXCL13*)." (supported by the deviation analysis)
7. "A lipid-associated macrophage programme (*SPP1*, *TREM2*, *APOE*, *APOC1*) was higher in tumour myeloid cells,
   while pan-macrophage complement genes *C1QA/B/C* were unchanged." (supported by the deviation analysis)
8. "The direction of the stromal and myeloid expression statements was the same in the independent cohort."
   (supported, with the consistency-not-replication vocabulary)
9. "Dissociation-stress scores were *lower*, not higher, in tumour in three of four compartments, so the flagged
   control cannot account for the tumour-high expression results; no equivalence of tissue handling is claimed."
   (supported)

**Hypothesis only**

10. "Myofibroblast, SPP1+ macrophage and regulatory T-cell abundance co-vary across patients." (hypothesis only —
    R10 ρ = 0.575 with a bootstrap interval reaching 0.06, R11 ρ = 0.317 with an interval spanning 0, and both
    labelled inconclusive by design)
11. "Loss of the *ADAMDEC1*-type lamina propria fibroblast programme and gain of the CAF programme represent a
    replacement of one fibroblast state by another rather than an addition." (hypothesis only — the reciprocal DE is
    consistent with it but a within-fibroblast analysis is what would show it)
12. "Tumour CD8+ T cells are individually more exhausted." (hypothesis only — the observed aggregate change is
    partly a shift in CD8 subtype composition; the within-CD8 decomposition was not run)

**Not supported — must not be written**

13. Any statement that a target was "reproduced" without the amendment-3 qualifier, or any count of reproduced
    targets offered as the study's result.
14. "SPP1 expression increases ~1,000-fold in tumour macrophages" or any quotation of 10.1 / 9.3 / 7.26 as an
    effect size.
15. "SPP1+ macrophages are **not** enriched in tumour" or "R4 failed to reproduce" — R4 is uninformative for the
    reasons in B2, and the independent cohort points the other way.
16. "Tip-like endothelial cells are depleted in colorectal tumours" — the label is not validated as the angiogenic
    tip state (A1).
17. "Tumour-associated macrophages shift from a pro-inflammatory to an anti-inflammatory phenotype" (or any M1/M2
    phrasing) — R6 does not show it and the labels cannot support it.
18. Any claim about cell numbers or densities per unit tissue, any co-localisation or interaction claim, any
    causal or mechanistic verb, any prognostic statement, and any attribution of an SMC/KUL3 difference to biology.
19. "Tissue handling did not differ between tumour and normal."

---

### Interpretations (each a hypothesis, with keys and a falsifying test) — for the Aim-3 ledger

**H-1 (hypothesis). The fibroblast change in CRC is a state replacement, not an addition:** the
*ADAMDEC1*/*PI16*/*CXCL14* lamina propria programme is lost in the same tissue in which the
*INHBA*/*CTHRC1*/*MMP11*/*FAP* programme appears, and the two are quantitatively reciprocal per patient
[`qi2022fap`; `calon2015stroma`; `tauriello2018tgfb`; brief open question 5].
*Falsifying observation:* across patients, the `NORMAL_FIBRO` and `CAF_ACTIVATION` pseudobulk scores in the stromal
compartment are **uncorrelated** once total fibroblast number and `Unknown` share are adjusted for, or the normal
programme persists at full level in tumours with high CAF score.
*Test that would settle it:* within-fibroblast trajectory or spatial profiling showing whether the two programmes
occupy the same cells/regions; laser-capture or spatial transcriptomics of tumour vs adjacent mucosa stroma. Wet-lab
/ archival work, and the PI's and a pathologist's call.

**H-2 (hypothesis). The *SPP1*-high myeloid state is a tumour-microenvironment-induced programme on a continuum with
the monocyte-derived `Pro-inflammatory` state, not a discrete lineage:** `Pro-inflammatory` is the sibling with the
next-highest *SPP1* in every evaluable tumour sample and exceeds `SPP1+` in two, while normal-mucosa cells carrying
the `SPP1+` label express no *SPP1* at all [`zhang2020myeloid`; `bill2023cxcl9spp1`; `qi2022fap`].
*Falsifying observation:* `SPP1+` and `Pro-inflammatory` separate cleanly on *SPP1*-independent markers (*TREM2*,
*APOC1*, *FN1* vs *FCN1*, *VCAN*, *S100A8/9*) with no intermediate cells after depth matching.
*Test:* ambient-corrected re-clustering of the myeloid compartment (CellBender → re-cluster) at ≥ 2 resolutions;
definitively, *SPP1*/*TREM2* protein or RNAscope in tissue.

**H-3 (hypothesis). The tumour-high checkpoint signal in CD8+ T cells is driven more by a shift in CD8 subtype
composition than by a uniform per-cell increase in exhaustion** [`zhang2018tcell`]. The all-T decomposition already
attributes 64 % of the *CTLA4* change and 53 % of *TIGIT* to composition; the same is expected one level down.
*Falsifying observation:* a within-CD8 decomposition attributes the majority of the *CTLA4*/*HAVCR2* change to the
within-population term.
*Test:* the decomposition is computable from existing pseudobulks (descriptive); biologically, a protein panel
(PD-1, TIM-3, CD39) or a TCR-clonality-linked analysis would settle it.

**H-4 (hypothesis). The author labels used here are condition-associated states rather than portable cell types, and
this — not biology — sets the magnitude of the composition results:** `Myofibroblasts` is near-absent from normal
mucosa, `SPP1+` in normal mucosa lacks *SPP1*, `Tip-like ECs` dominates normal endothelium, and `Anti-inflammatory`
exists in only one cohort [`lee2020lineage`; `khaliq2022atlas`; `joanito2022icms`].
*Falsifying observation:* an independent re-clustering of the stromal and myeloid compartments (Aim 3d) recovers the
same labels with the same arm distribution, and normal-mucosa `SPP1+` cells turn out to express *SPP1* at low but
non-zero level after ambient correction.
*Test:* label transfer between this taxonomy and an independent harmonised CRC atlas; this is the one hypothesis
here that is fully testable with public data and no wet-lab work.

**H-5 (hypothesis). Part of the tumour-vs-normal immune and stromal contrast is tissue architecture rather than
disease state:** the normal samples contain lamina propria, muscularis mucosae and lymphoid follicles (hence the
IgA plasma cells, the venular endothelium and the resident fibroblast programme) that the tumour pieces largely lack.
*Falsifying observation:* the KUL3 border samples, which contain both architectures, behave like normal mucosa rather
than intermediate, on the architecture-linked readouts (plasma isotype, endothelial subtype ratio) while still
behaving like tumour on the CAF and Treg readouts.
*Test:* within these data, the border comparison is the available probe and it is descriptive at n = 6; properly, a
pathologist-annotated spatial dataset.

---

### Biological concerns by severity, with the action requested of the analyst

| Severity | Concern | Requested action (all descriptive; none changes a verdict) |
|---|---|---|
| **Critical** | **A2** — R1's magnitude is a property of a tumour-only label, and the report as drafted would read as a ~160-fold myofibroblast expansion | Print per-arm myofibroblast and `Stromal 1/2/3` cell counts beside the R1 logit in the figure and text; adopt the "state essentially absent from normal mucosa" wording (sentence 4 above); add a §10 limitation that the author labels were derived from these same data with both classes clustered together, so condition-associated labels guarantee composition contrasts |
| **Critical** | **B2** — R4 will be read as "SPP1+ TAM enrichment not reproduced" when the normal-arm label carries no *SPP1* | Add a post-hoc descriptive row: R4 restricted to `SPP1+` cells with ≥ 1 *SPP1* UMI, beside (never instead of) the primary row; state the normal-arm *SPP1* = 0 fact explicitly in the results text; print the normal myeloid denominators in the figure |
| **Major** | **B1** — *SPP1* log2FC 10.1 quoted as an effect size | Run the R9-style composition/within decomposition for *SPP1* in the myeloid compartment; report *SPP1* within `SPP1+` and within non-`SPP1+` myeloid cells per sample; report the per-sample `AMBIENT_EPI` score and the *SPP1*:*EPCAM* ratio in myeloid vs epithelial pseudobulks; in the text give the log2FC with the baseline alongside, or report it as "detected in tumour, undetected in normal" |
| **Major** | **A1** — the tip-like EC control is reported as a failed biological expectation | Print *ESM1*, *APLN*, *ANGPT2*, *NID2*, *PGF* and *ACKR1*, *SELE*, *PLVAP*, *VWF* in the `Tip-like`/`Stalk-like` EC pseudobulks; if the tip markers are absent, retire brief control 8 as untestable with this taxonomy and say so |
| **Major** | **R2/R5a "label-unclear"** reads as evidence against the labels | Report the evaluable-sample count prominently (5 of 10 for R2; 9 for R5a), the `Stromal 1/2/3` comparator cell counts, and the comparator's own top markers from `stromal_subtype_top_markers_SMC.tsv` — in particular that `Stromal 2` carries *MMP11*/*POSTN*/*TGFBI* and `Stromal 3` is the *MFAP5*+ adventitial population matching `qi2022fap`'s normal-high subset |
| **Major** | **C3-Myofibroblasts "failed"** with pericytes as the only sibling | Re-word as "not evaluable for lack of a biologically valid comparator (the only qualifying sibling shares *ACTA2*/*TAGLN*/*MYL9*)" while keeping the frozen consequence; note it alongside R2 and the R11 gate |
| **Minor** | **B4** — IgG/IgA ratio at a ceiling | Report direction and the zero-IgA sample count; no effect size; `AMBIENT_IG` beside it |
| **Minor** | **R7/SMC06** — 43 % `Unknown` T cells in the sample with the most extreme Treg fraction | Report the per-compartment `Unknown` percentage beside R7 and the leave-one-patient-out range (the plan review already asked for the latter) |
| **Minor** | **R11 gate evaluability** — passed in 6 of 22 tumours, and those 6 are the subset that still has non-myofibroblast fibroblasts | State the 6/22 in the text |
| **Minor** | **R12 / KUL3 "not testable"** rows with intervals excluding 0 | Print the estimate and interval next to every "not testable" label so absence of a label is not read as absence of signal |
| **Minor** | **A3 / C4 direction** | Add one sentence giving the sign of the C4 flags and noting it cannot generate the reported tumour-high effects; note *POSTN*'s loss of significance under stress adjustment |
| **Minor** | **R6** | Keep it out of any sentence about `lee2020lineage`; report the compositional-denominator explanation for both labels falling together |

---

### Questions for the PI / collaborators

1. **(Clinical, carried over and now load-bearing)** How was "normal mucosa" sampled relative to the tumour? H-5
   above, and the architecture explanation for the plasma-cell, endothelial and fibroblast contrasts, all hinge on
   it. It is still not in the metadata.
2. **(Clinical)** Does a colorectal pathologist agree that zero IgA+ plasma cells in a resected colorectal tumour
   piece is a recovery/labelling artefact rather than a tissue fact? If yes, that is the sentence the report should
   carry for control 9.
3. **(Decision)** Do you want the five descriptive post-hoc checks requested above (SPP1 decomposition,
   SPP1-positive R4 re-tabulation, EC marker print-out, ambient scores beside R5b, within-CD8 decomposition)? All
   are cheap, all are descriptive, all are post-hoc and must be labelled as such — but without them the report has
   to carry three magnitudes it cannot defend.
4. **(Scope)** Should the Aim-3d re-clustering be prioritised as the test of H-4? It is the only hypothesis in this
   review that public data alone can settle, and it bears on how R1 is worded.
5. **(Framing)** The deviation analysis recovers a textbook CRC microenvironment. That makes it tempting to lead
   with the biology; my recommendation is the opposite — lead with "stopped at C6", because the clean recovery of
   controls 1, 3, 4, 6 and 7 is itself the strongest argument that the stop was a miscalibrated bar rather than a
   data problem, and that argument is weakened if the biology is presented as the result.

### Citations still needed (for `literature-scout`)

- `[CITATION NEEDED: endothelial subtype taxonomy of human colon and of colorectal tumour vessels — tip/stalk/venular markers, to adjudicate concern A1]`
- `[CITATION NEEDED: pericryptal myofibroblasts / crypt sheath in normal human colonic mucosa — to support the statement in A2 that normal mucosa does contain ACTA2+ myofibroblasts]` (currently **domain knowledge (unverified)**)
- `[CITATION NEEDED: plasma-cell isotype distribution (IgA vs IgG) in colorectal tumour vs normal mucosa]` (concern B4)
- The five items listed at the end of the plan review remain open; `ADAMDEC1`/`CXCL12` cellular source (Smillie 2019 / Kinchen 2018) is now additionally needed for the `Stromal 1/2/3` marker interpretation in R2.

Until these resolve, A1's endothelial reasoning, A2's pericryptal-myofibroblast premise and B4's isotype premise are
**domain knowledge (unverified)** and must not be cited in the report.

---

## Domain review log

| Date | Review | Outcome |
|---|---|---|
| 2026-12-19 | Plan review (pre-G1) of `docs/study-plan.md` DRAFT — gene sets, controls and STOP gate, reproduction-target operationalisation, frozen ligand–receptor list, exploratory analyses, omissions. No data read. | **CONCERNS.** 7 must-fix items, all in §7.1 gene sets, the C4 pass rule, the `Unknown` label and the LR sender/complex handling; design, denominators, hypothesis framing and the `qi2022fap` contrary-evidence handling endorsed. 5 new `[CITATION NEEDED]` items for `literature-scout`. |
| 2026-12-19 | Results review — Aims 1–2 (gate G2): controls C2/C3/C4/C6/C7 and the two descriptive positive controls; plausibility of R1–R12 in both cohorts; what may and may not be said; 5 hypotheses for the Aim-3 ledger. Aim-3 tables not read. | **PLAUSIBLE WITH CAVEATS.** Positive controls 1, 3, 4, 6, 7 recovered cleanly and control 2's C7 surrogate behaved; control 8 (tip-like EC) came out backwards and is judged a label-semantics finding; control 9 is at a ceiling. 2 Critical concerns (R1's magnitude rests on a tumour-only label; R4 is uninformative because normal-arm `SPP1+` cells express no *SPP1*), 5 Major, 6 Minor. 3 new `[CITATION NEEDED]` items. |
