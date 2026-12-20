# Domain brief — crc-lee2020

Written by `domain-expert` (with the PI) before the study plan is approved; updated when the biology changes the plan.
Every claim here cites a verified key from `refs/references.bib` or is labelled "PI knowledge" / "hypothesis".

> **Citation status (2026-12-19).** `refs/references.bib` is currently empty. Every paper named below is therefore
> written as `[CITATION NEEDED: <key> — <first author, year, journal, DOI/PMID>]` so that `literature-scout` can
> resolve and deposit it. **No key in this brief may be cited in the plan, results or report until it appears in
> `refs/references.bib`.** Bibliographic details (author, year, journal, DOI/PMID) were checked against
> Crossref/PubMed/publisher records while writing; the *biological content* attributed to each paper is from the
> domain expert's reading and is marked **unverified** where it was not re-checked against the paper in this session.

Scope note: this brief concerns only the public study Lee et al. 2020 (*Nature Genetics* 52:594–603,
doi:10.1038/s41588-020-0636-z, PMID 32451460) and its two GEO datasets, GSE132465 (SMC discovery, 23 patients,
10 with matched normal mucosa) and GSE144735 (KUL3 validation, 6 patients with tumour core, tumour border and
normal mucosa). Both are 10x Genomics 3' libraries. The authors' `Cell_type` and `Cell_subtype` labels are the
primary annotation.

---

## Disease / system in one paragraph

Colorectal cancer (CRC) arises from the colonic or rectal epithelium, most commonly through a stepwise
adenoma–carcinoma sequence driven by *APC* loss and WNT pathway activation, followed by *KRAS*, *SMAD4* and *TP53*
alterations; a minority (~15%) arise through mismatch-repair deficiency / microsatellite instability (MSI-H), which
produces a hypermutated, neoantigen-rich and strongly lymphocyte-infiltrated tumour
[CITATION NEEDED: crc-genomics — TCGA Network, 2012, *Nature*, doi:10.1038/nature11252].
At the transcriptomic level bulk tumours partition into four consensus molecular subtypes — CMS1 (MSI/immune),
CMS2 (canonical WNT/MYC), CMS3 (metabolic) and CMS4 (mesenchymal/TGF-β, worst prognosis)
[CITATION NEEDED: cms — Guinney, 2015, *Nature Medicine*, doi:10.1038/nm.3967, PMID 26457759]. A central
observation of Lee et al. 2020 is that much of the apparent subtype signal is a mixture problem: the CMS4
("mesenchymal") signature in bulk data is contributed largely by stromal and myeloid cells rather than by the
malignant epithelium, whereas malignant cells themselves carry lineage-like programs resembling normal intestinal
differentiation states. The paper's own conclusion — that cancer-cell-intrinsic programs are associated with an
immunosuppressive microenvironment involving regulatory T cells, myofibroblasts and myeloid cells — is the claim
this project reproduces, not a novel one. **Clinically relevant caveat for the PI:** MSI status, tumour site
(proximal/right vs distal/left vs rectum), stage and any neoadjuvant therapy strongly shape the microenvironment;
whether these are available per patient in the GEO metadata must be checked at the data stage (unverified), and
their clinical interpretation is a question for a colorectal oncologist or pathologist, not for this brief.

### What changes, compartment by compartment (established unless marked)

- **Epithelium / architecture.** Normal colonic mucosa is a highly ordered monolayer of crypts: proliferative stem
  and transit-amplifying cells at the crypt base, differentiating goblet and absorptive colonocytes toward the
  surface, with rare tuft, enteroendocrine and BEST4+ cells, sitting on a lamina propria that contains fibroblasts,
  vessels, enteric glia, resident myeloid cells, abundant IgA plasma cells, T cells and scattered lymphoid
  follicles. Tumour tissue loses this axis: crypt architecture is replaced by disorganised glands or solid nests,
  terminal colonocyte differentiation markers are lost, proliferation is no longer confined to the crypt base, and
  the epithelium becomes aneuploid.
- **Stroma.** Normal lamina propria fibroblasts (including *ADAMDEC1*-expressing populations and crypt-axis
  WNT/BMP-gradient fibroblasts) are partly replaced in tumour by activated cancer-associated fibroblasts /
  myofibroblasts with a matrix-remodelling, TGF-β-driven program (*FAP*, *POSTN*, *CTHRC1*, *INHBA*, *COL10A1*,
  *MMP11*). Vasculature switches to an angiogenic, tip-cell-rich phenotype. Desmoplasia is the histological
  correlate.
- **Myeloid.** Normal mucosa contains resident, largely tolerogenic macrophages and monocyte-derived cells.
  Tumours accumulate lipid-associated / *SPP1*+ *TREM2*+ tumour-associated macrophages and monocyte-like
  pro-inflammatory cells (*IL1B*, *CXCL8*, *S100A8/9*), and the distribution of dendritic-cell states shifts
  [CITATION NEEDED: myeloid-pancancer — Cheng, 2021, *Cell*, PMID 33545035].
