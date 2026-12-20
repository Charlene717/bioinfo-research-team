# Study plan — crc-lee2020

Status: **DRAFT round 3 for G1 review** · Round 1 written 2026-12-19 by `study-designer`; revised the same day for
`docs/stats-audit/plan-round-1.md` (REVISE BEFORE PROCEEDING) and `docs/domain-review.md` (CONCERNS), and again
(round 3) for `docs/stats-audit/plan-round-2.md` (REVISE BEFORE PROCEEDING: Critical 1, Major 1–3, 11 Minor).
**Still written before any expression value was read.**
Inputs: `PROJECT.md`, `docs/compute.md`, `docs/domain-brief.md`, `docs/reproduction-targets.md`,
`docs/analysis-conventions.md`, `refs/literature-review.md`, `refs/references.bib`, GEO annotation tables
(metadata columns only), `docs/stats-audit/plan-round-1.md`, `docs/stats-audit/plan-round-2.md`,
`qc/stats-audit/plan_r1_sims.log`, `qc/stats-audit/plan_r2_sims.log`, `docs/domain-review.md`.

> **Pre-specification statement.** At the time of writing, only the two GEO *annotation* tables (cell index, patient,
> class, sample, cell type, cell subtype) have been inspected. No count matrix, no gene, no expression value and no
> result has been looked at. Every threshold, gene set, model and decision rule below is fixed here; any later change
> is a numbered deviation in §14 with its reason and its date.
>
> **Parameters live in `config/config.yaml`.** Every threshold, minimum count, gene-set name → gene list,
> ligand–receptor pair, seed, model option and test option named in this plan is stored there and is **read from
> there** by the analysis scripts; nothing is hard-coded. The plan text and the config are checked against each other
> before the `g1-plan-approved` tag, and the config is part of what the tag freezes.

---

## 1. Title (working) and one-sentence question

**Working title.** Patient-level reproduction and independent-cohort consistency assessment of the colorectal-cancer
tumour-microenvironment composition shifts reported by Lee et al. 2020, with a pre-registered hypothesis ledger for
the myofibroblast–SPP1+ macrophage–regulatory T-cell axis.

**Question.** Using only the public count matrices and the authors' own cell labels, do the headline
tumour-versus-normal microenvironment changes of `lee2020lineage` hold when each patient contributes exactly one
observation, are they directionally consistent in the independent KUL3 cohort, and what follow-up hypotheses — not
mechanisms — do the data support?

---

## 2. Background and gap

Bulk colorectal-cancer (CRC) expression subtypes are partly a mixture artefact: the poor-prognosis, "mesenchymal"
signal is contributed largely by stroma rather than by malignant epithelium
[`guinney2015cms`; `calon2015stroma`; `isella2015stroma`]. Single-cell studies dissected this, reporting
tumour-associated fibroblast activation [`li2017rca`], myeloid reprogramming [`zhang2020myeloid`], regulatory T-cell
infiltration [`zhang2018tcell`], and spatially organised multicellular hubs [`pelka2021hubs`]. `lee2020lineage` is
the source of the two cohorts used here and reports an immunosuppressive niche built by regulatory T cells,
myofibroblasts and myeloid cells. A FAP+ fibroblast / SPP1+ macrophage pair that co-varies across cohorts and
co-localises spatially was later described in CRC [`qi2022fap`], with a broader SPP1-versus-CXCL9 macrophage polarity
axis across cancers [`bill2023cxcl9spp1`]; intrinsic epithelial subtypes refine CMS [`joanito2022icms`], while a
re-analysis of these same data found no epithelial CMS alignment, i.e. contradicting evidence on the CMS part of the
original paper [`khaliq2022atlas` (erratum `khaliq2022correction`)].

**Gap this project addresses.** Re-analysis of GSE132465 / GSE144735 is itself not new [`qi2022fap`;
`khaliq2022atlas`], and a plain re-count of tumour-versus-normal fractions would not be a finding. Three things are
genuinely open per the gap analysis in `refs/literature-review.md` §5: (i) whether regulatory T-cell abundance is
statistically linked to the myofibroblast/SPP1+ macrophage pair **at the patient level**, (ii) whether the predicted
ligand–receptor axes that connect fibroblasts and macrophages also reach regulatory T cells, and (iii) whether the
pattern strengthens along normal → tumour border → tumour core. Open question (i) is narrower than it looks:
`pelka2021hubs` performed programme co-variation across 62 CRC patients with a different annotation, so Aim 3a is
"not tested **in these cohorts with these labels**", not "untested". The deliverable of this project is therefore
**patient-level reproducibility with a transparent scorecard**, plus a labelled hypothesis ledger — not a mechanism.

---

## 3. Hypotheses (H1/H0) and primary estimand

**H1 (primary).** In the SMC discovery cohort, for the three best-supported targets (R1 myofibroblast fraction of
stromal cells, R4 SPP1+ fraction of myeloid cells, R7 regulatory T-cell fraction of T cells), the per-patient
within-compartment fraction is **higher in the tumour sample than in the matched normal sample**.

**H0.** The paired within-compartment fraction distribution is symmetric about zero difference (no shift between
tumour and matched normal). All tests are **two-sided**: `qi2022fap` reports a differently defined (MFAP5+)
myofibroblast subset as *higher* in adjacent normal tissue, so an opposite direction is a possible and informative
outcome, not an impossible one.

**Primary estimand.** The **Hodges–Lehmann pseudomedian** (median of Walsh averages) of the paired within-patient
differences in the **logit** of the within-compartment fraction, tumour minus matched normal, across the matched SMC
patients — i.e. a within-patient log odds ratio of a cell being that subtype given its parent compartment.
**Interval: the exact distribution-free Walsh-average interval** at the **smallest attainable level at or above 0.95**,
or the maximum attainable level where none reaches 0.95 (n = 5): **0.9512** at n = 10, **0.9609** at n = 9,
**0.9609** at n = 8, **0.9531** at n = 7, **0.9688** at n = 6, **0.9375** at n = 5 (maximum). The attained level is
printed in the scorecard column `ci_level_exact`. In KUL3 at n_used ≤ 4 no useful interval exists and the
consistency label is *not testable* (§7.5); in SMC every n_used < 9 is governed by §7.4.1 row 2. The BCa bootstrap median and CI are reported as a **sensitivity row only** and are never a
decision statistic (plan audit C-2: BCa under-covers at n = 10 — 0.927 vs 0.945 — and excludes 0 in 7.5 % of null
runs at n = 5, `qc/stats-audit/plan_r1_sims.log` §3).

**Primary analysis (one).** Exact two-sided Wilcoxon signed-rank test on the paired logit differences, per target,
with the estimand above. **Co-primary count model, fitted for *every* composition target** (not only where zero
counts occur): a **binomial GLM on (k, N − k) with patient as a fixed effect** and `class` as the effect of interest —
the stratified analogue of the paired test — with quasi-binomial dispersion and a t(df_resid) Wald interval on the
class log odds ratio (§7.2, `config: stats.count_model`). **The rank test and the count model must agree in sign for
a verdict of "reproduced"; disagreement → *inconclusive (transform-sensitive)*.** Everything else — the unpaired secondary contrast, GEE,
CLR, KUL3, all of Aim 3 — is secondary or exploratory and is labelled as such in every output.

---

## 4. Specific aims

| Aim | Content | Deliverable | Success criterion |
|---|---|---|---|
| **1. Reproduction (SMC, GSE132465)** | Test R1–R12 at the patient level in the discovery cohort | `results/tables/reproduction_scorecard.tsv` (one row per target × cohort), `results/summary/aim-1.md` | Every confirmatory target receives **exactly one** §7.4 verdict (with `verdict_rule_id`, effect, exact interval, attained level, `n_used` and concordant-pair count); annotation-sanity targets receive a label-consistency verdict. Success is a *complete and honest* scorecard, **not** a particular number of reproductions. All gating controls (§7.0) pass and all required trap tests are connected and passing (§11 task 10) |
| **2. Independent consistency check (KUL3, GSE144735)** | Apply the identical pre-specified statements to tumour core vs normal (primary) and border vs normal (secondary), never pooled | Same scorecard with `cohort = KUL3`, `results/summary/aim-2.md` | Each SMC-testable target has a KUL3 direction, effect size and exact interval, and a **consistency** label by §7.5. No significance criterion and no verdict containing the word "replicated" is applied in KUL3 |
| **3. Exploratory (closed list, 4 analyses)** | Patient-level interplay of myofibroblasts, SPP1+ macrophages and regulatory T cells | `results/tables/exploratory_*.tsv`, `results/summary/aim-3.md` ending in a **hypothesis ledger** | Each of the four analyses yields one ledger row: hypothesis, support / contradict / inconclusive, main alternative explanations, discriminating experiment. Zero sentences worded as mechanism or discovery |

---

## 5. Data

### 5.1 Candidate datasets

| Accession | Cohort | n patients / samples / cells | Design | Data level | Platform | Metadata | Access | Known caveats |
|---|---|---|---|---|---|---|---|---|
| **GSE132465** | SMC (Korea) | 23 / 33 / 63,689 | 23 tumours; **10 matched normals** (SMC01–10); SMC11, SMC14–25 tumour-only (13 patients) | Raw UMI counts (genes × cells, text) + author annotation (Index, Patient, Class, Sample, Cell_type, Cell_subtype) | 10x 3' | Patient, class, sample, cell type/subtype only; **no site, stage, MSI, sex, age, therapy** | Public, open | Author QC and author labels inherited; no `Anti-inflammatory` myeloid label; `CMS4` epithelial label has 11 cells (unusable); normal-sample myeloid yield very low (369 cells over 10 normals); **`Unknown` Cell_subtype = 2,181 cells (~3.4 %)** |
| **GSE144735** | KUL3 (Belgium) | 6 / 18 / 27,414 | Core + border + normal for **every** patient | as above | 10x 3' | as above | Public, open | `SPP1+` split into `SPP1+A` (103) / `SPP1+B` (634); extra labels (`Anti-inflammatory`, `BEST4+ Enterocytes`, `Tuft cells`, generic `Epithelial cells` 2,812, `Unspecified Plasma`); **KUL31-T has only 75 cells**; KUL28-T 428, KUL28-B 406 |
| Rejected: EGA raw SMC data | — | — | — | FASTQ/BAM | — | — | Controlled | Out of scope; would need a DAC application and far more compute (`docs/reproduction-targets.md` §out-of-scope 2) |
| Rejected: `qi2022fap`, `pelka2021hubs`, `khaliq2022atlas` cohorts as third validation | — | — | — | processed | mixed | heterogeneous | public/mixed | Different annotation taxonomies; harmonisation would itself be a re-annotation project, which the PI excluded. Listed as the obvious next step, not as a deliverable here |

### 5.2 Selection rationale and access / ethics status

GSE132465 is the discovery cohort of the target paper and the only one with matched normals in meaningful number;
GSE144735 is the only cohort with the identical pipeline and annotation scheme (modulo the label differences listed)
from a different country/centre, so it is the cleanest available independent check. Both are directly downloadable
from GEO, the only large repository reachable from this machine (`docs/compute.md`).
**`Data class = public`** (processed, de-identified count matrices and author annotations); **no IRB or DUA
required**, as recorded in `PROJECT.md`. No patient- or sample-level information is to be sent to any external
service. Provenance, retrieval date, file sizes and SHA-256 checksums go in `data/README.md` and
`data/raw/MANIFEST.sha256` before analysis starts. One further external download is permitted and recorded the same
way: the NCBI `Homo_sapiens.gene_info.gz` gene→chromosome-arm table used by control C7 (§7.0).

---

## 6. Design

- **Replication unit: the patient.** Cells are measurements, never replicates [`squair2021pseudobulk`;
  `zimmerman2021pseudorep`]. Every statistic in Aims 1–3 is computed from one value per patient (per class).
- **Groups.** SMC: Tumor vs Normal, *paired* within the 10 matched patients (primary); **13 tumour-only patients
  (SMC11, SMC14–25) vs the 10 normals, unpaired (secondary)** — the previous "23 vs 10" version shared 10 patients
  between the two arms and is not an independent-sample contrast (plan audit M-1). KUL3: core vs normal (primary) and
  border vs normal (secondary), paired within patient, **never pooled** — border is a sampling category containing
  invasive front plus adjacent normal tissue (`docs/domain-brief.md` artefact 5).
- **Numerator / denominator.** Fractions are always computed **within the parent compartment given by `Cell_type`**:
  myofibroblasts ÷ `Stromal cells`; `SPP1+` ÷ `Myeloids`; `Regulatory T cells` ÷ `T cells`. This removes most of the
  between-lineage dissociation-yield bias but is still compositional within compartment
  (`docs/domain-brief.md` artefact 8; [`buttner2021sccoda`]). Overall fractions of total cells are reported as a
  descriptive annex only, never as a test.
- **Unannotated cells (domain review C2).** `Cell_subtype == "Unknown"` cells, and KUL3's generic `Epithelial cells`
  and `Unspecified Plasma` labels, are **excluded from both the numerator and the parent-compartment denominator** of
  every composition target. The per-sample count and percentage of excluded-label cells within each parent
  compartment is a scorecard column; a **pre-specified sensitivity analysis retains them in the denominator**. If the
  excluded-label percentage differs between tumour and normal by **more than 5 percentage points** within a parent
  compartment, every composition target in that compartment carries an **annotation-completeness flag**.
- **Sample inclusion thresholds (fixed now; `config: inclusion`).**
  - A sample enters a composition target only if its **parent compartment has ≥ 20 cells** (primary); a **≥ 50-cell**
    version is a pre-specified sensitivity analysis for every composition target.
    The count is the **usable parent cells** (compartment cells minus the excluded labels above), i.e. the denominator
    of the estimand; in the sensitivity analysis that retains excluded labels in the denominator, the same minimum is
    applied to all compartment cells (amendment 1).
  - A sample with **< 200 total annotated cells is excluded from all composition targets**: this excludes
    **KUL31-T (75 cells)**, so KUL3 core-vs-normal comparisons run on **n = 5 pairs** and the normal→border→core
    analysis on **5 complete triples**; border-vs-normal keeps n = 6 (KUL28-B, 406 cells, passes). KUL31 is retained
    for descriptive border/normal plots with its cell counts shown.
  - **Usable-pair bar for a confirmatory verdict (plan audit C-3, round-2 Major 1).** **`n_used` = pairs passing the
    inclusion thresholds above *minus* the zero-in-both pairs** — i.e. the realised n of the signed-rank test. Every
    rule that mentions a pair count (the 9/10 bar, `p_min_attainable`, `ci_level_exact`) uses `n_used`.
    **≥ 9 of 10 `n_used` in SMC** for a verdict of *reproduced* or *not reproduced*; **7–8 → the target is run and
    reported but pre-declared *inconclusive (underpowered by design)*** irrespective of its p-value; **< 7 → reported
    as *inconclusive (underpowered by design)* without a test**. In KUL3 a verdict is never issued (§7.5); the
    consistency label requires all **5** eligible core pairs (or all 6 border pairs). Parent-compartment cell counts
    per sample are printed in every table so a reader can see which patients carried a result.
- **Zero-count pairs.** A pair with **k = 0 in both members contributes a paired difference of exactly 0**, is counted
  in `n_pairs_zero_both` and is dropped by `zero_method="wilcox"` (which lowers `n_used` and therefore
  `p_min_attainable`). Zero-in-both pairs are likewise dropped from the precision-weighted estimate and from the
  count model, where they carry no information on the class effect. A pair with k = 0 in **one** member is reported
  separately with both denominators shown; the continuity correction makes the magnitude of such a difference depend
  on N, which is why the count model is co-primary for every composition target (§3).
- **Confounders and mitigations.**

| Confounder | Handling |
|---|---|
| Patient identity / between-patient variance | Design: paired within patient (primary). Modelling: patient as a **fixed effect** in the co-primary binomial GLM; patient as the cluster in the GEE sensitivity |
| Cells recovered per sample, sequencing depth | Within-compartment denominators; parent-cell thresholds; count model with the compartment total as the binomial denominator; **precision-weighted estimate reported alongside** (§7.2); log(parent cells) and log(total cells) adjusted for in Aim 3a |
| Per-patient precision differences (logit SE 0.85 at N = 20 vs 0.26 at N = 300) | Rank test is unweighted by construction, so the precision-weighted and count estimates are reported beside it and sign agreement across the three is required (§7.2) |
| Annotation-failure rate (`Unknown` share), which moves all three fractions in the same direction | Excluded-label rule above; per-compartment `Unknown` percentage is a reported column and a **fourth adjustment covariate in Aim 3a** |
| Dissociation stress, confounded with tissue type (tumour harder to digest) | Technical control C4 (§7.0), computed **within each of four compartments** and reported as a **non-gating flag**; the **stress-adjusted** version of every expression target (`DISSOC_STRESS` score as a covariate) is reported **unconditionally** alongside the main one, which remains the verdict of record (§7.2) |
| Ambient RNA, whose composition differs between tumour and normal | Control C3; any cross-compartment expression claim (e.g. *SPP1* in macrophages) requires the ambient annex |
| Epithelial share / tumour purity, which drives every denominator | `frac_epithelial` and `frac_cells_with_CMS_subtype` are sample-sheet columns, Fig. 1 columns and a candidate adjustment in Aim 3a |
| Cohort = country + centre + handling + batch (SMC vs KUL3) | **Perfectly confounded; never modelled.** Cohorts are analysed separately and only direction/effect-size consistency is compared. No pooled SMC+KUL3 test is permitted anywhere in this plan |
| Tumour site, stage, MSI/MMR, sex, age, neoadjuvant therapy, and the anatomical distance / sampling route of the "normal" mucosa | **Not available** in either annotation table → declared unmeasured residual confounders (§10 limitation 4, §11); no stratified analysis is attempted |
| Label taxonomy differences between cohorts | Statements are phrased only against labels present in both; `SPP1+` in KUL3 is defined in §7.2; R6 is **not testable in SMC** |
| Annotation-vs-biology confusion for absent labels | A population with no label in a cohort is reported as *not testable*, never as "absent" |

- **Batch plan.** There is no within-cohort batch variable in the metadata; capture lane is not recorded.
  Patient is the only available proxy and is handled by pairing. This is stated as a limitation, not solved.
- **No double-dipping.** Labels, groups and gene sets are all *inherited or frozen here*, before any expression value
  is read; SMC defines nothing that KUL3 is then tested on, because the statements are fixed in this document and in
  `config/config.yaml` rather than learned from SMC. The only data-derived step in the whole plan is the optional
  re-clustering sensitivity (Aim 3d), which may never feed back into Aims 1–2.

---

## 7. Analysis plan

Shared: Python only (scanpy, anndata, PyDESeq2, statsmodels, scipy, gseapy); ~8 GB RAM, 2 cores; text matrices are
converted to sparse `.h5ad` **in chunks** and all downstream work runs from per-sample count slices and pseudobulk
tables — a dense genes × cells matrix is never materialised (`docs/compute.md`). `statsmodels` **is** available in the
project environment, so the count models of §3 and §7.2 are implementable. `seed = 20240101` from
`config/config.yaml` is set for numpy and for every bootstrap/permutation. Script blocks: `01–09` data,
`10–19` Aim 1, `20–29` Aim 2, `30–39` Aim 3. **Scripts read every threshold, gene list, LR pair, model option and
test option from `config/config.yaml`; nothing below is re-typed into a script.**

### 7.0 Gating controls (run first; nothing biological is read until these pass)

Every pass rule below is **one numeric inequality on a named column of a `results/tables/*.tsv`**, so that a referee
reading the table alone reaches the same pass/fail (plan audit M-5). Thresholds are in `config: controls`.
**C4 and C7 are non-gating**: their rules are numeric in the same way, but they raise a flag and never decide a
verdict (round-2 Major 3).

| ID | Control | Pass rule (numeric) | Failure action |
|---|---|---|---|
| **C1** | Label join integrity | `n_join_mismatches == 0` — every barcode joins exactly one annotation row; totals equal **63,689** (SMC) / **27,414** (KUL3); per-`Cell_type` and per-`Cell_subtype` counts equal the §5.1 figures; every `Sample` maps to exactly one `Patient` × `Class` | **STOP the whole analysis.** Fix the join before anything else |
| **C2** | Compartment marker sanity (`docs/domain-brief.md` compartment table; rule completed 2026-12-19, amendment 2, before any expression value was read) | On the **cohort-pooled** `Cell_type` pseudobulk of each of the cohort's six compartments (all cells of the compartment, all samples of the cohort): `cp10k(g, X)` = Σ raw UMI of gene g ÷ Σ total UMI × 10⁴; `marker_rank(g, X)` = 1 + number of compartments with strictly higher `cp10k(g, ·)`. **Decisive markers** (`config: controls.C2_markers.decisive`): *CD3D* in `T cells` and *LYZ* in `Myeloids` need `marker_rank == 1`; *COL1A1* in `Stromal cells` and *EPCAM* in `Epithelial cells` need `marker_rank == 1`, or `marker_rank == 2` **with the rank-1 compartment being the other of these two** (they may swap with each other only). **Should-be-absent markers** (the domain brief's "should be ~absent" column verbatim: `T cells` *LYZ*, *EPCAM*, *MS4A1*; `Myeloids` *CD3D*, *EPCAM*, *MS4A1*; `Stromal cells` *EPCAM*, *PTPRC*; `Epithelial cells` *PTPRC*, *COL1A1*) pass iff `marker_rank >= 3` **or** `cp10k(g, X) <= 0.1 * max_Y cp10k(g, Y)` (at least 10-fold below the top compartment; the rank alone compares ambient/doublet loads among non-expressing compartments). A decisive marker absent from the matrix fails; a should-be-absent marker with zero UMI in every compartment passes. A compartment passes iff all its rules pass; `B cells` and `Mast cells` carry no rule. Per-sample ranks are reported, never decisive | **STOP for the affected compartment.** If Stromal, Myeloids or T cells fail → stop Aims 1–3 for that compartment; its targets are computed and labelled *inconclusive (control failed)* by §7.4.1/§7.4.2/§7.4.3 row 3 and nothing downstream is interpreted. A top-2 (not top-1) decisive result is itself reported in the results text, as is every should-be-absent marker that passed by the 10-fold clause only |
| **C3** | Ambient / purity annex for `Myofibroblasts`, `SPP1+`, `Regulatory T cells` | Fails iff `ambient_epi > max(sibling ambient_epi)` (the population's `AMBIENT_EPI` score **exceeds the maximum** of the other subtypes of the same parent compartment in the same sample) **and** `support_gene_mean < median` of the sibling subtypes, where the **support set is named per population**: `SPP1+` → *TREM2*, *APOE*, *APOC1* (`SPP1_TAM_CORE` minus *SPP1*); `Myofibroblasts` → `CONTRACTILE_PRIMARY` (*ACTA2*, *TAGLN*, *MYL9*, *TPM2*); `Regulatory T cells` → `TREG_CANONICAL` (*FOXP3*, *IL2RA*, *CTLA4*, *TIGIT*, *TNFRSF18*, *IKZF2*). Scores reported whether or not it fails. C3 is evaluated in every sample whose population pseudobulk has ≥ 20 cells; **the population fails C3 in a cohort if it fails in any evaluable sample**. The per-sample results are a table column | Does not stop composition targets; **does** block any expression claim about that population (R5b → *inconclusive (control failed)*, §7.4.2 row 3; R5a → *not testable*, §7.4.4 row 1; Aim 3c rows for that population descriptive) |
| **C4** | Dissociation-stress differential, **computed separately within each of `Epithelial cells`, `Stromal cells`, `Myeloids` and `T cells`** (mean of per-gene z-scores of `DISSOC_STRESS` on log1p-CP10K pseudobulk); the all-cell score is reported alongside as a descriptive only | **Non-gating FLAG, not a pass/fail gate.** For each compartment and each cohort: `c4_flag = abs(hl_estimate) >= 0.5 OR n_majority_sign >= ceil(0.8 * n_used)`, where `n_majority_sign = max(#positive, #negative)` paired differences (8 of 10 in SMC; 4 of 5 core / 5 of 6 border in KUL3). The exact interval and the mean per-gene log2 fold change are reported beside it. **No equivalence is claimed**: at n = 10 an interval of ±0.25 z cannot be attained even under no true difference (`qc/stats-audit/plan_r2_sims.log` Part A: the round-2 rule passes in ≤ 6.7 % of null runs; this rule passes in 79–89 %) | Does not stop and **changes no verdict**. A flag sets `c4_flag = TRUE` and a caveat on that compartment's expression-target rows. The only route from stress to a verdict is the *inconclusive (stress-sensitive)* downgrade of §7.4.2 |
| **C5** | Patient coverage | `n_patients_with_population >= 2` in each class | Target → *not testable* (a one-patient population is a patient effect) |
| **C6** | Positive control: loss of terminal colonocyte differentiation | `n_pairs_down >= 8` of 10 SMC pairs for the `COLONOCYTE_TERMINAL` score in tumour vs matched normal epithelium. **`n_pairs_down <= 7` → fail** (the previously undefined 7/10 case is a failure). **If fewer than 10 epithelial pairs pass the thresholds, the rule is `n_pairs_down >= ceil(0.8 * n_used)` and requires `n_used >= 9`; at `n_used <= 8` C6 cannot pass and the STOP fires** **Amendment 3 (2026-12-19, POST-DATA, decided by the PI after C6 fired with `n_used = 8`, `n_pairs_down = 8`, and after the auditor had seen per-sample Myofibroblast counts): the pre-registered outcome of this study is and remains "stopped at C6; no verdict issued". For the separately labelled deviation analysis only, C6 is re-evaluated as: if fewer than 10 epithelial pairs are usable, pass iff `n_used >= 8` and `n_pairs_down >= ceil(0.8 * n_used)` and the exact one-sided sign-test p of `n_pairs_down` out of `n_used` is `<= 0.0547` (= P(X >= 8 | n = 10, 0.5), the evidential strength of the frozen 8/10 bar). Every Aim 1-3 output computed after this point is a deviation analysis: it carries the column `deviation`, the suffix `-A3` on `verdict_rule_id`, and the pre-registered verdict "not issued (C6 STOP)" beside it; no output may be called a pre-registered reproduction (`docs/stats-audit/c6-stop-assessment.md`).** | **STOP all biology.** A failure means the pipeline, the label join or the sample–condition mapping is broken (`docs/domain-brief.md` §positive controls) |
| **C7** | Pseudobulk **chromosome-arm expression deviation** (descriptive, **non-gating**; numeric rule completed 2026-12-19, amendment 2) | Per pseudobulk of compartment X ∈ {Epithelial cells, Myeloids, T cells, Stromal cells} with ≥ 20 cells, in samples with ≥ 200 cells: reference = mean CP10K over the **same compartment's** pseudobulks (≥ 20 cells) in the cohort's normal samples (for epithelium this is the pooled normal-mucosa epithelial reference). Genes: single-arm autosomal genes of the gene→arm table, IG/TR families excluded, reference CP10K ≥ 1. `lr = log2((cp10k + 1)/(ref + 1))`, centred by subtracting the median `lr` over the pseudobulk's retained genes. An arm with ≥ 20 retained genes **deviates** iff `abs(median lr) >= 0.2`. A tumour sample is evaluable iff its epithelial pseudobulk and at least one of the other three are evaluable; it **shows the expected pattern** iff `n_deviating_arms(Epithelial) > max(n_deviating_arms)` over its evaluable Myeloid, T-cell and Stromal pseudobulks. Cohort statement: pattern as expected iff `2 * n_samples_pattern > n_evaluable_tumour_samples`. Rows against the epithelial reference for non-epithelial compartments are a descriptive annex only | Does not stop and changes no verdict; if the cohort statement is not met, it is reported as "no transcriptomic evidence of aneuploidy in the labelled tumour epithelium" and caveats every epithelial statement |
| **C8** | **Pair identity** (amended 2026-12-19, amendment 1; `docs/stats-audit/plan-amendment-1.md`) | Per sample, from the all-cell raw-UMI pseudobulk with CP10K = gene UMI ÷ sample total UMI × 10⁴ (`PAIR_IDENTITY` set): `X = XIST_cp10k`, `Y = RPS4Y1_cp10k + DDX3Y_cp10k`. `sex_call = F` iff `X >= 0.3 and X >= 10*Y`; `sex_call = M` iff `Y >= 0.03 and Y >= 10*X`; otherwise `NC` (no call; "mixed" noted when both floors are met). A declared pair is **discordant iff one member is F and the other M**; a pair with an NC member is **unverifiable**, not discordant. **Pass rule: `n_discordant_pairs == 0`**, evaluated on every declared tumour–normal and border–normal pair, including pairs that fail the 200-cell threshold. Unpaired samples receive a descriptive call only. The superseded ≥ 1-UMI detection status is kept as a descriptive column | **STOP** and re-derive the pairing before any paired test. If a pair remains discordant after re-deriving the pairing from the annotation table, **the pair is not dropped**: every paired target (composition and expression) receives *inconclusive (control failed)* under §7.4.1 row 3 / §7.4.2 row 3. A sensitivity analysis without the pair may be reported with nominal p only. An **unverifiable** pair (NC member, compatible with loss of Y or of *XIST* in tumour) does not stop the analysis and changes no verdict; it is listed with its X and Y values. Reported as a column of Fig. 1 (C8 detects only opposite-sex mis-pairing) |

**Descriptive positive controls (not gating, no verdict, in no multiplicity family; domain review F1).** Tip-like EC
as a fraction of endothelial subtypes, and `IgG+ Plasma / (IgG+ Plasma + IgA+ Plasma)`, per sample, tumour vs matched
normal, with the same paired estimand, reported in Fig. 2. Both are outside the three target compartments. The
IgG/IgA ratio is read together with the `AMBIENT_IG` score.

**C7 feasibility.** C7 needs nothing beyond the pseudobulk tables of §11 task 5 plus a gene→arm table built offline
from NCBI's `Homo_sapiens.gene_info.gz` (`map_location` field, e.g. "7p22.1"; genes with empty, ambiguous or
multi-arm locations are dropped). Expected pattern in CRC: arm-level deviations in tumour epithelium
(`[CITATION NEEDED: TCGA Network 2012, Nature, doi:10.1038/nature11252]`), flat immune/stromal pseudobulks. **If that
file cannot be retrieved, C7 is dropped and recorded as limitation 9**, not substituted by anything else.
Sex chromosomes are excluded because a mixed-sex pooled reference makes X and Y arms deviate by patient sex; genes
below 1 CP10K in the reference are excluded because they pin the arm median at 0 (amendment 2,
`qc/stats-audit/plan_amend2_code_checks.log` §7).