- **T cells.** Normal mucosa is dominated by tissue-resident memory CD4+ and CD8+ T cells, Th17 cells and
  intraepithelial γδ T cells, with Tregs maintaining tolerance to the microbiota. Tumours show expansion of
  regulatory T cells and of exhausted/terminally differentiated CD8+ T cells with *PDCD1*, *CTLA4*, *HAVCR2*,
  *LAYN* and *CXCL13*, together with loss or dilution of the normal resident *GZMK*+ compartment
  [CITATION NEEDED: crc-tcell — Zhang, 2018, *Nature* 564:268–272, doi:10.1038/s41586-018-0694-x, PMID 30479382].
- **Why CMS matters here.** If any CMS-stratified comparison is attempted, two things must be kept apart: (i) the
  *epithelial* CMS-like labels used as `Cell_subtype` in these datasets, which are cell-intrinsic programs assigned
  to malignant cells, and (ii) *bulk* CMS calls, which are mixture-level and in which CMS4 is driven substantially
  by stroma. They are not interchangeable; an epithelial "CMS4" cell is not evidence that the patient's tumour is
  bulk-CMS4. With 23 + 6 patients, any CMS-stratified microenvironment comparison is underpowered and should be
  declared exploratory from the start.

---

## Tissue and cell types that matter (expected composition, rare populations, cell states)

Rough expectations for unsorted 10x 3' data from these tissues (order-of-magnitude only, **unverified** against the
paper's own figures; the analyst should treat them as sanity bands, not targets):

| Compartment | Normal mucosa | Tumour |
|---|---|---|
| Epithelial | large but variable; fragile, often under-recovered | usually the largest fraction, very patient-variable |
| T/NK | substantial | substantial |
| B / plasma | plasma cells prominent (IgA) | present, IgG fraction rises |
| Myeloid | modest | modest, state composition shifts |
| Stromal (fibro/endo/peri/glia) | small | small but with activated states |
| Mast | small, consistently present | small |

**Rare or fragile populations that QC easily destroys, and that the analyst must check for explicitly:**
mast cells (lost by harsh dissociation and by aggressive mitochondrial-fraction filters), enteric glial cells
(*S100B*, *PLP1*), lymphatic endothelium, pericytes, proliferating endothelium, γδ T cells, NK cells,
germinal-centre B cells from normal-mucosa lymphoid follicles (*AICDA*, *RGS13*, *MEF2B*), plasmacytoid DC
(*LILRA4*, *GZMB*, *IRF7*) and mature/*LAMP3*+ migratory DC — the last two are **not present as separate labels in
the authors' taxonomy**, so their absence from results is an annotation fact, not a biological one. The same
applies to tuft cells (*POU2F3*, *TRPM5*, *SH2D6*), enteroendocrine cells (*CHGA*, *CHGB*, *PYY*), BEST4+/*OTOP2*+
cells, MAIT cells (*SLC4A10*, *TRAV1-2*, *KLRB1*) and ILC3s: real biology, no label here, therefore silently folded
into broader clusters. Neutrophils are largely absent from 10x 3' data of dissociated solid tissue for technical
reasons and their absence must never be interpreted biologically.

---

## Canonical markers (per cell type; HGNC symbols; markers known to be unreliable here)

Use as a sanity-check of the authors' labels, not as a re-annotation. "Should be absent" means strong, broad
expression is a doublet/ambient warning, not that a few counts are fatal.

### Compartment-level (`Cell_type`)

| Label | Positive markers | Should be ~absent |
|---|---|---|
| Epithelial cells | *EPCAM*, *KRT8*, *KRT18*, *KRT19*, *CDH1*, *PHGR1*, *LGALS4* | *PTPRC*, *COL1A1* |
| Stromal cells | *COL1A1*, *COL1A2*, *COL3A1*, *DCN*, *LUM*, *PDGFRB*, *VIM*-high (plus EC/glia markers below) | *EPCAM*, *PTPRC* |
| Myeloids | *PTPRC*, *LYZ*, *CD68*, *AIF1*, *TYROBP*, *FCER1G*, *ITGAM* | *CD3D*, *EPCAM*, *MS4A1* |
| T cells (incl. NK) | *PTPRC*, *CD3D*, *CD3E*, *TRAC*, *IL7R*, *CD2* | *LYZ*, *EPCAM*, *MS4A1* |
| B cells | *CD79A*, *CD79B*, *MS4A1* (B) or *MZB1*, *JCHAIN* (plasma) | *CD3D*, *LYZ* |
| Mast cells | *TPSAB1*, *TPSB2*, *CPA3*, *MS4A2*, *KIT*, *CMA1* | *CD3D*, *EPCAM* |

### Epithelial subtypes

| Subtype | Positive | Notes / unreliable markers |
|---|---|---|
| Stem-like/TA | *OLFM4*, *ASCL2*, *SOX9*, *RGMB*, *CDK6*; TA adds *MKI67*, *TOP2A*, *PCNA* | ***LGR5* is poorly captured in 10x 3' data** — absence of *LGR5* is not evidence against a stem-like label. *OLFM4* is also inflammation-inducible. |
| Goblet cells | *MUC2*, *TFF3*, *SPINK4*, *FCGBP*, *CLCA1*, *ZG16*, *ITLN1* | *ZG16*/*ITLN1* are biased to normal mucosa; *MUC2* is a major ambient contributor. |
| Mature Enterocytes type 1 / type 2 | *CA1*, *CA2*, *KRT20*, *FABP1*, *GUCA2A*, *GUCA2B*, *AQP8*, *SLC26A3*, *CEACAM7*, *MS4A12*, *SELENBP1* | The type 1 / type 2 split is a gradient of surface vs upper-crypt colonocytes rather than two discrete identities (**unverified**); do not over-read differences between them. |
| Intermediate | mixed secretory + absorptive signal, intermediate *MUC2*/*CA2* | The most annotation-fragile epithelial label; a plausible home for doublets and for ambient-dominated low-UMI cells. Treat any finding that depends on it as provisional. |
| CMS1 | epithelial cells with high HLA class II and interferon-response genes (*CD74*, *HLA-DRA*, *HLA-DRB1*, *STAT1*, *B2M*, *GBP1*) | HLA-II in epithelium is IFN-γ-inducible; this label partly reads out the local immune environment rather than a fixed cell state. |
| CMS2 | WNT/MYC output: *ASCL2*, *AXIN2*, *NOTUM*, *LGR5*(low capture), *MYC* targets, *RNF43* | Overlaps strongly with Stem-like/TA by marker; separation is signature-based. |
| CMS3 | metabolic/absorptive genes, *CA2*, *KRT20*, *SLC26A2*, *FABP1*-type programs | Overlaps with Mature Enterocytes. |
| CMS4 | mesenchymal/EMT-like epithelial program (*VIM*, *TGFBI*, *SPARC*, *FN1*, *ZEB1*/*ZEB2* low) | **Highest artefact risk of any epithelial label**: EMT-like epithelial profiles are the classic signature of epithelium–fibroblast doublets and of fibroblast ambient RNA. Any CMS4-dependent result needs a doublet score and ambient check before it is believed. |