**Dropped from the domain brief's control list: inferred copy-number burden** (brief control 2). `infercnvpy` on
~64k cells is not safely feasible at 8 GB / 2 cores. **C2 + C6 + C7 replace it; C7 is a pseudobulk, not a per-cell,
surrogate and detects only arm-scale signal.** C6 is itself partly circular (CMS1–4 `Cell_subtype` values occur only
in tumour samples), which is why C8 and C7 were added. Brief control 11 is C5; brief control 10 is C4.

### 7.1 Frozen gene sets

Gene lists are **in `config/config.yaml: gene_sets`** (HGNC symbols, frozen at the tag, never edited afterwards).
Only their names and roles are given here; the per-round edits and the reasons for them are in
`docs/study-plan-changelog.md` (rows A1–A8, D1–D5).

| Role | Sets |
|---|---|
| **Scored, used by a target or control** | `CONTRACTILE_PRIMARY` + `ECM_CORE` (R2) · `CAF_ACTIVATION` = *FAP*, *POSTN*, *CTHRC1*, *INHBA*, *MMP11* (R3) · `SPP1_TAM_CORE` = *SPP1*, *TREM2*, *APOE*, *APOC1* (R5a, C3) · `TREG_CANONICAL`, 6 genes incl. *IKZF2* (R8) · `TCELL_CHECKPOINT`, 3 genes (R9) · `COLONOCYTE_TERMINAL` (C6) · `DISSOC_STRESS`, 23 genes (C4) · `AMBIENT_EPI` (C3) · `PAIR_IDENTITY` = *XIST*, *RPS4Y1*, *DDX3Y* (C8) |
| **Reported, never scored for a verdict** | `CONTRACTILE_ANNEX` (incl. *DES*, *RGS5*, *NOTCH3* — a pericyte/SMC contamination check on the `Myofibroblasts` label, caveating R1, R10, R11) · `CAF_ACTIVATION_ANNEX` (collagens, *TGFB1*) · `NORMAL_FIBRO` / `_ANNEX` · `SPP1_TAM_ANNEX` · `TREG_ANNEX` · `TCELL_CHECKPOINT_ANNEX` · `AMBIENT_IG`, `AMBIENT_HB` · `TGFB_RESPONSE` (receiver-side readout for Aim 3c; the one place 3c separates "ligand transcript present" from "pathway engaged"; `[CITATION NEEDED: a validated TGF-β response signature for human fibroblasts]`) |
| **Aim 3c** | `LR_FROZEN` — 8 pairs, below |

```
LR_FROZEN  SPP1-CD44, SPP1-(ITGAV+ITGB5), SPP1-(ITGAV+ITGB3), SPP1-(ITGA5+ITGB1),
           CXCL12-CXCR4, TGFB1-(TGFBR1+TGFBR2), IL1B-IL1R1, RARRES2-CMKLR1
```

- **Obligate complexes** (integrin αβ pairs, TGFBR1+TGFBR2): the receiver score is the **minimum** of the chains'
  log-normalised pseudobulk expression, scored only where **both** chains are detected. *ITGB1* is flagged as
  near-ubiquitous and any *ITGB1* result is reported with its detection fraction across all pseudobulks.
- **CCL17–CCR4 and CCL22–CCR4 are REMOVED**: *CCL17*/*CCL22* come mainly from mature *LAMP3*+/*CCR7*+ dendritic
  cells, which the Lee taxonomy's single merged `cDC` label cannot resolve, so the pairs could only have produced an
  uninformative near-zero score. **The DC→Treg recruitment route is not testable with this taxonomy**, stated as a
  gap in §7.6 3c and in the hypothesis ledger
  (`[CITATION NEEDED: cellular source of CCL17/CCL22 — Cheng 2021, Cell, PMID 33545035]`).
- *IG*/*TR* V(D)J gene families are excluded from every gene-set score and from DE interpretation unless the question
  is about plasma cells (`docs/domain-brief.md` artefact 3).
- **Gene-set scoring method, fixed once here (plan audit M-7):** every gene-set score is the **mean of per-gene
  z-scores computed across the samples being compared, within compartment**, on log1p-CP10K pseudobulk
  (`config: scoring.gene_set_score`). **Per-gene values are always reported alongside the score**; a score whose
  direction is carried by a single gene is flagged in the scorecard `notes`, and the score verdict and the per-gene
  table must agree in sign.
- Two method references remain unresolved and are listed for `literature-scout` (§11):
  `[CITATION NEEDED: van den Brink 2017, Nat Methods, doi:10.1038/nmeth.4437]` (dissociation-stress list) and
  `[CITATION NEEDED: Young & Behjati 2020, GigaScience]` (ambient RNA). No matching key exists in
  `refs/references.bib` at the time of writing, so **both lists are formally accepted as domain knowledge pending a
  verified citation** (§10 limitation 10, §14) — the lists are frozen either way and the acceptance means these two
  items no longer block the G1 gate.
  **Scope of "the samples being compared" (amendment 2).** The z-scores are computed across exactly the pseudobulks
  that enter the comparison the score is used for, each with ≥ 20 cells and from a sample with ≥ 200 cells:
  (a) paired tumour-vs-normal uses (C4, C6, the R3/R9 score HL, the stress covariate) — the case and control
  pseudobulks of the eligible pairs of that contrast; (b) within-sample population comparisons (C3, R2) — every
  eligible pseudobulk of the population and of its comparator/siblings across the samples in which that rule is
  evaluated (C3: every sample with ≥ 200 cells; R2: the matched samples). **Siblings** (C3, R5a) are the other
  `Cell_subtype` labels of the parent compartment **excluding** the excluded labels (`Unknown`, generic
  `Epithelial cells`, `Unspecified Plasma`) and the population's own constituent labels (KUL3 `SPP1+A`, `SPP1+B`),
  with a pseudobulk of ≥ 20 cells in that sample. A sample is C3-evaluable iff the population pseudobulk has
  ≥ 20 cells and at least one sibling qualifies; half 1 uses the maximum and half 2 the median of the qualifying
  siblings. R5a's "support genes elevated" reads this C3 quantity (§7.4.4 b).

### 7.2 Target-by-target specification

**Composition targets — R1, R4, R6, R7** (and R12 as the Aim-2 aggregate).

| Field | Specification |
|---|---|
| Unit | Patient |
| Numerator / denominator | R1: `Myofibroblasts` / `Stromal cells` · R4: `SPP1+` / `Myeloids` · R6: `Anti-inflammatory` and `Pro-inflammatory` / `Myeloids` · R7: `Regulatory T cells` / `T cells` (`config: populations`) |
| KUL3 `SPP1+` definition | **`SPP1+A` + `SPP1+B` pooled at the *cell* level before the denominator is formed** (not an average of two fractions). Each alone is a pre-specified sensitivity row, reported with median UMI per cell and `AMBIENT_EPI` score so that "A is the low-depth tail of B" is visible (domain review C3) |
| Inclusion | §6 thresholds: ≥ 20 parent cells; sample ≥ 200 cells; excluded labels out of numerator and denominator; **`n_used` ≥ 9 of 10** (counted after zero-in-both pairs are dropped) for an SMC verdict (7–8 → inconclusive by design) |
| Transform | `logit((k + 0.5) / (N + 1))`, k = subtype cells, N = parent cells. **Pairs with k = 0 in both members contribute a difference of exactly 0**, are counted in `n_pairs_zero_both` and are dropped by `zero_method="wilcox"`. Pairs with k = 0 in one member only are reported separately with both denominators shown |
| Primary test | Exact two-sided Wilcoxon signed-rank on the paired logit differences (`scipy.stats.wilcoxon(..., method="exact", zero_method="wilcox", alternative="two-sided")`). **Ties in \|Δ\| (possible from discrete counts) switch the test to the exact sign-flip permutation p on the observed ranks.** The realised n after zero-dropping is recorded and is what `p_min_attainable = 2/2^n` is computed from |
| Effect size and interval | **Hodges–Lehmann pseudomedian** with the **exact Walsh-average interval** at the smallest attainable level ≥ 0.95 (§3); `ci_level_exact` printed (0.9512 / 0.9609 / 0.9609 / 0.9531 / 0.9688 / 0.9375 at n_used = 10 / 9 / 8 / 7 / 6 / 5). Also reported: number of pairs with the predicted sign, raw difference in percentage points, per-pair logit SEs, per-sample parent-cell counts, and the **leave-one-patient-out range** of the estimate over the n refits (R1, R4, R7; reported, not a verdict rule) |
| Co-primary count model (**fitted for every composition target**) | **Binomial GLM on (k, N − k) with patient as a fixed effect** and `class` as the effect of interest — the stratified analogue of the paired test — `statsmodels.GLM(..., family=Binomial()).fit(scale="X2")` (quasi-binomial dispersion), Wald interval on the class log odds ratio with a **t(df_resid)** reference. **Zero-in-both pairs are dropped.** **Usable** iff `converged` is True, \|β_class\| < 10, and its SE is finite and < 5. **Fallback** if not usable: the **Mantel–Haenszel pooled odds ratio** over the informative pairs (`statsmodels.stats.contingency_tables.StratifiedTable`), whose sign is used for the sign-agreement rule and whose CMH p is reported; if the MH ratio is infinite (every informative pair has k = 0 in the same member) its sign is taken as that direction and the interval is reported as "not estimable". `count_model_used` (`glm_fixed` / `mh_fallback`) is a scorecard column. In R4-like synthetic data the fixed-effects fit was usable in **94.5 %** of runs and the MH ratio finite in the same share (`qc/stats-audit/plan_r2_sims.log` Part B). The beta-binomial model and `BinomialBayesMixedGLM` are **not used for decisions**; if reported at all they are a sensitivity row with their priors (`fe_p`, `vcp_p`) stated. **Sign agreement with the rank test is required for "reproduced"; disagreement → *inconclusive (transform-sensitive)*** |
| Precision-weighted estimate | Inverse-variance weighted paired estimate on the **pair difference**: `w = 1 / (v_T + v_N)` with `v = 1/(k + 0.5) + 1/(N − k + 0.5)` computed **per member** (round-2 Minor 2). Zero-in-both pairs are excluded, as from the rank test. Reported for every composition target. **A target whose sign is not stable across the rank, precision-weighted and count estimates → *inconclusive (estimator-sensitive)*** (plan audit M-3) |
| Sensitivity 1 | CLR-transformed fractions across all subtypes of the parent compartment, same paired test |
| Sensitivity 2 | BCa bootstrap median and CI (10,000 resamples) — reported, never a decision statistic |
| Sensitivity 3 | ≥ 50-parent-cell inclusion threshold |
| Sensitivity 4 | Excluded-label (`Unknown` etc.) cells **retained** in the denominator |
| Sensitivity 5 (secondary count-based) | `statsmodels` GEE, binomial family, logit link, `groups = Patient`, exchangeable correlation, **`cov_type="bias_reduced"` (Mancl–DeRouen-style small-sample correction) with a t(n_clusters − p) reference distribution**; over-dispersion reported. `statsmodels` GEE reports **z** statistics, so **the t reference must be applied in the script** (round-2 Minor 8), not read from the summary table. With 10 (KUL3: 5) clusters the sandwich estimator is below the usual 30–40-cluster rule of thumb, so GEE is secondary to the co-primary fixed-effects GLM and its known small-sample bias is stated in the table |
| Secondary (independent-sample) | **13 tumour-only patients (SMC11, SMC14–25) vs the 10 normals**, Mann–Whitney with Hodges–Lehmann shift and exact CI at the smallest attainable level ≥ 0.95 (the maximum attainable where none reaches it), printed in `ci_level_exact`; the 10 paired patients are not double-counted (`matched_pair_id` is used to exclude them). Descriptive support for the paired result, **never a verdict** |

**Expression targets — R2, R3, R5a, R5b, R8, R9.** Pseudobulk = **sum of raw UMI counts** over the cells of each
(patient × class × population) group, minimum **20 cells per pseudobulk** (50-cell sensitivity), groups below the
minimum dropped and listed. Fully specified for PyDESeq2 (plan audit M-6; `config: de`):

- Low-count filter first: genes with **≥ 10 counts in ≥ 5 samples**. **Size factors and dispersions are estimated on
  the full filtered gene matrix**, never on the gene set.
- **BH is then applied within the pre-specified (frozen) gene set only**, afterwards; each gene's rank in the full
  table is reported (`docs/analysis-conventions.md`).
- **`DeseqStats(cooks_filter=False)` and independent filtering disabled; `DeseqDataSet(refit_cooks=False)`** (Cook's
  *refitting* is a separate switch — round-2 Minor 8); any gene with NA statistics is listed by name (otherwise
  exactly the sparse genes of interest — *FOXP3*, *TGFB1*, *PDCD1* — can be silently removed). **Inference uses the
  unshrunken log2FC**; shrinkage, if shown at all, is for display only.
- A patient contributes only if **both** groups of the contrast pass the 20-cell minimum (the `~ patient + …` design
  is otherwise rank-deficient); **≥ 7 of 10 complete pairs** are required for an expression verdict, otherwise
  *inconclusive (underpowered)*. This 7/10 bar — not the 9/10 composition bar — is the expression bar, and
  `p_min_attainable` does not apply to a parametric Wald p and is printed as `NA`. The number of complete pairs is a
  scorecard column.
- **Stress-adjusted sensitivity (replaces the round-2 "stress-gene-excluded" version, which was close to a no-op
  because no target set contains a `DISSOC_STRESS` gene).** For every expression target, the same PyDESeq2 model with
  the sample's compartment-level `DISSOC_STRESS` score (centred) added as a continuous covariate,
  `~ patient + stress + class`, reported **unconditionally** beside the main analysis, whatever C4 returns.
  **The main analysis is the verdict of record and the only one contributing to the multiplicity family.** If the
  main verdict is *reproduced* and the stress-adjusted version does not meet the set rule, or reverses sign, where "reverses sign" means, for R3 and R9, that the mean of the stress-adjusted unshrunken log2FCs over the set genes with non-NA statistics is ≤ 0, and for R5b that the adjusted *SPP1* log2FC is ≤ 0 (amendment 2), the
  verdict becomes ***inconclusive (stress-sensitive)***. If the stress-adjusted model cannot be fitted, or returns NA
  for a gene the set rule needs, the stress-adjusted set rule is **not met** → *inconclusive (stress-sensitive)*.
  The adjusted model can absorb genuine biology where stress tracks tissue type; this is stated with the result.