### Stromal subtypes

| Subtype | Positive | Notes |
|---|---|---|
| Myofibroblasts | *ACTA2*, *TAGLN*, *MYL9* plus CAF-activation genes *FAP*, *POSTN*, *CTHRC1*, *INHBA*, *COL10A1*, *MMP11*, *COMP*, *THBS2* | *ACTA2*/*TAGLN*/*MYL9* alone **cannot** distinguish myofibroblasts from pericytes or smooth muscle — always co-check *RGS5*/*NOTCH3* and *DES*/*MYH11*. |
| Stromal 1 / 2 / 3 | generic fibroblast core (*DCN*, *LUM*, *COL1A2*, *PDGFRA*); normal lamina propria programs include *ADAMDEC1*, *APOE*, *CCL8*, *CCL11*, *CXCL14*; crypt-niche programs include *GREM1*, *WNT2B*, *RSPO3*, *BMP4/5* | **I cannot map the authors' Stromal 1/2/3 nomenclature onto a consensus fibroblast taxonomy from memory (unverified).** The analyst should derive each one's top markers from the data and record what they correspond to, rather than assuming. Reference taxonomies to compare against: [CITATION NEEDED: colon-mesenchyme — Kinchen, 2018, *Cell*, PMID 30270042] and [CITATION NEEDED: colon-atlas — Smillie, 2019, *Cell*, PMID 31348891]. |
| Pericytes | *RGS5*, *NOTCH3*, *KCNJ8*, *HIGD1B*, *PDGFRB* | Shares *ACTA2* with myofibroblasts. |
| Smooth muscle cells | *DES*, *MYH11*, *ACTG2*, *CNN1*, *ACTA2* | Their abundance is a *sampling* readout (how much muscularis mucosae the piece contained), not a disease readout. |
| Enteric glial cells | *S100B*, *PLP1*, *SOX10*, *GFAP*, *NRXN1* | Rare; absence may be sampling depth. |
| Tip-like ECs | *PECAM1*, *CDH5* + *ESM1*, *APLN*, *ANGPT2*, *NID2*, *PGF*, *CXCR4* | Angiogenic tip state; expected tumour-enriched. |
| Stalk-like ECs | *PECAM1*, *CDH5* + *ACKR1*, *SELP*, *SELE*, *PLVAP*, *VWF* | *ACKR1*+ venular EC is also the normal-mucosa postcapillary venule. |
| Lymphatic ECs | *PROX1*, *LYVE1*, *PDPN*, *FLT4*, *CCL21*, *MMRN1* | *LYVE1* is also on a macrophage subset — co-check *PECAM1*. |
| Proliferative ECs | EC markers + *MKI67*, *TOP2A*, *STMN1* | Cycling-state label; cell-cycle genes can hijack clustering. |