| Target | Groups and design | Statement and decision |
|---|---|---|
| **R2** (annotation sanity) | `Myofibroblasts` vs **pooled `Stromal 1` + `Stromal 2` + `Stromal 3` only**, paired by patient: `~ sample + population` (the pairing unit is the sample, because both the tumour and the normal sample of each matched patient contribute; amendment 2) | `CONTRACTILE_PRIMARY` and `ECM_CORE` scores higher in myofibroblasts in **≥ 8 of 10 SMC matched pairs** (the comparison is within sample, so both the 10 tumours and the 10 normals of the matched set contribute; a patient **supports iff** its tumour sample supports, and the normal-sample support count is reported beside it; an unevaluable tumour sample (< 20 cells in either population) counts as not supporting; the 13 tumour-only patients are a descriptive annex) and **≥ 4 of 5 KUL3 core samples**. Pericytes, smooth muscle, endothelial and glial labels are excluded from the comparator and *ACTG2*/*MYH11* are unscored, because both would read out smooth-muscle content rather than myofibroblast identity. **The annex (*ACTG2*, *MYH11*, *DES*, *RGS5*, *NOTCH3*) is read as a pericyte/smooth-muscle contamination check: elevation of these in `Myofibroblasts` is reported as a caveat on R1, R10 and R11** |
| **R3** | All `Stromal cells` pooled per sample, tumour vs matched normal, `~ patient + class` on the usable pairs | `CAF_ACTIVATION` (*FAP*, *POSTN*, *CTHRC1*, *INHBA*, *MMP11*) up in tumour; per-gene BH within the 5-gene set; verdict = reproduced if **≥ 3/5 up at BH q < 0.05 with no gene significantly down**. *TGFB1*, *COL1A1* and *COL1A2* are reported **in the annex only**: they are pan-fibroblast / myeloid-dominated genes and cannot separate activation from fibroblast mass or ambient collagen. `CAF_ACTIVATION_ANNEX` and `NORMAL_FIBRO` reported as an annex |
| **R5a** (annotation sanity) | `SPP1+` vs other myeloid subtypes, paired `~ patient + population` | *SPP1* highest in `SPP1+` among myeloid subtypes in **≥ 8 of 10 SMC matched pairs** (same counting rule as R2; **≥ 4 of 5 KUL3 core samples**) **and** `SPP1_TAM_CORE` support genes (*TREM2*, *APOC1*, *APOE*) elevated — defined as: the mean z-score of *TREM2*, *APOE*, *APOC1* in `SPP1+` is **≥ the median of the sibling myeloid subtypes in the same sample** (the C3 half-2 quantity), required in the same supporting pairs — *SPP1* alone is not sufficient (C3). *APOE* is the weakest of the four (also a normal-fibroblast and resident-macrophage gene); *TREM2* and *APOC1* carry most of the specificity [`qi2022fap`; `bill2023cxcl9spp1`] |
| **R5b** | All `Myeloids` per sample, tumour vs matched normal, `~ patient + class` | *SPP1* up in tumour myeloid pseudobulk |
| **R8** (annotation sanity) | `Regulatory T cells` vs other T-cell subtypes, paired `~ sample + population` (the pairing unit is the sample, because both the tumour and the normal sample of each matched patient contribute; amendment 2), on the same sample set as R2 (the 10 matched patients' tumour and normal samples); a "complete pair" = a sample with both Treg and comparator pseudobulks ≥ 20 cells, and ≥ 7 are required | `TREG_CANONICAL` (6 genes incl. *IKZF2*) up in Tregs; verdict = **≥ 4/6 up at BH q < 0.05, of which at least one of *FOXP3* or *IKZF2***. *FOXP3* is expected to be sparsely detected, so its individual failure alone is not counted against the target, but the set cannot pass on activation-inducible genes only |
| **R9** | All `T cells` per sample; **and the same restricted to `CD8+ T cells`**; and the all-T version with `Regulatory T cells` removed; each `~ patient + class` | `TCELL_CHECKPOINT` up in tumour. **The verdict is taken from the `CD8+ T cells` version** (the established biology is exhaustion in CD8 T cells [`zhang2018tcell`]; the Treg-removed all-T version still contains activated CD4 and Tfh), with the two all-T versions reported beside it. Per `docs/analysis-conventions.md`, the aggregate change is **decomposed into proportion shift vs within-population change**: the subtype composition of the T-cell pseudobulk per sample is reported alongside the gene effects |

**Correlation targets — R10, R11** (SMC tumours, n = 23; KUL3 descriptive only, n = 5–6).

- R10: Spearman ρ between myofibroblast-of-stromal and Treg-of-T fractions across the SMC tumours (predicted ρ > 0).
- R11: Spearman ρ between SPP1+-of-myeloid and myofibroblast-of-stromal fractions (predicted ρ > 0).
- **Usable tumours.** `n_used` = SMC tumours passing **both** parent-compartment thresholds; **≥ 20 of 23 required**,
  otherwise the target is *inconclusive (underpowered by design)*.
- **Decision statistic: a two-sided Monte-Carlo permutation p of Spearman ρ**, `B = 10,000` permutations,
  `p = (b + 1) / (B + 1)`, seed `20240101` (`config: stats.spearman`). **Two-sided** is defined as
  `b = #{permutations with |ρ*| ≥ |ρ_obs|}`, with the tumour labels of one fraction permuted (Spearman on average
  ranks for ties). A Clopper–Pearson 95 % interval for b/B is reported beside each permutation p (optional item O4 of
  `docs/stats-audit/plan-round-3.md`; never a verdict input). The bootstrap 95 % CI (10,000 resamples) is
  reported but **is never used for any verdict**. Samples below the parent-cell threshold are excluded; n is on every
  figure.
- **Numeric gate for R11.** Before R11 is interpreted as a test of `qi2022fap`, the gate **passes iff *FAP*
  log1p-CP10K pseudobulk expression in `Myofibroblasts` exceeds that in the pooled `Stromal 1/2/3` comparator in
  **≥ 2/3 of the tumours** having both pseudobulks** ("having both pseudobulks" = both groups ≥ 20 cells, in tumours with ≥ 200 cells; amendment 2), evaluated as the exact integer rule `3 * n_pass >= 2 * n_both`
  (n_both = tumours having both pseudobulks; n_pass = those where the myofibroblast value is higher). **If *FAP* is
  detected (≥ 1 *FAP* UMI in the myofibroblast pseudobulk) in fewer than half of the myofibroblast
  pseudobulks, the same ≥ 2/3 rule is evaluated on the `CAF_ACTIVATION` set score instead and the substitution is
  recorded in §14** (*FAP* is sparsely captured in 3' data). If the gate fails, R11's verdict is
  ***not testable as a test of `qi2022fap`*** and it stays a descriptive Lee-label correlation — **it does not leave
  the family**: m stays 8 and R11 enters the BH computation with p = 1 (§7.3).
- Noted in advance: with n = 23, a two-sided Spearman p < 0.05 requires **|ρ| ≥ ~0.42**; a null result is not
  evidence of no association.

**R6 — status.** `Anti-inflammatory` does **not exist** in the SMC annotation. R6 is **`not testable` in SMC** and
sits in the **exploratory family**, examined in KUL3 only (n = 5 core-vs-normal pairs) with its own interval. Its
original confidence was already "low" (figure title only), and a failure must not be counted against the paper.
M1/M2 language is not used anywhere: "pro-/anti-inflammatory" is a label, not a polarity.

**R12** is not an independent test: it is the Aim-2 consistency rule applied to R1, R4 and R7, reported as one
scorecard row summarising sign agreement between cohorts.

### 7.3 Multiple-testing families

1. **Confirmatory reproduction family:** **R1, R3, R4, R5b, R7, R9, R10, R11 — m = 8** → BH-FDR at q < 0.05 within
   the family. **The family is computed for SMC only**; KUL3 carries no q column and no significance criterion
   anywhere (§7.5, round-2 Minor 4). Gene-level tests inside R3, R9 get BH within their gene set first; the target
   then contributes **one** representative p (its decision statistic) to the family. BH threshold at rank 1 is
   therefore **0.05/8 = 0.00625**. **The family p contributed by each target is named once, here:**

   | Target | Family p contributed |
   |---|---|
   | R1, R4, R7 | exact two-sided Wilcoxon signed-rank p on the paired logit differences |
   | R5b | the *SPP1* PyDESeq2 Wald p (`class` coefficient) |
   | R3, R9 | the **Simes combination** of the target's within-set Wald p-values (Simes p ≤ α iff within-set BH rejects at least one gene, so this agrees with the set rule). For R9 the p comes from the `CD8+ T cells` version, which carries the verdict |
   | R10, R11 | the two-sided Monte-Carlo permutation p of Spearman ρ |

   **m is fixed at 8.** A target with no computable test — *not testable*, fewer than 7 complete pairs, or the R11
   gate failed — **enters the BH computation with p = 1** and does not change the other targets' thresholds; a target
   that is *inconclusive by design* but was nevertheless tested enters with its computed p. **R10/R11:** at
   n_used < 20 the permutation p is still computed and reported and **enters the BH computation with its computed p**
   (the target is inconclusive by design but tested). Only an R11 gate failure enters with p = 1.
2. **Annotation-sanity family (not evidence about the paper): R2, R5a, R8 — m = 3.** R2 and R5a decide by per-patient
   counts and produce **no p at all**, so **no family-level BH is applied to this family**; R8's BH is applied
   **within its 6-gene set**, and that within-set BH is the only multiplicity correction these three rows receive.
   These rows were removed from the confirmatory family because they are near-certain positives that would
   occupy ranks 1–3 and raise the BH threshold for the scientific targets (plan audit C-3.2). **No count of
   "reproduced" targets anywhere in the outputs may include annotation-sanity rows**; their verdicts use the
   vocabulary ***label-consistent / label-inconsistent / not testable***, never *reproduced*.
3. **Exploratory family (separate, never mixed):** BH is applied **within Aim 3's four analyses only**.
   **R6, every sensitivity row and every annex are reported with nominal p only** (no q, no BH), labelled exploratory
   in the table and in prose. The descriptive positive controls of §7.0 carry **no verdict and no entry in any
   multiplicity family**. `config: stats.spearman.ci_used_for_verdict: false` refers to the **R10/R11 verdicts only**;
   Aim 3a legitimately uses its bootstrap CI as part of its exploratory "support" criterion (§7.6 3a).
4. **Attainability is printed per row.** `p_min_attainable = 2/2^n_used` is computed from `n_used` (**after
   zero-dropping**), not from the design n, and the family's rank-1 BH threshold (0.05/m) is printed beside it.
   Reference values: n_used = 10 → 0.00195, 9 → 0.0039, 8 → 0.0078, 7 → 0.0156, 6 → 0.03125, 5 → 0.0625.
   **The attainability screen is `p_min_attainable > 0.05/m` (= 0.00625 at m = 8), which coincides with
   `n_used ≤ 8`** — not the round-2 "> 0.05" screen, which let an n_used = 8 target through although it cannot reach
   BH rank 1 on its own. A target failing the screen cannot be "reproduced" and is pre-declared *inconclusive
   (underpowered by design)* irrespective of its p-value, so that verdict never depends on the rest of the family.
   KUL3 core-vs-normal (n = 5) cannot reach p < 0.05 at all and is judged by §7.5.

### 7.4 Decision rules (written into the scorecard generator)

Every confirmatory target belongs to exactly one of the three groups below. **Within each group the verdict is the
first matching row of an explicit precedence list, so every possible outcome yields exactly one verdict.** The
scorecard generator carries a unit test asserting one verdict per row over a synthetic grid (n_used 6–10, p and q on
both sides of 0.05, intervals on both sides of 0 and of ±0.5, count-model usable and not, count-model and
precision-weighted estimates of exactly 0). **For all four lists, an estimate of exactly 0 has no sign.**
"Exactly 0" means |estimate| ≤ 1e-8, so that floating-point residue of a model fit cannot acquire a sign.
`n_used` is the number of non-zero paired differences (the realised n of the signed-rank test); it equals
inclusion-passing pairs minus zero-in-both pairs except when a pair with non-zero counts has an exactly zero
difference, which is also dropped by `zero_method="wilcox"` and counted in `n_pairs_zero_diff_nonzero_counts`.
The count model and the precision-weighted estimate drop zero-in-both pairs only (amendment 2).

#### 7.4.1 Composition targets (R1, R4, R7)

Let Δ be the primary effect (HL pseudomedian) with its exact Walsh-average interval, and let the **minimal
interesting effect** be **|Δ_logit| = 0.5** (≈ 1.65-fold change in odds). **`n_used`** = pairs passing the §6
inclusion thresholds **minus zero-in-both pairs**; the 9/10 bar, `p_min_attainable` and `ci_level_exact` all use
`n_used`. The attainability screen is **`p_min_attainable > 0.05/m`** (= 0.00625 at m = 8), which coincides with
`n_used ≤ 8`. **An estimate exactly equal to 0 has no sign and fails any sign-agreement requirement.**

**Verdicts are assigned by the first matching row, in this order:**

| # | Verdict | Rule |
|---|---|---|
| 1 | **not testable** | The label or the required variable is absent in that cohort (R6 in SMC), or C5 fails |
| 2 | **inconclusive (underpowered by design)** | `n_used < 9` (equivalently `p_min_attainable > 0.05/m`) |
| 3 | **inconclusive (control failed)** | C2 failed for the compartment, or C8 failed (a pair still discordant after re-derivation is not dropped; §7.0 C8). (**C4 is not a gating control for verdicts**; C1 and C6 stop everything, so no verdict is written at all) |
| 4 | **reproduced** | Predicted direction **and** BH q < 0.05 in the confirmatory family **and** the exact interval excludes 0 **and** the rank, precision-weighted and count estimates agree in sign. If the exact interval lies inside (0, 0.5), `notes` carries "effect below the minimal interesting effect" (the verdict is unchanged) |
| 5 | **inconclusive (transform-sensitive)** / **inconclusive (estimator-sensitive)** | The conditions of row 4 or of row 6(b) are met **except** that a sign **fails to agree** with the sign of HL (disagreeing, or an estimate of exactly 0, including an MH estimate with equal numerator and denominator): *transform-sensitive* if the **count model** fails to agree; *estimator-sensitive* if only the **precision-weighted** estimate fails to agree. If both fail to agree, *transform-sensitive* takes precedence |
| 6 | **not reproduced** | (a) The exact interval lies **entirely inside (−0.5, +0.5)**, **or** (b) the interval excludes 0 in the **opposite** direction with all three estimates agreeing in sign |
| 7 | **inconclusive (nominal only)** | The interval excludes 0 in the predicted direction but **q ≥ 0.05** — a nominal result that does not survive the family's BH correction. Reported as a non-result, never as partial support |
| 8 | **inconclusive (underpowered)** | **Everything else** (typically: the interval contains 0 **and** extends beyond (−0.5, +0.5) on at least one side) |

*Stated in advance:* at n = 10 with a between-patient SD of ~1 logit the exact interval is about **1.4 logit** wide
(`plan_r1_sims.log` §3), so row 6(a) will **rarely fire** and a non-significant target will usually be
*inconclusive*. The 0.5 floor is therefore **stated but rarely operative**; the frequency of "inconclusive" is a
property of the sample size and must not be read as evasion.

#### 7.4.2 Expression targets (R3, R5b, R9)

Decision statistic per gene: the PyDESeq2 Wald test of the `class` coefficient (tumour vs normal), **unshrunken
log2FC**, two-sided. The family p contributed to the m = 8 BH is as named in §7.3 (R5b: the *SPP1* Wald p; R3 and R9:
the Simes combination of the within-set Wald p-values). **Complete-pair bar: ≥ 7 of 10** (the 9/10 composition bar
does not apply); `p_min_attainable` is printed as `NA`.

A set gene with NA statistics (filtered by the low-count rule or not estimable) **enters the within-set BH and the
Simes combination with p = 1, and k is the full set size** (5 for R3, 3 for R9). It counts as neither up nor down for
the set rule and has no interval, so the ±0.585 clause cannot hold. If *SPP1* is NA, R5b enters the family with
p = 1.

**First matching row, in this order** (rows 2 and 7 share a label; `verdict_rule_id` distinguishes them as
`7.4.2-2` and `7.4.2-7`)**:**

| # | Verdict | Rule |
|---|---|---|
| 1 | **not testable** | The population or comparator is absent, or C5 fails |
| 2 | **inconclusive (underpowered)** | Fewer than **7 complete pairs** |
| 3 | **inconclusive (control failed)** | C2 failed for the compartment, or C8 failed, or C3 failed for `SPP1+` (R5b only) |
| 4 | **reproduced** | Family q < 0.05 **and** the set rule is met — **R3**: ≥ 3 of 5 up at within-set BH q < 0.05 with no gene significantly down; **R9**: ≥ 2 of 3 up at within-set BH q < 0.05 with no gene significantly down (the `TCELL_CHECKPOINT` set has three genes, so the default ≥ 3/5 rule does not apply); **R5b**: *SPP1* log2FC > 0 — **and**, for R3/R9, the paired HL estimate of the gene-set score (§7.1) has the same sign as the predicted (positive) direction |
| 5 | **inconclusive (stress-sensitive)** | Row 4 is met in the main analysis but the **stress-adjusted** model (`~ patient + stress + class`, §7.2) does not meet the set rule or reverses sign. For R5b, "does not meet the set rule" means adjusted *SPP1* log2FC ≤ 0. If the stress-adjusted model cannot be fitted, or returns NA for a gene the set rule needs, the stress-adjusted set rule is **not met**. **The main analysis remains the verdict of record for the family p; this label is the only route by which dissociation stress changes a verdict** |
| 6 | **not reproduced** | At least half of the set's genes (R5b: *SPP1*) — R5b's set is {*SPP1*}, so its within-set BH q equals the raw Wald p — are significantly **down** at within-set BH q < 0.05, **or** every set gene's 95 % Wald interval on log2FC lies entirely inside **(−0.585, +0.585)** (= ±log2 1.5, the expression analogue of the 0.5-logit floor) |
| 7 | **inconclusive (underpowered)** | Anything else |

The scorecard `effect` / `ci_low` / `ci_high` columns carry, for R3 and R9, the gene-set score's HL estimate and exact
interval (descriptive only), and for R5b the *SPP1* log2FC with its Wald interval.

#### 7.4.3 Correlation targets (R10, R11)

`n_used` = SMC tumours passing **both** parent-compartment thresholds. Decision statistic: the two-sided Monte-Carlo
permutation p of Spearman ρ, **B = 10,000**, `p = (b + 1)/(B + 1)` with `b = #{permutations with |ρ*| ≥ |ρ_obs|}`
(tumour labels of one fraction permuted; average ranks for ties; §7.2), seed `20240101`.

**First matching row, in this order:**

| # | Verdict | Rule |
|---|---|---|
| 1 | **not testable as a test of `qi2022fap`** (R11 only) | The numeric R11 *FAP* gate of §7.2 fails. R11 stays in the family with p = 1 and is reported as a descriptive Lee-label correlation |
| 2 | **inconclusive (underpowered by design)** | `n_used < 20` of 23. At n_used < 20 the permutation p is still computed and reported and **enters the BH computation with its computed p** (the target is inconclusive by design but tested). Only an R11 gate failure enters with p = 1 |
| 3 | **inconclusive (control failed)** | C2 failed for either parent compartment, so one of the two fractions is not interpretable |
| 4 | **reproduced** | ρ > 0 **and** family q < 0.05 |
| 5 | **not reproduced** | ρ < 0 **and** permutation p < 0.05 (association in the opposite direction). **There is no equivalence branch**, because no interval is used for a correlation verdict |
| 6 | **inconclusive (underpowered)** | Anything else |

#### 7.4.4 Annotation-sanity targets (R2, R5a, R8)

These use a **separate vocabulary and never the word "reproduced"**, carry no q from a family-level BH (§7.3 item 2),
and are excluded from every count of reproduced targets. **First matching row:**

| # | Verdict | Rule |
|---|---|---|
| 1 | **not testable** | The label or the comparator is absent in that cohort, or C5 fails, or (R8) fewer than 7 complete pairs, or (R5a) C3 failed for `SPP1+` |
| 2 | **label-consistent** | The §7.2 set rule is met: **R2** — both `CONTRACTILE_PRIMARY` and `ECM_CORE` higher in myofibroblasts in ≥ 8 of 10 SMC matched pairs (≥ 4 of 5 KUL3 core samples); **R5a** — *SPP1* highest in `SPP1+` in ≥ 8 of 10 SMC matched pairs (≥ 4 of 5 KUL3 core) **and** the support genes elevated; **R8** — ≥ 4 of 6 `TREG_CANONICAL` genes up at within-set BH q < 0.05, of which at least one of *FOXP3* or *IKZF2* |
| 3 | **label-inconsistent** | The rule is not met **and** the direction is against the label's definition: R2/R5a — the score/gene is *lower* in the labelled population in a majority of the contributing samples; R8 — at least two `TREG_CANONICAL` genes significantly **down** at within-set BH q < 0.05 |
| 4 | **label-unclear** | The rule is not met and the direction is **not** against the label (e.g. 5–7 of 10 supporting pairs, or no gene significant in either direction). This is the round-2 gap: a sanity target that neither confirms nor contradicts its label |

**Counting rules (plan audit round 3, C11).** (a) R2/R5a: a patient **supports iff** its tumour sample supports; the
normal-sample support count is reported beside it. An unevaluable tumour sample (< 20 cells in either population)
counts as not supporting. "Contributing samples" in row 3 = evaluable tumour samples. (b) R5a "support genes
elevated" = the mean z-score of *TREM2*, *APOE*, *APOC1* in `SPP1+` is **≥ the median of the sibling myeloid subtypes
in the same sample** (the C3 half-2 quantity), required in the same supporting pairs. (c) R8 uses the same sample set
as R2 (the 10 matched patients' tumour and normal samples). A "complete pair" = a sample with both Treg and
comparator pseudobulks ≥ 20 cells, and ≥ 7 are required. (e) The annotation vocabulary has no *control failed*
label: R5a under a C3 failure for `SPP1+` is *not testable* (row 1). None of these rows enters a confirmatory count.

In KUL3 these rows are computed and reported with their counts, but the **validation-cohort bar is the same ≥ 4 of 5
core samples** and no significance criterion is applied (§7.5). (d) **R8 in KUL3:** a core sample supports if ≥ 4 of
6 `TREG_CANONICAL` genes are higher (log1p-CP10K) in Tregs than in the comparator, including *FOXP3* or *IKZF2*;
label-consistent at ≥ 4 of 5. No significance criterion.

Each confirmatory row also carries the **target's confidence from `docs/reproduction-targets.md`** (high / medium / low) so that a
reader can see that a "not reproduced" verdict on a low-confidence row is evidence about *our reading of the paper*
as much as about the data.

### 7.5 Aim 2 — consistency rules (KUL3). No verdict, no test, and the word "replicated" is not used

Because n = 5–6 admits **no test at the 0.05 level**, Aim 2 is a **consistency check** and is reported as such in
every table, figure and sentence. There is **no significance criterion anywhere in KUL3**, and no interval alone is
allowed to act as one (plan audit C-2.3).

- **Primary contrast: tumour core vs matched normal** (n = 5 pairs after the KUL31-T exclusion).
  **Secondary: border vs matched normal** (n = 6). **Core and border are never pooled.**
- **Directionally consistent** = the KUL3 point estimate has the **same sign** as SMC **and** its exact interval
  overlaps the SMC interval. Reported with both intervals; the interval's relation to 0 is shown but is not a
  criterion.
- **Not consistent** = opposite sign with non-overlapping intervals.
- **Inconclusive** = anything else (same sign, non-overlapping intervals; or opposite sign with overlap). **A KUL3 or
  SMC point estimate of exactly 0 has no sign and maps to *inconclusive*.**
- **Not testable** = label missing, sample thresholds unmet, or `n_used ≤ 4` after zero-dropping (no useful exact
  interval exists; §3).
- **Expression targets (amendment 2).** The label is computed on the scorecard effect and interval: R3/R9 — gene-set
  score HL with exact Walsh interval (z units standardised within each cohort, so interval overlap is a heuristic
  and is reported as such); R5b — *SPP1* log2FC with its Wald 95 % interval, named in `effect_measure`. It requires
  all 5 core (all 6 border) complete pairs; otherwise *not testable*.
- **R12** reports "k of 3" = the number of R1, R4, R7 whose primary-contrast label is *directionally consistent*,
  with the three labels listed; it has no label of its own.
- **R10/R11 have no exact interval. KUL3 reports ρ (n = 5–6) descriptively and no consistency label is computed**
  (consistent with §7.2 "KUL3 descriptive only").
- **If the SMC verdict is *not testable* or *inconclusive (underpowered by design)*, the KUL3 consistency label is
  still computed and reported** as a descriptive row, with a note that it has no SMC counterpart to be consistent
  with.
- Cohort-difference language is forbidden: SMC and KUL3 differ by country, centre, handling and batch
  simultaneously, so a discordance can never be attributed to biology.

### 7.6 Aim 3 — closed list of exactly four exploratory analyses

Everything here is labelled **hypothesis**. No sentence may state a mechanism, an interaction, a recruitment event or
a discovery. Novelty is claimed only where `refs/literature-review.md` §5 marks the question open, and even there the
wording is "not tested in these cohorts with these labels" (see §2 on `pelka2021hubs`).

**3a. Patient-level three-way association across the 23 SMC tumours** (open question 1).
Variables: logit myofibroblast-of-stromal, logit SPP1+-of-myeloid, logit Treg-of-T, one value per tumour.
Method: pairwise Spearman with bootstrap CI and exact-permutation p; **partial Spearman** of each pair adjusting for
the third variable, for **log(parent compartment cells)**, **log(total cells)**, the **per-compartment `Unknown`
percentage** and **`frac_epithelial`** (`config: aim3.aim3a_covariates`), with ρ reported **before and after**
adjustment; leave-one-patient-out recomputation of every ρ (range over the 23 refits); sign consistency in KUL3 core
samples (n ≤ 6, descriptive).
*Artefact position:* the three fractions have three different denominators, so they do not share a simplex; what
remains is sample-level yield (log total/parent cells), annotation-failure and doublet rate — which move all three
the same way and exactly mimic the hypothesis (the `Unknown` covariate addresses the first; per-cell doublet scores
do not exist for inherited labels and stay a limitation) — the within-compartment constraint, and tumour purity.
*Would support (plan audit M-10):* positive partial ρ for all three pairs, **each partial ρ's bootstrap CI excluding
0** (the §7.3 "CI never decides a verdict" flag is scoped to R10/R11 and does not forbid this exploratory use),
**and** the leave-one-out range staying on one side of 0, with the same sign in KUL3; otherwise the ledger row is
*inconclusive*. **No multiplicity correction makes an n = 23 partial correlation confirmatory — the row is
exploratory in every output.** *Would contradict:* a sign that flips when any single patient is dropped, or an
association that vanishes after adjustment. *Alternatives:* dissociation quality; annotation-failure rate; purity;
unmeasured stage/MSI. *Discriminating experiment:* spatial transcriptomics or multiplex IHC scoring triads per
field, plus an independent cohort with harmonised annotation.

**3b. Normal → border → core ordered trend in KUL3** (open question 3). The three fractions per patient across the
three classes; **descriptive with n = 5 complete triples after the KUL31-T exclusion** (KUL31 shown descriptively
with its counts) — per-patient line plots plus the number of patients showing a monotone ordering; **Page's L trend test — the one
named test, chosen because the three classes are repeated ordered measurements on the same patient** — reported
**with its minimum attainable p at n = 5** and treated as a summary statistic, not as
evidence. *Would support:* a monotone normal < border < core ordering in **≥ 4 of 5** patients for a given
population. *Would contradict:* no consistent ordering, or border > core. *Alternatives:* border is a sampling
category, not a pathologist-defined invasive front, and a monotone ordering can be produced simply by how much
tumour tissue each border piece contained — therefore **each border sample's malignant-epithelial share and
`COLONOCYTE_TERMINAL` score are reported alongside the three fractions**, so a reader can see whether "border"
behaves as a dose of tumour content rather than as a zone (`docs/domain-brief.md` artefact 5).
*Discriminating experiment:* spatially resolved sampling with a pathologist-defined invasive front.

**3c. Candidate ligand–receptor co-occurrence on the frozen `LR_FROZEN` list (8 pairs)** (open question 2).
Per patient and class, score each ordered (sender, receiver) pair among `Myofibroblasts`, `SPP1+`,
`Regulatory T cells` as the **minimum** of the z-scored log-normalised pseudobulk ligand expression in the sender and
receptor expression in the receiver; **obligate complexes use the minimum over their chains and are scored only where
all chains are detected**; paired tumour vs normal comparison with the §7.2 composition machinery; both populations
must pass the ≥ 20-cell pseudobulk minimum **in the same sample** for that sample to contribute.
For **CXCL12–CXCR4** the sender set additionally includes pooled `Stromal 1/2/3` and **both rows are reported** (in
colon, *CXCL12* marks specific fibroblast populations rather than the contractile state; D3). For
**TGFB1–(TGFBR1+TGFBR2)** the `TGFB_RESPONSE` annex score in the receiver is reported beside the ligand-transcript
score, because TGF-β1 is secreted latent and activated post-translationally. Because a minimum of two expression
values tracks pseudobulk depth, the score is also reported **after regressing out log(cells in sender) and
log(cells in receiver)**, against the cell counts of each contributing pseudobulk, and against a **permutation null
that shuffles sender/receiver population labels within sample** (10,000 permutations).
Reported as **expression co-occurrence, explicitly not signalling**: dissociated data carry no spatial information
and published tools' output depends heavily on the chosen resource [`armingol2021deciphering`; `dimitrov2022liana`;
`efremova2020cellphonedb`; `jin2021cellchat`]. No database-wide screen is run. **The DC→Treg route
(CCL17/CCL22–CCR4) is not testable with this taxonomy (§7.1); its absence is a gap, not a negative result.**
*Would support:* a pair whose score rises in tumour in **≥ 8 of 10 SMC pairs and ≥ 4 of 5 KUL3 core pairs** and
survives the depth adjustment and the permutation null. *Would contradict:* a score driven by one population's
abundance alone, or present where the two populations do not co-occur. *Alternatives:* ambient RNA (especially
*SPP1*); pseudobulk depth; transcript ≠ protein ≠ active ligand; **and, for IL1B–IL1R1, dissociation-induced *IL1B* —
this pair is read only with the myeloid C4 score and is inconclusive if `c4_flag` is TRUE in `Myeloids`** (the one
exploratory place a C4 flag has a consequence; it is not a confirmatory verdict).
*Discriminating experiment:* spatial or imaging proximity plus co-culture with SPP1 or TGF-β blockade.

**3d. Optional: independent re-clustering of one compartment as a label-robustness sensitivity** (open question 4),
**only if memory allows** and only for the stromal compartment (~5,900 cells in SMC). Leiden clustering,
marker-based matching to the authors' labels, recomputation of R1 under the re-derived myofibroblast label.
**`DISSOC_STRESS`, cell-cycle genes and the *IG*/*TR* families are excluded from HVG selection, and the result is
reported at two resolutions (0.4, 0.8)**, because the myofibroblast/pericyte boundary is where resolution choice
bites. A *sensitivity analysis* only (PI decision): it may never replace the author labels in Aims 1–2, and if it
does not fit in RAM it is dropped and recorded as dropped. *Would support:* R1's verdict unchanged under a
re-derived label. *Would contradict:* the verdict depends on the label definition — consistent with `qi2022fap`'s
MFAP5+ observation and itself a useful negative result.

**Hypothesis ledger.** `results/summary/aim-3.md` ends with one table: hypothesis · prior art (bib key) · verdict
(support / contradict / inconclusive) · effect with interval · main alternative explanations · discriminating
experiment · "mechanism established: NO" in every row.

---

## 8. Power / sample size reasoning

No new data can be collected, so this is a *feasibility-of-inference* statement, not a sample-size calculation. The
table below replaces round 1's single optimistic figure and is taken from the auditor's simulation
(`qc/stats-audit/plan_r1_sims.py`, log §1–§4, seed 20240101; synthetic data only).

**Power of the exact two-sided signed-rank test, n = 10 pairs, true shift 1 logit, between-patient SD = 1**

| Scenario | α = 0.05 | α = 0.05/m (worst case) | P(p ≤ 0.00195) |
|---|---|---|---|
| No measurement noise (idealised) | **0.785** | 0.288 | 0.175 |
| + binomial noise, N_normal = 37, N_tumour = 300, p₀ = 0.05 | **0.505** | 0.117 | 0.067 |
| + binomial noise, N_normal = 20, N_tumour = 300, p₀ = 0.05 | **0.345** | 0.065 | 0.037 |

Idealised power at other SDs: SD = 0.5 → 0.999; SD = 1.5 → 0.454; SD = 2.0 → 0.281. Sampling SE of the empirical
logit at a true fraction of 5 %: **0.85 at N = 20, 0.67 at N = 37, 0.26 at N = 300** — for R4 roughly half the
variance of each paired difference is sampling noise, not biology.

- **R4 in SMC is pre-declared power-limited.** The SMC normal myeloid compartment holds ~369 cells over 10 samples
  (~37/sample); unless the true shift exceeds ~2 logit the expected verdict is *inconclusive (underpowered)*. The
  literature shift (`qi2022fap`, ~11.6 % vs ~0.68 %) is larger, so **R4 is informative only for an effect of that
  magnitude; anything smaller is not detectable here and will not be reported as absence** — hence the 20-cell
  threshold with 50 as a sensitivity.
- **Exact-interval width** at n = 10, SD = 1 is a median **1.39 logit** (BCa 1.43, coverage 0.927 vs 0.945), so an
  interval narrow enough to sit inside ±0.5 essentially cannot occur (§7.4.1 row 6a).
- **n = 5–6 KUL3 pairs.** Exact signed-rank cannot go below 0.031 (n = 6) or 0.0625 (n = 5): KUL3 cannot produce a
  significant core-vs-normal result under any effect size, which is why §7.5 is consistency-only.
- **Correlation targets.** At the 20-of-23 bar, p < 0.05 needs |ρ| ≳ 0.45 (0.42 at 23), and the CI on ρ is ~±0.4
  wide, so only strong associations are detectable and Aim 3a's partial correlations are frankly underpowered.
- **Honest summary.** Aim 1 is adequately powered only for large composition shifts and for the annotation-sanity
  targets (which are not evidence about the paper); Aim 2 is a consistency check; Aim 3 is hypothesis-generating.
  *Inconclusive* is an expected outcome for several rows, and the plan makes that visible rather than hiding it
  behind a null.

---

## 9. Risks, kill criteria and pivots

| # | Risk | Kill criterion / go–no-go | Pivot |
|---|---|---|---|
| 1 | A **STOP** control fails: label join / cell totals (C1), colonocyte positive control (C6, `n_pairs_down ≤ 7`), or pair identity (C8) | **STOP all biology** before any verdict | C1 → re-download and re-derive the join; C6 → treat as a condition-mapping or pipeline error, re-check `Class`, and report a failed reproduction attempt if unresolved; C8 → re-derive the pairing from the annotation table; a pair that remains discordant **is not dropped** and every paired target (composition and expression) receives *inconclusive (control failed)* under §7.4.1 row 3 / §7.4.2 row 3 (a sensitivity analysis without the pair may be reported with nominal p only; §7.0 C8) |
| 2 | Compartment marker sanity C2 fails for stromal, myeloid or T cells | **STOP** for that compartment; its targets become *inconclusive (control failed)* (§7.4) | Report the compartment as not analysable with inherited labels |
| 3 | A **non-gating** control fires: C4 flags a compartment, C3 fails for a population, or C7 shows no arm deviation | Not a stop and **no verdict changes** for C4 or C7; C3 blocks expression claims for that population (R5b → *inconclusive (control failed)*; R5a → *not testable*; affected Aim 3c rows descriptive) | Print `c4_flag` / the C3 and C7 columns beside every affected row; stress changes a verdict only via *inconclusive (stress-sensitive)* (§7.4.2) |
| 4 | The count model fails to converge or separates (likely for R4) | Not a stop | Mantel–Haenszel fallback with `count_model_used = mh_fallback`; if the MH ratio is infinite the interval is "not estimable" and only the sign is used (§7.2) |
| 5 | Too few usable pairs after thresholds (`n_used < 9` in SMC) | Target → *inconclusive (underpowered by design)*; **not** a quiet drop | Report the pair counts prominently; the 13-vs-10 unpaired secondary is the only available descriptive |
| 8 | Memory exhaustion on the text matrices | Go–no-go at script `02`: chunked conversion must complete within RAM | Process per sample and keep only pseudobulk; drop Aim 3d |
| 9 | Trap tests for `proportions` / `de` not connected or failing | **No verdict may be written to the scorecard** (§11 task 10) | Connect the wrappers, run `make test`, then rerun the target |
| 10 | The targets turn out to misread the paper (no full text) | Not a stop | Every verdict carries the confidence column; a discrepancy found later is logged in §14 and the row annotated, never silently rewritten |
| 11 | An observation on the domain brief's implausibility list appears (`docs/domain-brief.md`, "Observations that would be biologically implausible") | Not a stop | The named artefact check for that observation is run and reported **before** the result is interpreted; the result is reported with the artefact check beside it, whichever way the check comes out |
| 12 | Results merely restate `qi2022fap` / `khaliq2022atlas` | Not a stop — expected | Frame the contribution as patient-level reproducibility and transparency (`refs/literature-review.md` §5.5), not as discovery |
| 13 | Temptation to upgrade an Aim 3 result to a mechanism | Hard rule | `manuscript/claims.md` governs wording; every ledger row carries "mechanism established: NO" |

---

## 10. Deliverables

- **Fig. 1** — Cohort and design schematic: patients, samples, classes, cells per compartment, `frac_epithelial`,
  `Unknown` percentage, C8 pair-identity status, and which samples pass the inclusion thresholds (e.g. KUL31-T).
- **Fig. 2** — Controls: compartment marker heat map (C2), compartment-wise dissociation-stress score (C4),
  colonocyte positive control (C6), ambient annex (C3), arm-deviation profile (C7), and the two descriptive positive
  controls (tip-like EC fraction; IgG/IgA plasma ratio).
- **Fig. 3** — Aim 1 primary: paired per-patient within-compartment fractions for R1, R4, R7 in SMC, with HL
  estimates, exact intervals, the count-model estimate, and **per-sample normal myeloid cell counts printed on the
  R4 panel** (domain review PI question 3).
- **Fig. 4** — Aim 1 expression targets: pseudobulk gene-set and per-gene effects for R2, R3, R5a/b, R8, R9
  (CD8-restricted version first), each beside its **stress-adjusted** version (`~ patient + stress + class`).
- **Fig. 5** — Aim 2: KUL3 core vs normal and border vs normal, side by side with the SMC effect and interval; never
  a pooled panel; captioned "consistency check — no test".
- **Fig. 6** — The scorecard as a figure: target × cohort × verdict, with confidence. **Annotation-sanity rows are
  visually separated** from confirmatory rows, and the caption carries the number of targets that were
  *inconclusive by design* so the figure cannot be read as a tally of "reproduced".