### Myeloid subtypes

| Subtype | Positive | Notes |
|---|---|---|
| SPP1+ (SPP1+A / SPP1+B in validation) | *SPP1*, *TREM2*, *APOE*, *APOC1*, *FN1*, *MMP9*, *CD68*, *C1QA/B/C* | **Critical artefact warning:** *SPP1* is also expressed by malignant epithelium and by stressed/hypoxic cells, so *SPP1* is a plausible ambient contaminant in tumour libraries. An "SPP1+ macrophage" call should be supported by *TREM2*/*APOE*/*APOC1* and by low *EPCAM*, not by *SPP1* alone. The A/B split exists only in the validation cohort — it cannot be tested for reproducibility in the discovery cohort. |
| Pro-inflammatory | *IL1B*, *CXCL8*, *CXCL1/2/3*, *S100A8*, *S100A9*, *S100A12*, *FCN1*, *VCAN*, *EREG*, *NLRP3* | Overlaps monocyte identity; *S100A8/9* is also a neutrophil/ambient signal. *IL1B*, *CXCL8*, *FOS*, *JUN* are partly **dissociation-inducible** — see artefacts. |
| Anti-inflammatory (validation only) | *C1QA/B/C*, *APOE*, *SELENOP*, *MRC1*, *CD163*, *FOLR2*, *LYVE1*, *MAF* | Label absent from the discovery cohort; absence there is annotation, not biology. The "pro-/anti-inflammatory" dichotomy is a simplification of a continuum — avoid M1/M2 language in any output. |
| cDC | *CD1C*, *FCER1A*, *CLEC10A* (cDC2); *CLEC9A*, *XCR1*, *BATF3* (cDC1) | Single "cDC" label probably merges cDC1, cDC2 and *LAMP3*+/*CCR7*+ mature DC (**unverified**); do not claim a DC-subset-specific result from it. |
| Proliferating | myeloid markers + *MKI67*, *TOP2A*, *STMN1* | Cycling state across myeloid identities. |

### T/NK subtypes

| Subtype | Positive | Notes |
|---|---|---|
| CD4+ T cells | *CD3D*, *TRAC*, *IL7R*, *CD40LG*, *ANXA1*, *CCR7*/*SELL*/*TCF7* (naive/CM) | ***CD4* itself is poorly captured** and is also expressed by myeloid cells — never use *CD4* alone. |
| CD8+ T cells | *CD8A*, *CD8B*, *GZMK*, *GZMA*, *CCL5*, *NKG7*; tumour-exhausted state adds *PDCD1*, *CTLA4*, *HAVCR2*, *LAG3*, *TIGIT*, *ENTPD1*, *LAYN*, *TOX*, *CXCL13* | Resident-memory markers *ITGAE*, *ZNF683*, *CD69* mark normal-mucosa CD8. |
| Regulatory T cells | *FOXP3*, *IL2RA*, *CTLA4*, *TNFRSF4*, *TNFRSF18*, *IKZF2*, *BATF*, *LAYN*, *TNFRSF9* | ***FOXP3* detection is sparse** in 3' data: many true Tregs have zero *FOXP3* counts, and *CTLA4*/*IL2RA*/*TNFRSF4* are also induced on activated conventional CD4+ T cells. Treg fraction is therefore sensitive to the annotation method. Functionally, FOXP3-high "eTreg" and FOXP3-low non-suppressive populations have opposite prognostic associations in CRC [CITATION NEEDED: crc-treg — Saito, 2016, *Nature Medicine*, doi:10.1038/nm.4086] — 3' scRNA-seq cannot reliably separate them, which caps what the exploratory aim can claim. |
| T helper 17 cells | *IL17A*, *IL23R*, *CCR6*, *KLRB1*, *IL26*, *CTSH*, *RORC* | *RORC* and *IL17A* are very sparsely detected; label likely rests on *KLRB1*/*CCR6* (**unverified**). |
| T follicular helper cells | *CXCL13*, *CXCR5*, *PDCD1*, *TOX2*, *ICA1*, *BCL6* | ***CXCL13* is shared with exhausted CD8+ T cells** — Tfh/CD8-exhausted confusion is the single most common T-cell mislabel in tumour data. In normal mucosa a genuine Tfh signal should co-occur with germinal-centre B cells; in tumour it may not. |
| gamma delta T cells | *TRDC*, *TRGC1*, *TRGC2*, *KLRD1*, *TRDV1/2* | *TRDC*/*TRGC* transcripts appear at low level in αβ T and NK cells and in ambient RNA; small γδ clusters are frequently artefactual. |
| NK cells | *NKG7*, *GNLY*, *KLRD1*, *KLRF1*, *TYROBP*, *FCGR3A*, *FGFBP2*, *NCAM1*(low) | Should be low for *CD3D*/*TRAC*, but ambient *CD3D* is common; ILC1/ILC3 may hide here. |