- **Fig. 7** — Aim 3: 3a associations, 3b ordered trend, 3c co-occurrence, all captioned "exploratory — hypothesis".
- **Tables** — `results/tables/*.tsv` are the only source of numbers; the headline table is
  `results/tables/reproduction_scorecard.tsv` with columns:
  `target_id, cohort, contrast, population, parent_compartment, n_pairs_total, n_pairs_used, n_pairs_zero_both,
  n_pairs_zero_one, n_concordant_pairs, effect_measure, effect, ci_low, ci_high, ci_level_exact, loo_min, loo_max,
  effect_weighted, effect_count_model, ci_low_count, ci_high_count, count_model_used, p_family, p_family_source,
  p_exact, p_min_attainable, bh_threshold_rank1, q_BH, family, n_complete_pairs, set_rule_met,
  stress_adjusted_set_rule_met, c4_flag, r11_gate_passed, unknown_pct_tumour, unknown_pct_normal,
  annotation_completeness_flag, parent_cells_min, parent_cells_median, logit_se_max,
  confidence_from_targets_doc, verdict, verdict_rule_id, gating_controls_passed, traps_connected, notes`.
  `verdict_rule_id` records which numbered row of §7.4.1–7.4.4 fired, so a reader can audit the precedence.
- **Narratives** — `results/summary/aim-1.md`, `aim-2.md`, `aim-3.md` (ending in the hypothesis ledger), indexed in
  `results/RESULTS-SUMMARY.md` by the orchestrator.
- **Target venue class** — none. This is a public worked example; scope ends at figures, an interactive page and a
  bilingual report (`PROJECT.md`).

### Limitations (to appear in every report, not only at review)

1. **Inherited QC.** Cells the original authors filtered are absent; their thresholds, not ours, decide which rare or
   low-RNA populations can be seen at all. A hard ceiling on any rare-population statement. Per-cell doublet scores
   are not available, so doublet rate cannot be adjusted for (only the `Unknown` share can).
2. **Inherited labels.** Author `Cell_type`/`Cell_subtype` are taken as given (PI decision). Their correctness is not
   tested beyond marker sanity; a re-analysis of these data found no epithelial CMS alignment, contradicting the
   original [`khaliq2022atlas`], which shows labels here are contestable.
3. **Cohort-specific labels.** `Anti-inflammatory` and the `SPP1+A/B` split exist only in KUL3; `CMS4` has 11 cells
   in SMC. "Not found in SMC" can mean "not labelled in SMC".
4. **Unmeasured clinical confounders.** Site, stage, MSI/MMR, sex, age, neoadjuvant therapy, **and the anatomical
   distance and sampling route of the "normal mucosa" samples (field-effect mucosa adjacent to a tumour is not
   healthy colon)** are not recorded in either series. Cohort is confounded with country, centre, handling and batch.
5. **Fractions are of recovered cells**, not densities in tissue, and recovery depends on dissociation and on each
   cell type's fragility. Wording is "fraction of recovered cells" everywhere.
6. **Abstract-level reading of the target paper.** The full text of `lee2020lineage` was not accessible; R1–R12 were
   written from the abstract, figure titles and later open-access papers. Aim 1 therefore reproduces *the paper's
   headline conclusions as far as they can be read from the abstract, plus established follow-up findings* — not the
   paper's numbers. A failed target is evidence about the data, the labels **or our reading**.
7. **No spatial, functional, protein, genomic or outcome data.** No per-cell copy-number inference (C7 is a
   pseudobulk arm-scale surrogate only), no mechanism, no prognosis, no causal verb anywhere.
8. **Small n.** 10 and 5–6 pairs; coarse exact p-values; several rows are *inconclusive by design*; no subgroup
   analysis is possible.
9. **C7 may be unavailable.** If the gene→arm table cannot be downloaded, the arm-deviation control is dropped and
   the only label/condition sanity checks are C2, C6 and C8.
10. **Two frozen gene lists rest on unverified method references.** The `DISSOC_STRESS` dissociation-stress list and
    the `AMBIENT_EPI`/`AMBIENT_IG`/`AMBIENT_HB` ambient-RNA lists are taken **from domain knowledge pending a
    verified citation**: no matching key exists in `refs/references.bib`, and the two `[CITATION NEEDED]` items
    (van den Brink 2017 for dissociation stress; Young & Behjati 2020 for ambient RNA) are **formally accepted as
    unverified** here so that they no longer block G1. The lists are frozen at the tag either way; if
    `literature-scout` later resolves them, the keys are added with a §14 row and no list is changed.
11. **Dissociation stress cannot be excluded, only flagged.** At n = 10 no interval on a stress-score difference can
    sit inside ±0.25 z even under no true difference (`qc/stats-audit/plan_r2_sims.log` Part A), so this plan makes
    **no claim that stress does not differ** between tumour and normal. C4 is a flag and the stress-adjusted model is
    a sensitivity analysis that may itself absorb real biology.

---

## 11. Task hand-off

**For `data-engineer` (scripts `01–09`)**
1. Download GSE132465 and GSE144735 matrices and annotation tables to `data/raw/<accession>/`; record accession,
   retrieval date (UTC), tool version, file sizes and SHA-256 in `data/README.md`; run `make manifest`. Also download
   NCBI `Homo_sapiens.gene_info.gz` to `data/reference/` for the C7 gene→arm table (same provenance record); if it
   cannot be retrieved, report that so C7 can be dropped per §7.0.
2. Chunked conversion of each text matrix to sparse `.h5ad` (never dense); per-sample count slices to
   `results/objects/`. Report peak RAM.
3. Build `data/processed/sample_sheet.tsv`: `sample, patient, cohort, class (Normal/Tumor/Border), n_cells,
   n_cells_per_Cell_type, n_cells_per_Cell_subtype, n_unknown_per_Cell_type, pct_unknown_per_Cell_type,
   frac_epithelial, frac_cells_with_CMS_subtype, matched_pair_id, passes_min200, passes_min20_<compartment>`;
   recodes in `data/processed/metadata-mapping.md`.
4. Verify and report controls **C1** and **C8** exactly (totals, per-label counts, one patient × class per sample;
   *XIST*/*RPS4Y1*/*DDX3Y* pseudobulk detection status per sample). Report whether any clinical variable beyond
   patient/class/sample exists in either table.
5. Build pseudobulk count tables (patient × class × population, raw UMI sums) with per-group cell counts, including
   the groupings needed by R2 (`Stromal 1/2/3` pooled), R9 (`CD8+ T cells`), C4 (four compartments) and C7
   (sample × compartment). Also emit the **top markers of each of `Stromal 1/2/3`** as a descriptive table, so the R2
   comparator is not a black box and Aim 3d has something to match against.

**For `bioinfo-analyst` (scripts `10–39`)**
6. Run the gating controls `7.0` first and stop where the table says stop.
7. Implement §7.2 exactly: one script per target block, **all thresholds, gene lists, LR pairs, model options and
   seeds read from `config/config.yaml`** (aim-specific overrides only in `config/aim-<k>.yaml`), nothing hard-coded.
   Emit the scorecard with the exact column list in §10, including `verdict_rule_id` and `count_model_used`.
8. **Scorecard generator.** Implement §7.4.1–7.4.4 as four ordered first-match rule lists read from
   `config: stats.verdict_precedence*`, and ship a **unit test asserting exactly one verdict** over a synthetic grid
   (n_used 6–10; p and q on both sides of 0.05; intervals inside / excluding 0 in each direction; count model usable
   and not; count-model estimate C = 0 and precision-weighted estimate W = 0, each returning exactly one verdict).
   Two required cases: (n_used = 10, p = 0.02, q = 0.08, interval (0.1, 1.3)) → *inconclusive (nominal
   only)*; (10 inclusion-passing pairs of which 2 are zero-in-both) → *inconclusive (underpowered by design)*.
9. Keep Aim 3 to the four analyses in §7.6 and no more; every Aim 3 output file name carries the prefix
   `exploratory_`.
10. **Trap gate.** Add command-line wrappers in `analysis/lib/` for the denominator logic, the pairing logic and the
    contrast direction, and connect `proportions` (within-compartment denominators, **zero-in-both pairs returning a
    difference of exactly 0 with unequal denominators**, pairing by `matched_pair_id`, exclusion of paired patients
    from the unpaired arm) and `de` / `de_from_cells` (patient-level aggregation, contrast direction, ID matching) in
    `tests/trap_targets.toml`. **Add one trap case for the count model:** a synthetic target with `k_normal = 0` in
    every pair must return the **Mantel–Haenszel fallback** with a positive sign and no crash. Implemented as the unit tests `test_count_model_falls_back_to_mantel_haenszel_when_all_normals_are_zero` and `test_count_model_drops_zero_in_both_pairs`, recorded as trap `count_model` in the trap-status file and required by `config: tests.required_connected_traps`. The gate also requires the whole `make test` run to have exit status 0 and the status file's code hash to match the current code (amendment 2). **`make test` must
    show these as PASSED, not SKIPPED, before any target verdict is written to the scorecard**; a verdict produced
    while its trap is unconnected is not reportable. Run `make baseline REASON="…"` before any rerun of a target.

**Answers recorded for `biostatistician`.** The five PI questions of `docs/stats-audit/plan-round-1.md` and the four
of `docs/stats-audit/plan-round-2.md` are all adopted at the auditor's recommended option as defaults (§12). The
round-2 question about the C4 margin is **answered and closed**: the margin is withdrawn and C4 becomes a non-gating
flag (§7.0 C4). Remaining questions for round 3:
1. Is the *transform-sensitive over estimator-sensitive* precedence in §7.4.1 row 5 the right way round when both
   signs disagree, or should a double disagreement get its own label?
2. Is the Simes combination the right family p for R3/R9, or would the minimum within-set BH q be preferred (Simes was
   chosen because it agrees exactly with the within-set BH set rule)?
3. For R10/R11 the family p is a Monte-Carlo permutation p floored at 1/(B + 1) = 9.999 × 10⁻⁵; confirm that this
   floor is below the rank-1 BH threshold of 0.00625 and therefore not a power constraint.

**For `domain-expert`** — gene-set changes A1–A6, A8 and LR changes D1–D5 are implemented as specified; please
confirm the three choices where we deviated: (i) CCL17/CCL22–CCR4 **removed** rather than given an extended `cDC`
sender set, (ii) **C4's equivalence rule is withdrawn entirely** — the 0.25 z margin is unattainable at n = 10, so C4
is now a non-gating flag (must-fix B1 is answered in a weaker but attainable form), (iii) the C3 support sets for
`Myofibroblasts` (`CONTRACTILE_PRIMARY`) and `Regulatory T cells` (`TREG_CANONICAL`), and the "exceeds the maximum of
the sibling subtypes" reading of the former 90th-percentile rule.

**For `literature-scout`** — resolve the method references the frozen sets depend on (**no longer blocking G1**: both
are accepted as domain knowledge pending verification, §10 limitation 10):
`[CITATION NEEDED: van den Brink 2017, Nat Methods, doi:10.1038/nmeth.4437]` (dissociation-stress list) and
`[CITATION NEEDED: Young & Behjati 2020, GigaScience]` (ambient RNA); plus the domain review's five
`[CITATION NEEDED]` items (ADAMDEC1/CXCL12 source; CCL17/CCL22 source; CRC arm-level copy-number landscape;
TGF-β response signature; CRC Treg prognosis). If any route to the full text of `lee2020lineage` exists, check R1–R12
wording against Figs. 3–5 before G1 is tagged.

---

## 12. Decisions for the PI

Twelve items, each already set to the recommended default — including the four questions of
`docs/stats-audit/plan-round-2.md`, adopted at the auditor's recommended option (P9, P10), and the two questions of
`docs/stats-audit/plan-round-3.md` (P11, P12). **Approving the defaults is sufficient**; each line is something the
PI can overrule — P11 and P12 only **before** the `g1-plan-approved` tag (afterwards only by amendment).

| # | Decision | Default | Why it matters |
|---|---|---|---|
| P1 | R4 (SPP1+ of myeloids) in SMC | **Keep R4, with a co-primary count model (sign agreement required) and R4 pre-declared power-limited** | Simulated power at a 1-logit shift is 0.35–0.51, not 0.78; the alternative was to drop R4 from SMC entirely and assess SPP1+ composition only in KUL3 |
| P2 | A deliberately conservative scorecard | **Accept**: annotation-sanity rows (R2, R5a, R8) leave the confirmatory family, and a verdict needs 9 of 10 usable pairs | Makes "reproduced" rarer; a scorecard with ~2 "reproduced" and ~6 "inconclusive" rows becomes an acceptable deliverable |
| P3 | Minimal interesting effect | **Keep 0.5 logit as a stated but rarely operative floor** | At n = 10 no attainable interval can sit inside ±0.5, so "the effect is genuinely small" will almost never be said; raising the margin to ~1.4 would allow it at the cost of a much weaker claim |
| P4 | Aim 2 vocabulary | **Consistency only — "replicated" is not used, and no interval acts as a test in KUL3** | At n = 5 a bootstrap interval excludes 0 in 7.5 % of null runs, so the validation cohort was the cheapest place to manufacture a false positive |
| P5 | Repository and config before the tag | **Initialise git, move all thresholds into `config/config.yaml` (done), commit, then tag `g1-plan-approved`** | Without the tag `tools/check-gates.sh` fails G1, and later threshold changes would be invisible to `git diff` |
| P6 | Inclusion thresholds and exclusions | **20 parent cells (50 as sensitivity); samples < 200 cells excluded, so KUL31-T is out and KUL3 core runs at n = 5 / 5 triples**; per-sample normal myeloid counts printed on the R4 figure | At 50 cells R4 becomes untestable; at 20 it is testable but noisy, and "0 of 23 myeloid cells" is close to "we did not look" |
| P7 | Domain-expert gene-set and ligand–receptor edits | **Accept all**, including removing CCL17/CCL22–CCR4 (DC→Treg route not testable with this taxonomy) and taking R9's verdict from the CD8-restricted version | These change what the targets mean, not how they are tested; the old `CAF_ACTIVATION` could pass on collagen mass and the old Treg set on activation genes alone |
| P8 | Two questions only a clinician can answer (what "border" means in KUL3 sampling; how "normal mucosa" was taken) | **Record both as stated limitations** unless the PI can get a colorectal pathologist to answer them | Aim 3b's interpretation and the meaning of "normal" both depend on these; neither can be answered from the data |
| P9 | How small is "too small to matter" for the two target types that are not paired fractions | **Expression: an effect is "not reproduced" only if every set gene's interval sits inside ±log2 1.5 (0.585 on log2FC). Correlation: R10/R11 need at least 20 of the 23 tumours to be usable, else inconclusive by design** | These two numbers decide when the plan is allowed to say "the paper's claim is too small to matter" rather than "we could not tell". At 20 tumours a significant ρ needs \|ρ\| ≳ 0.45, so the bar is honest about what n = 23 can see |
| P10 | What to do about dissociation stress, which cannot be ruled out at this sample size | **Accept that we no longer claim stress "does not differ": C4 becomes a flag that changes no verdict, and every expression target is additionally run with the stress score as a covariate, with the unadjusted analysis as the verdict of record** | The round-2 equivalence rule passed in ≤ 6.7 % of simulated runs *with no true difference*, so it was silently deciding every expression verdict. The covariate model is the honest replacement, but it can absorb real biology where stress tracks tissue type — which is why it is a sensitivity row and not the main result |
| P11 | How the ambient-RNA control (C3) combines across samples | **Strict, as written in audit condition C5: a population fails C3 in a cohort if it fails in any evaluable sample (population pseudobulk ≥ 20 cells)** | One sample can make R5b *inconclusive (control failed)* and R5a *not testable*. A softer bar (e.g. failure in ≥ 2 evaluable samples) is possible but must be chosen before the tag |
| P12 | Symmetry of the stress-adjusted rule between R5b and R3/R9 (audit optional item O1) | **Declined: keep the current asymmetric rule** (R3/R9 must meet the significance-based set rule in the adjusted model; R5b fails only if adjusted *SPP1* log2FC ≤ 0, condition C13) | The audit offers two different symmetric forms and leaves the choice open, so adopting O1 would require a choice the audit did not fix; the current rule is operable as written. The PI may adopt either symmetric form before the tag |

Carried forward unchanged from round 1 and not re-opened: `SPP1+A/B` pooled in KUL3 (sensitivity rows kept); R6
exploratory in KUL3 only; abstract-level provenance of R1–R12 accepted as a permanent caveat; Aim 3d attempted if
RAM allows and dropped-and-recorded otherwise.

---

## 13. Change log — see `docs/study-plan-changelog.md`

The row-by-row record of what changed in this plan and in `config/config.yaml` at each revision — round 2 (answering
`docs/stats-audit/plan-round-1.md` and `docs/domain-review.md`) and round 3 (answering
`docs/stats-audit/plan-round-2.md`: Critical 1, Major 1–3 and all 11 Minor items) — now lives in
**`docs/study-plan-changelog.md`**, together with the "Declined" row of each round. It was moved out of this document
in round 3 so that the plan stays readable; nothing was dropped in the move, and the changelog is covered by the same
`g1-plan-approved` freeze as the plan and the config. Every later revision appends a new section there **and** a row
to §14 below.

---

## 14. Decision log

| Date | Decision | Rationale | By |
|---|---|---|---|
| 2026-12-19 | Plan drafted before any expression value was read; thresholds, gene sets, models and verdict rules frozen here and in `config/config.yaml` | Pre-specification (CLAUDE.md rule 3) | `study-designer` |
| 2026-12-19 | Patient is the unit; within-compartment (`Cell_type`) denominators | Replicates are samples, not cells [`squair2021pseudobulk`; `zimmerman2021pseudorep`]; reduces between-lineage dissociation bias | `study-designer` |
| 2026-12-19 | R2 comparator restricted to `Stromal 1/2/3`; *ACTG2*, *MYH11* unscored | Pericytes and smooth muscle share *ACTA2*/*TAGLN*/*MYL9* | `study-designer` |
| 2026-12-19 | R6 exploratory, `not testable` in SMC; R11 gated on *FAP*; R12 an aggregate row; inferred-CNV control dropped; KUL31-T excluded; no pooled SMC+KUL3 analysis | See round-1 rationale; all retained unchanged | `study-designer` |
| 2026-12-19 (r2) | **Inference machinery rebuilt** (§13 rows C-1, C-2, C-3, M-1, M-2, M-3, Minor 1): HL pseudomedian + exact Walsh interval as the estimand, BCa demoted, zero-in-both pairs = Δ 0 with a co-primary count model, precision-weighted estimate reported, confirmatory family m = 8 with a separate annotation-sanity family m = 3, usable-pair bar 9/10, "not reproduced" and `p_min_attainable` defined, unpaired arm = 13 tumour-only vs 10 normals | The estimand did not match the test, the empirical logit manufactured up to −3.2 logit from library size alone, and the verdict rule was not arithmetically coherent with n = 10 / 5 | `study-designer` |
| 2026-12-19 (r2) | **Aim 2 is consistency-only**; the word "replicated" is retired; no interval acts as a test in KUL3 | n = 5–6 admits no test at 0.05, and a bootstrap interval excludes 0 in 7.5 % of null runs at n = 5 | `study-designer` |
| 2026-12-19 (r2) | **R4 in SMC pre-declared power-limited**; §8 replaced by the auditor's simulated table | Simulated power at a 1-logit shift is 0.35–0.51, not 0.78 (`plan_r1_sims.log`) | `study-designer` |
| 2026-12-19 (r2) | **Gene sets and LR list revised per the domain review** (§13 rows A1–A8, D1–D5): activation set without collagen, `SPP1_TAM_CORE`, *IKZF2* in the Treg set, complexes scored by minimum, CCL17/CCL22–CCR4 removed | The old sets could pass on collagen mass, generic macrophage identity or activation-inducible genes alone; integrins signal only as heterodimers; the DC→Treg route is not resolvable with a merged `cDC` label | `study-designer` |
| 2026-12-19 (r2) | **Controls strengthened** (§13 rows B1–B5, C2-domain, F1, F5): C4 within four compartments with an equivalence + sign-count rule, C7 arm deviation, C8 pair identity, `Unknown` excluded from numerator and denominator, two descriptive positive controls outside the three compartments, leave-one-out column | A control that passes by construction is not a control; pairing, aneuploidy and annotation failure had no check | `study-designer` |
| 2026-12-19 (r2) | **No data-dependent promotion**: the stress-gene-excluded expression analysis is reported unconditionally; trap tests gate every verdict | Promotion decided after seeing a result is a researcher degree of freedom; unconnected traps guard the two central operations | `study-designer` |
| 2026-12-19 (r2) | **All plan parameters moved into `config/config.yaml`**; `pseudobulk-edgeR` replaced by PyDESeq2 | The machine is Python-only; unversioned thresholds would make a later change invisible to `git diff` | `study-designer` |
| 2026-12-19 (r3) | **Verdict machinery completed for all 8 confirmatory and all 3 annotation-sanity targets** (§7.4.1–7.4.4): four ordered precedence lists, one verdict per outcome, the family p named per target, m fixed at 8 with untested targets entering BH at p = 1, new labels *inconclusive (nominal only)*, *inconclusive (control failed)*, *inconclusive (stress-sensitive)* and *label-unclear* | Round-2 Critical 1 and Major 1: five confirmatory targets had no operable rule and the composition rule had an undefined case plus overlapping rows, so the rules would have had to be written after unblinding | `study-designer` |
| 2026-12-19 (r3) | **`n_used` is counted after zero-in-both pairs are dropped** and the attainability screen is `p_min_attainable > 0.05/m`, not `> 0.05` | With 10 usable pairs of which 2 are zero-in-both the realised n is 8, whose `p_min` of 0.0078 cannot reach BH rank 1 — exactly R4's expected situation, which would have reintroduced the round-1 family coupling | `study-designer` |
| 2026-12-19 (r3) | **Count model replaced by a binomial GLM with patient as a fixed effect and quasi-binomial scale, fitted for every composition target, with usability criteria and a Mantel–Haenszel fallback** | Round-2 Major 2: the beta-binomial "GLM with class" was unpaired, statsmodels has no frequentist beta-binomial or non-Bayesian binomial GLMM, and R4's mostly-zero normals make separation likely. Simulation: the fixed-effects fit is usable in 94.5 % of R4-like runs, MH finite in the same share (`plan_r2_sims.log` Part B) | `study-designer` |
| 2026-12-19 (r3) | **C4 demoted to a non-gating flag** (`abs(HL) ≥ 0.5` or majority sign ≥ 80 % of pairs) and the ±0.25 equivalence margin withdrawn; the stress-gene-excluded analysis replaced by a **stress-covariate model** with the main analysis as the verdict of record | Round-2 Major 3: the margin is unattainable at n = 10 (passes in ≤ 6.7 % of null runs against 79–89 % for the flag rule, `plan_r2_sims.log` Part A), C4's role in verdicts was contradictory, and removing stress genes from the matrix is nearly a no-op since no target set contains one. We therefore claim only that stress is *flagged*, never that it does not differ (§10 limitation 11) | `study-designer` |
| 2026-12-19 (r3) | **All 11 round-2 Minor items applied**, incl. the interval level rule (smallest attainable level ≥ 0.95, per-n levels in config), the corrected pair-difference precision weight, no BH in KUL3, C3 support sets for all three populations, the C6 denominator rule, Page's L as the one named trend test, and `refit_cooks: false` | Each was a rule the analyst would otherwise have had to invent at run time; the "nearest 95 %" rule was also numerically wrong (0.9375 at n = 6, sub-95 % at n = 9) | `study-designer` |
| 2026-12-19 (r3) | **The two method `[CITATION NEEDED]` items are formally accepted as unverified domain knowledge** (`DISSOC_STRESS`; the ambient-RNA sets), recorded as limitation 10, so they no longer block G1 | No matching key exists in `refs/references.bib`; the lists are frozen at the tag regardless, and the statistics do not depend on the citation. `literature-scout` may still resolve them, which would add keys without changing a list | `study-designer` |
| 2026-12-19 (r3) | **The audit's four PI questions adopted at the auditor's recommended option** (expression margin ±0.585 log2FC; R10/R11 ≥ 20 of 23 tumours; C4 non-gating; stress-covariate sensitivity) and folded into §12 as P9 and P10; **the round-2 change log moved to `docs/study-plan-changelog.md`** | Defaults keep G1 unblocked while leaving every choice overrulable by the PI; the plan was 775 lines and the change log was the largest removable block | `study-designer` |
| 2026-12-19 (r3 conditions) | **Audit round-3 conditions C1–C14 written into the plan and config** (APPROVE WITH CHANGES, `docs/stats-audit/plan-round-3.md`), incl. the R11 gate as the integer rule `3*n_pass >= 2*n_both` and "*FAP* detected" = ≥ 1 UMI; C3 aggregated strictly over evaluable samples (P11); optional O2 and O4 adopted, O1 and O3 declined (P12; changelog) | The audit requires C1–C14 to be in the commit that receives `g1-plan-approved`; each condition came with exact text, so no choice was made here and none was made after seeing data (no expression data read) | `study-designer` |
| 2026-12-19 (amend-1, post-data, control only) | **C8 given a numeric rule** (sex call F iff XIST CP10K ≥ 0.3 and ≥ 10× summed RPS4Y1+DDX3Y CP10K; M iff Y ≥ 0.03 and ≥ 10× XIST; else no call; discordant only if F vs M; no-call member = unverifiable, not discordant) and **the 20-cell composition minimum stated to count usable parent cells** (deviation 1) | The frozen C8 row had no detection rule; the engineer's ≥ 1-UMI default flagged 7/22 pairs from 1–39 stray UMIs although every patient is cleanly one sex; no parameter value with fold ≥ 1 can create a discordant pair from these data; only sex-gene counts and compartment totals were seen, no target outcome (`docs/stats-audit/plan-amendment-1.md`) | biostatistician (proposed), orchestrator (applied) |
| 2026-12-19 (amend-2, pre-outcome) | **Aims 1–2 implementation gaps closed before any target outcome, subtype count or expression value was read** (`docs/stats-audit/plan-amendment-2.md`): C2 gene lists frozen from the domain brief; should-be-absent markers pass by rank ≥ 3 OR ≥ 10-fold below the top compartment; Stromal/Epithelial swap restricted to each other; C7 given a numeric rule (same-compartment normal reference, autosomes, genes ≥ 1 CP10K, ≥ 20 genes/arm, \|median\| ≥ 0.2, per-sample majority); z-scope and sibling sets limited to eligible (≥ 20-cell, non-excluded-label) pseudobulks; "reverses sign" = mean adjusted log2FC ≤ 0 (R3/R9); R11 gate pseudobulks ≥ 20 cells; R8/R2-annex block = sample; R5b down = SPP1 raw p; zero tolerance 1e-8; n_used = non-zero differences; KUL3 expression labels need all pairs; R12 = k of 3; count-model trap gates verdicts. D2, D5–D8, D10, D11 accepted as implemented | The frozen plan was silent or not literally implementable at these points; the literal C2 rank rule failed correctly labelled T cells in ~96 % of synthetic runs and the literal C7 implementation could not detect arm gains; every choice is fixed before outcomes, so none is outcome-dependent | biostatistician (proposed), orchestrator (applied) |
| 2026-12-19 (amend-3, **post-data**) | **C6 STOP honoured as the pre-registered result; deviation analysis allowed under a relaxed usability bar** (`n_used >= 8`, `n_pairs_down >= ceil(0.8 n_used)`, one-sided sign p <= 0.0547), all outputs labelled `-A3` with the pre-registered verdict "not issued (C6 STOP)" beside them | C6 fired on usability (8 of 8 usable pairs down, 2 pairs under the 20-cell minimum), not on direction; the frozen `n_used >= 9` bar set a minimum pair count where it should have set a minimum strength of evidence (auditor's round-2 error). The decision to admit `n_used = 8` is post hoc and was taken with partial knowledge of R1 numerators, so nothing downstream is confirmatory in the pre-registered sense | PI (decided), biostatistician (rule), orchestrator (applied) |