### B subtypes

| Subtype | Positive | Should be absent |
|---|---|---|
| CD19+CD20+ B cells | *MS4A1*, *CD79A*, *CD79B*, *BANK1*, *CD74*, *HLA-DRA*; naive *TCL1A*, *IGHD*; memory *CD27*, *AIM2*; GC *AICDA*, *RGS13*, *MEF2B*, *MKI67* | *MZB1*-high, *SDC1* |
| IgA+ Plasma | *JCHAIN*, *IGHA1*, *IGHA2*, *MZB1*, *XBP1*, *DERL3*, *SDC1*, *PRDM1* | *MS4A1* |
| IgG+ Plasma | *IGHG1–4*, *MZB1*, *JCHAIN*, *XBP1*, *DERL3* | *MS4A1* |

Immunoglobulin genes (*IGKC*, *IGLC*, *IGHA1*, *IGHG1*) are the heaviest ambient species in gut libraries; a
non-plasma cluster "defined" by immunoglobulin expression is soup until proven otherwise.

---

## Known biology the results must be consistent with (positive controls)

Pre-specify these in the study plan. Each is stated as *population → direction in tumour vs normal*, with an
honest strength-of-evidence label. "Strong" = reproduced across multiple independent cohorts and assay types;
"moderate" = consistent but fewer independent sources; "contested" = direction depends on study or definition.

| # | Population / readout | Expected direction in tumour vs normal | Evidence strength |
|---|---|---|---|
| 1 | Tumour epithelium: terminal colonocyte markers *CA1*, *CA2*, *MS4A12*, *AQP8*, *GUCA2A*, *GUCA2B*, *CEACAM7* | **Down** vs normal epithelium | **Strong** — loss of differentiation is a defining feature of CRC; near-universal in CRC transcriptome data [CITATION NEEDED: crc-genomics] |
| 2 | Tumour epithelium: inferred copy-number alteration burden | **Present in tumour epithelium, essentially absent in normal mucosa epithelium and in all immune/stromal cells** | **Strong** — and doubles as a pipeline/label sanity check (immune cells must come out CNV-flat) |
| 3 | Fibroblasts: CAF/myofibroblast activation genes *FAP*, *POSTN*, *CTHRC1*, *INHBA*, *COL10A1*, *MMP11*, *THBS2* | **Up** in tumour fibroblasts | **Strong** in CRC [CITATION NEEDED: crc-caf-spp1 — Qi, 2022, *Nature Communications*, doi:10.1038/s41467-022-29366-6, PMID 35365629] |
| 4 | Fibroblasts: normal lamina propria program *ADAMDEC1*, *APOE*, *CXCL14* | **Down / diluted** in tumour fibroblasts | **Moderate** (direction consistent; exact marker set varies by study) |
| 5 | Myeloid: *SPP1*+/*TREM2*+ lipid-associated TAM state, as a fraction of myeloid cells | **Up** in tumour | **Strong** — reported in CRC specifically and across cancers [CITATION NEEDED: crc-caf-spp1; myeloid-pancancer] |
| 6 | T cells: regulatory T cells as a fraction of T cells | **Up** in tumour | **Strong** [CITATION NEEDED: crc-tcell; crc-treg] |
| 7 | CD8+ T cells: exhaustion program *PDCD1*, *CTLA4*, *HAVCR2*, *LAYN*, *ENTPD1*, *CXCL13* | **Up** in tumour CD8+ T cells; normal-mucosa CD8 skew to *GZMK*/*ITGAE* resident memory | **Strong** [CITATION NEEDED: crc-tcell] |
| 8 | Endothelium: tip-like EC (*ESM1*, *APLN*, *ANGPT2*) as a fraction of EC | **Up** in tumour | **Moderate–strong** (tumour angiogenesis is established; the single-cell tip-fraction estimate is noisy at these cell numbers) |
| 9 | Plasma cells: IgG+ / IgA+ plasma-cell ratio | **Up** in tumour (normal mucosa is IgA-dominated) | **Moderate** — direction is well supported, magnitude is very patient-variable and very sensitive to ambient immunoglobulin |
| 10 | Dissociation/stress program (*FOS*, *JUN*, *HSPA1A*…) scored per sample | **Should NOT differ systematically between tumour and normal** if the comparison is clean | **Technical control**, not biology: if it does differ, controls 3–9 are partly confounded |
| 11 | Batch/patient structure: every major cell type should be present in ≥ 2 patients per condition | **Yes** | **Technical control** — a "population" from one patient is a patient effect |

If 1, 2, 6 or 7 fail, assume the pipeline, the label join or the sample-condition mapping is broken before
entertaining any biological explanation.

**Contested / do not pre-specify as a control:** the direction of the pro-inflammatory (*IL1B*/*CXCL8*) myeloid
state. It is reported as tumour-enriched in several studies, but it overlaps heavily with the dissociation-stress
program and with blood monocyte contamination, so it is not a trustworthy pipeline check (**unverified** which way
Lee et al. reported it). Likewise Th17 fraction: direction in CRC depends on the marker definition.

---

## Known confounders and artefacts in this tissue/assay

1. **Dissociation stress genes.** Warm enzymatic digestion induces an immediate-early and heat-shock program:
   *FOS*, *FOSB*, *JUN*, *JUNB*, *JUND*, *EGR1*, *ATF3*, *IER2*, *NR4A1*, *DUSP1*, *ZFP36*, *SOCS3*, *HSPA1A*,
   *HSPA1B*, *HSPB1*, *HSP90AA1*, *DNAJB1*
   [CITATION NEEDED: dissoc-stress — van den Brink, 2017, *Nature Methods*, doi:10.1038/nmeth.4437]. The danger
   here is not that the program exists but that it is **confounded with the comparison**: tumour tissue is more
   fibrotic and typically needs longer or harsher digestion than normal mucosa, so a tumour-vs-normal DE result
   enriched for these genes may be a protocol difference. Mitigation: score the program per sample, report it
   alongside every DE result, and run the primary DE with these genes excluded as a sensitivity analysis.
2. **Ambient RNA ("soup").** The two biggest contributors in gut libraries are epithelial transcripts (*EPCAM*,
   *KRT8/18/19*, *PIGR*, *LGALS4*, *PHGR1*, *FABP1*, *REG4*, *MUC2*) and plasma-cell immunoglobulins (*IGKC*,
   *IGHA1*, *JCHAIN*, *MZB1*); haemoglobin (*HBB*, *HBA1/2*) is a third
   [CITATION NEEDED: soupx — Young & Behjati, 2020, *GigaScience*, doi:10.1093/gigascience/giaa151, PMID 33367645].
   Because epithelial and plasma-cell abundance *differs between tumour and normal*, the soup composition differs
   too, which can manufacture tumour-vs-normal differences inside immune and stromal clusters. Any claim that a
   non-epithelial population "expresses" an epithelial gene (or vice versa) requires an ambient control.
3. **Immunoglobulin genes specifically.** They dominate highly-variable-gene selection and can dominate pseudobulk
   DE. Exclude *IG*/*TR* V(D)J gene families from HVG selection and treat them as uninterpretable in DE unless the
   question is about plasma cells.
4. **What a "normal" sample actually contains.** Normal mucosa is not "tumour minus cancer". It contains lamina
   propria, muscularis mucosae and often lymphoid follicles, i.e. germinal-centre B cells, Tfh cells, naive B
   cells, ILC3 and large numbers of IgA plasma cells, plus enteric glia and smooth muscle. A tumour piece may
   instead contain entrapped normal crypts, necrotic/hypoxic zones and more blood. Several apparent "immune
   differences" are therefore architecture differences. Also unverified for these datasets: how far from the
   tumour the normal mucosa was taken, and whether it was endoscopic or surgical — this materially affects
   interpretation and is a question for the original protocol or a clinician.
5. **Sampling region (validation cohort).** GSE144735 separates tumour core, tumour border and normal. The border
   is a mixture of invasive front and adjacent normal tissue, and is exactly where myofibroblast and macrophage
   enrichment is expected to peak. Core and border must not be pooled into one "tumour" group without first
   showing they behave alike; and "border" is a sampling category, not a defined histological invasive front.
6. **Patient-level confounders.** Tumour site (proximal vs distal vs rectum), stage, MSI/MMR status, tumour
   mutational profile, age, sex, and especially **prior neoadjuvant chemoradiotherapy** (common in rectal cancer,
   and transformative for immune composition). Cohort is itself confounded with country, surgical practice, tissue
   handling and sequencing batch (Korean SMC vs Belgian KUL3). Whether each variable is in the GEO metadata is
   **unverified** and must be established at the data stage; variables that are unavailable should be named as
   residual confounders in the limitations, not quietly ignored.
7. **Annotation differences between cohorts.** The validation cohort has labels the discovery cohort does not
   (SPP1+A/SPP1+B, Anti-inflammatory). "Not replicated in the discovery cohort" may simply mean "not labelled
   there". Validation statements must be phrased against labels that exist in both.
8. **Cell-type fractions are compositional.** Fractions sum to one, so any genuine increase mechanically depresses
   every other fraction; a "decrease" in a population is not evidence that it decreased. Worse, the denominator is
   *cells recovered*, which depends on dissociation yield and on each cell type's fragility — colonic epithelium is
   notoriously fragile and plasma cells and immune cells survive dissociation better, and tumour versus normal
   tissue differ in how readily they dissociate. Consequences for the plan: (a) analyse fractions *within*
   compartment (e.g. Treg fraction of T cells) as well as overall; (b) use a compositional or count-based model
   (CLR/ILR, or Dirichlet-multinomial / beta-binomial on counts with per-sample totals as the offset); (c) test at
   patient level, using the paired design where it exists (10 matched patients in discovery, 6 in validation);
   (d) word every result as "fraction of recovered cells", never as cell density in tissue. Sequencing depth and
   cells per patient also vary by orders of magnitude, so precision varies between patients — weight accordingly.
9. **Doublets.** Epithelium+myeloid, epithelium+fibroblast and T+B doublets are frequent in unsorted solid-tissue
   data. Any cluster with a mixed marker signature (*EPCAM*+*LYZ*, *COL1A1*+*PTPRC*, *CD3D*+*MS4A1*) is a doublet
   until shown otherwise, and the EMT-like epithelial labels are the likeliest place for them to hide.
10. **Inherited QC.** Cells the original authors filtered out are simply not in these matrices; their QC thresholds,
    not ours, determine which rare and low-RNA populations (mast cells, neutrophils, plasmacytoid DC) can be seen
    at all. This is a hard ceiling on claims about rare-population abundance, and it should appear in the
    limitations rather than being discovered at review.

---

## Exploratory aim: myofibroblasts, SPP1+ macrophages and regulatory T cells

### Already described — treat as confirmation, not discovery

- **SPP1+ macrophages and FAP+ fibroblasts co-localise and are described as an interacting pair in CRC**, with
  spatial support, and the combination is associated with worse outcome
  [CITATION NEEDED: crc-caf-spp1 — Qi, 2022, *Nature Communications*, doi:10.1038/s41467-022-29366-6, PMID 35365629].
  Recovering a myofibroblast–SPP1+ macrophage association in these data reproduces that paper.
- **Lee et al. 2020 themselves report regulatory T cells, myofibroblasts and myeloid cells as the axis of an
  immunosuppressive microenvironment** shaped by cancer-cell-intrinsic programs
  [CITATION NEEDED: lee2020 — Lee, 2020, *Nature Genetics*, doi:10.1038/s41588-020-0636-z]. Any finding of that
  triad in these datasets is by construction a reproduction of the source paper and must be written as such.
- **Treg enrichment in CRC and its prognostic complexity** [CITATION NEEDED: crc-treg; crc-tcell].
- **Multicellular immune hubs / spatially organised CAF–myeloid–T neighbourhoods in CRC**, including a
  fibroblast–myeloid niche associated with T-cell exclusion
  [CITATION NEEDED: crc-hubs — Pelka, 2021, *Cell* 184:4734–4752.e20, doi:10.1016/j.cell.2021.08.003,
  PMID 34450029].
- **TGF-β-driven stromal programs and T-cell exclusion in CRC**
  [CITATION NEEDED: crc-tgfb — Tauriello, 2018, *Nature*, doi to be resolved by literature-scout] — **unverified**
  details; I am confident this literature exists and roughly what it reports, but not enough to state specifics.
- Commonly invoked axes the analyst will meet in ligand–receptor output and should recognise as *hypotheses in this
  context*, not findings: SPP1–CD44 and SPP1–integrin (*ITGAV*/*ITGB1*/*ITGB5*); CCL17/CCL22–CCR4 for Treg
  recruitment by myeloid cells; CXCL12–CXCR4 for fibroblast–lymphocyte positioning; TGFB1 signalling into
  fibroblasts and T cells; IL1B–IL1R1 from myeloid cells into fibroblasts.

**Implication for the hypothesis ledger:** novelty in this project can only live in the *patient-level quantitative
structure* (e.g. whether the three populations co-vary across patients after accounting for compositional
constraints and cohort), not in the existence of the interactions.

### Observations that would be biologically implausible (treat as artefact first)

- SPP1+ macrophage fraction **higher in normal mucosa than in tumour**, or CAF activation genes (*FAP*, *COL10A1*,
  *POSTN*) **higher in normal-mucosa fibroblasts** — expect a label-join or condition-mapping error.
- Tregs with uniformly **zero** *FOXP3*, *IL2RA*, *CTLA4* and *TNFRSF4* — a mislabelled activated CD4 cluster.
- "SPP1+ macrophages" whose *SPP1* signal is accompanied by high *EPCAM*/*KRT* and not by *TREM2*/*APOE*/*APOC1* —
  ambient or doublet.
- Myofibroblasts with broad *PTPRC* expression, or macrophages with broad *COL1A1* — doublets.
- CMS-labelled malignant epithelial cells appearing in large numbers in **normal** samples.
- A tumour-vs-normal effect that disappears when any **single patient** is dropped (and conversely, an effect
  present in every patient with an implausibly tight spread, which suggests a shared technical driver).
- Ligand–receptor "interactions" between populations that never co-occur in the same sample, or interaction scores
  reported without a permutation null and without per-patient reproducibility.
- Perfect or near-perfect negative correlation between two cell fractions — most likely the compositional
  constraint, not mutual exclusion.
- Any correlation between fractions that is driven by total cell number per sample.

---

## Interpretation limits (what this data type can and cannot say)

- **Transcript ≠ protein ≠ activity.** *SPP1* mRNA in a macrophage is not secreted osteopontin; *FOXP3* mRNA is not
  suppressive function; *TGFB1* mRNA is not active TGF-β (which is activation-gated post-translationally).
- **Dissociated cells have no spatial information.** Two populations in the same library were in the same piece of
  tissue, not necessarily in contact. Co-localisation claims need spatial transcriptomics or multiplex imaging.
- **Ligand–receptor tools score co-expression, not signalling.** They have no directionality, no distance, and no
  null model unless one is supplied; they generate hypotheses only.
- **Composition is relative and yield-dependent** (see artefact 8). No statement about cell numbers per unit tissue
  is supportable from these data.
- **Cross-sectional.** No temporal ordering; trajectories and pseudotime over tumour-vs-normal cells describe
  transcriptional similarity, not progression in a patient.
- **Patient-confounded and underpowered for subgroup work.** 23 + 6 patients cannot support MSI-, stage- or
  site-stratified microenvironment claims; such analyses are hypothesis-generating at best.
- **Observational, non-perturbed.** No causal claim about any interaction is available; use associative verbs only
  (`manuscript/claims.md` governs wording).
- **No outcome data assumed.** Whether survival or treatment-response annotation accompanies these matrices is
  **unverified**; without it, no prognostic claim is possible.
- **What would actually test the exploratory hypotheses:** spatial transcriptomics or multiplex IHC on CRC sections
  for myofibroblast–SPP1+ macrophage–Treg triads; an independent CRC single-cell cohort with harmonised
  annotation; organoid–fibroblast–macrophage co-culture with SPP1 or TGF-β blockade; and, for causality, mouse
  models with conditional *Spp1* or *Tgfb1* perturbation. All of these are wet-lab or clinical work beyond this
  project, and their feasibility and ethics are the PI's and collaborators' call.

---

## Open mechanistic questions our data could inform (as hypotheses only)

1. Do myofibroblast, SPP1+ macrophage and Treg fractions co-vary **across patients** beyond what the compositional
   constraint and cohort membership explain? (**hypothesis**; testable here, with a compositional model and a
   leave-one-patient-out check.)
2. Is the co-variation stronger at the tumour **border** than at the core in the validation cohort?
   (**hypothesis**; directly testable, n=6, so descriptive at best.)
3. Does epithelial CMS-like program composition within a patient track with the myeloid/stromal/Treg structure, as
   the source paper proposes? (**hypothesis**; this is a reproduction of Lee et al. 2020, not a new question.)
4. Are SPP1+A and SPP1+B (validation cohort) distinguishable by anything other than library depth and ambient
   content? (**hypothesis**; a useful negative control for the whole SPP1 story.)
5. Do normal-mucosa fibroblast programs (*ADAMDEC1*-type) and activated CAF programs behave as a replacement or as
   an addition? (**hypothesis**; requires within-fibroblast analysis rather than fractions.)

## Questions for the PI / collaborators (clinical and protocol expertise needed)

- Which patient-level clinical variables are actually present in the GEO metadata (site, stage, MSI, neoadjuvant
  therapy), and which must be declared as unmeasured confounders?
- How was "normal mucosa" sampled relative to the tumour in each cohort, and is it comparable between them?
- Should rectal patients (potential neoadjuvant exposure) be handled separately or flagged as a sensitivity
  analysis?
- Is a colorectal pathologist available to sanity-check the "tumour core vs border" interpretation?

---

## Domain review log

| Date | Review | Outcome |
|---|---|---|
| 2026-12-19 | Domain brief written (pre-G1) for the plan review — disease background, marker table for all author `Cell_subtype` labels, 11 pre-specified positive/technical controls, artefact and compositionality section, exploratory-aim prior art and implausibility list, interpretation limits. | Brief complete; blocked on `refs/references.bib` being empty — all 10 reference keys listed above need `literature-scout` verification before any of them may be cited downstream. Plan review to follow in `docs/domain-review.md`. |
