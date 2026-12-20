# Literature review: stromal, myeloid and Treg compartments of colorectal cancer in single-cell data

Prepared 2026-12-19. Scope: the literature basis for reproducing Lee et al. 2020 from GSE132465 / GSE144735 and for judging novelty of follow-up hypotheses. All 25 records below were resolved against PubMed and Crossref in this session (no retractions or `update-to` notices; one erratum is noted for Khaliq 2022). Text paraphrased; keys refer to `refs/references.bib`.

## Evidence limits

- Lee 2020 itself (`lee2020lineage`): abstract, figure titles and GEO summaries only; the article is not open access. All statements about its results are abstract-level.
- Qi 2022, Khaliq 2022 and Joanito 2022 were read in open-access full text (PMC) for the parts cited. All other entries: PubMed abstract only.
- Tang 2026 is a very recent review (abstract only); it is listed for currency, not for any specific claim.

## 1. Target paper

- **`lee2020lineage`** (Nat Genet 2020; PMID 32451460). Single-cell profiling of 91,103 unsorted cells from 23 Korean and 6 Belgian patients. The abstract reports cancer-cell programmes resembling normal differentiation, genetic alterations linked to immunosuppressive niches built by regulatory T cells, myofibroblasts and myeloid cells, and a reconstructed intercellular network. Data: GSE132465 (23 patients, 33 samples, 63,689 cells; 10 matched normals) and GSE144735 (6 patients, core/border/normal, 27,414 cells). Limitation relevant to us: small paired sample (10 and 6 patients); descriptive, no functional test in the abstract.

## 2. Closely related CRC single-cell studies

- **`li2017rca`** (Nat Genet 2017). Earlier single-cell study of 11 tumours with matched normal mucosa; two CAF subtypes, EMT-related genes raised only in tumour-derived CAFs, and single-cell signatures that split bulk-defined subtypes by survival. Predecessor for the stromal claims.
- **`zhang2018tcell`** (Nature 2018). 11,138 T cells from 12 patients with TCR tracking; most tumour-infiltrating Tregs are clonally exclusive, some are linked to Th clones; CXCL13+BHLHE40+ Th1-like cells are enriched in MSI tumours. Key support for Treg expansion in tumour (R7, R8).
- **`zhang2020myeloid`** (Cell 2020). Myeloid and stromal populations in CRC; specific macrophage and cDC subsets act as signalling hubs; anti-CSF1R depletes inflammatory macrophages but spares pro-angiogenic ones in mouse and human. Supports myeloid reprogramming (R4-R6).
- **`qi2022fap`** (Nat Commun 2022). Profiles 54,103 cells and re-uses GSE132465 and GSE144735. Reports tumour-specific FAP+ fibroblasts and SPP1+ macrophages that correlate across 14 cohorts (2,550 samples), co-localise by immunofluorescence and spatial transcriptomics, and may be coupled through chemerin, TGF-beta and IL-1; high FAP or SPP1 expression was associated with less benefit from anti-PD-L1 in one cohort. Direct comparator for R4, R11 and the follow-up myofibroblast-macrophage question. Note its myofibroblast subset MFAP5+ was higher in adjacent normal tissue, a label-definition warning for R1.
- **`pelka2021hubs`** (Cell 2021). 371,223 cells from 62 patients (MMRp and MMRd); 88 cell subsets and 204 expression programmes; programmes co-varying across tumours identify spatially organised hubs, including a myeloid-attracting hub at the luminal interface and an MMRd-enriched hub with activated T cells. Method precedent for patient-level co-variation of programmes (R10, R11).
- **`khaliq2022atlas`** (Genome Biol 2022; erratum `khaliq2022correction`). 487,829 cells across several cohorts including Lee 2020; reports a tumour-immune-stromal continuum rather than discrete CMS classes, and high CAF plus C1Q+ TAM content with poor outcome. **Contradicting evidence**: re-analysing Lee's Korean and Belgian data it found no alignment of tumour epithelial cells with CMS classes, contrary to the original; not in our target list but a caution on CMS-based claims.
- **`joanito2022icms`** (Nat Genet 2022). 373,058 cells from 63 patients; two intrinsic epithelial subtypes (iCMS2, iCMS3) refine CMS, with a fibrosis axis in the proposed IMF classification. Shows the epithelial/stromal separation of CMS signal.
- **`bill2023cxcl9spp1`** (Science 2023). In head and neck cancer, macrophage polarity defined by CXCL9 versus SPP1 expression tracks prognosis and organises a tumour-wide network of programmes; extended to other cancers. Not CRC-specific; context for the SPP1 macrophage axis.
- **`tang2026metastasis`** (Biomolecules 2026, review). Single-cell plus spatial studies of CRC metastasis crosstalk; currency check only.

## 3. Bulk-transcriptome and mechanism background

- **`guinney2015cms`** (Nat Med 2015). Defines the four consensus molecular subtypes; CMS4 is the mesenchymal, stroma-rich subtype.
- **`calon2015stroma`** and **`isella2015stroma`** (Nat Genet 2015, back-to-back). Show that the stromal compartment, not tumour cells, drives much of the poor-prognosis signal in bulk CRC expression subtypes. Basis for expecting a stromal composition effect.
- **`tauriello2018tgfb`** (Nature 2018). In genetically reconstituted mouse CRC metastasis, TGF-beta signalling in the microenvironment drives T-cell exclusion and immune evasion. Mechanistic anchor for the stromal-immune link (mouse, not human single-cell).

## 4. Methods references needed later

- Pseudobulk differential expression: **`squair2021pseudobulk`** (single-cell DE methods that treat cells as replicates produce false discoveries; pseudobulk methods agree better with matched bulk data), **`crowell2020muscat`** (multi-sample, multi-condition framework including pseudobulk and mixed models), **`zimmerman2021pseudorep`** (pseudoreplication bias and a mixed-model remedy).
- Compositional analysis: **`buttner2021sccoda`** (Bayesian model for cell-type proportions, requires a reference or considers compositional constraints), **`dann2022milo`** (neighbourhood-level differential abundance without hard cluster labels). Pitfall to apply in this project: a rise in one subtype fraction forces others down; fractions from small samples are noisy; tissue dissociation distorts cell-type recovery; with 6 to 10 pairs, p-values are coarse (see `docs/reproduction-targets.md`).
- Ligand-receptor inference and limits: **`armingol2021deciphering`** (review of principles and limits), **`dimitrov2022liana`** (methods and resources agree poorly; output depends heavily on the database and scoring), **`efremova2020cellphonedb`** and **`jin2021cellchat`** (the two widely used tools). Limits to carry forward: predictions rest on RNA, not protein or spatial proximity; sensitive to the resource chosen; they generate hypotheses only.
- General workflow: **`heumos2023bestpractices`** (best-practice review for single-cell analysis).

## 5. Gap analysis (for the exploratory aim)

**Already answered or heavily reported in the literature (not novel):**
1. Tumour enrichment of SPP1+ macrophages and of FAP+/activated fibroblasts in CRC, and their positive co-abundance across cohorts, including spatial co-localisation (`qi2022fap`; related SPP1 macrophage work in `bill2023cxcl9spp1`).
2. Predicted TGF-beta, IL-1 and chemerin routes between fibroblasts and SPP1 macrophages, and the link of FAP/SPP1 high tumours to poor anti-PD-L1 benefit (`qi2022fap`, one cohort).
3. Tumour-infiltrating Treg abundance and clonal structure in CRC (`zhang2018tcell`), and stromal/TGF-beta control of T-cell exclusion (`tauriello2018tgfb`, `calon2015stroma`).
4. Programme co-variation across tumours and spatial hubs (`pelka2021hubs`) and CMS or iCMS refinement by cell composition (`khaliq2022atlas`, `joanito2022icms`).
5. Re-analysis of GSE132465 and GSE144735 itself is not new (`qi2022fap`, `khaliq2022atlas`); a plain re-count of tumour-vs-normal fractions will not be a novel finding. The contribution of this project is patient-level reproducibility and transparency.

**Open or only weakly addressed (candidates for hypotheses, not claims):**
1. Three-way structure: is Treg abundance statistically linked to the myofibroblast-SPP1 macrophage pair at the patient level, after accounting for total T-cell and stromal recovery? I found pairwise links reported, but did not find in my searches a patient-level test of the three-way relationship in these cohorts. This search was not exhaustive (see search log); absence from my results is not proof.
2. Direction and specificity of fibroblast-to-macrophage-to-Treg signalling: ligand-receptor predictions exist for fibroblast-macrophage pairs; whether the same ligand-receptor axes also connect fibroblasts or SPP1 macrophages to Tregs, and whether this holds in a second cohort, remains untested in what I retrieved. Needs orthogonal (spatial or functional) evidence.
3. Tumour border versus core: whether the stromal-myeloid-Treg pattern strengthens from normal to border to core in the Belgian samples is, as far as I found, not systematically tested at the patient level.
4. Cohort and label portability: how robust the authors' subtype labels are across the two cohorts (given the contradicting CMS re-analysis in `khaliq2022atlas`).

Any result from this project on points 1 to 4 must be written as a hypothesis for later testing; mechanisms cannot be established from public RNA data alone.

## 6. Must-cite shortlist

`lee2020lineage`, `qi2022fap`, `pelka2021hubs`, `zhang2018tcell`, `zhang2020myeloid`, `khaliq2022atlas` (with erratum note), `squair2021pseudobulk`, `buttner2021sccoda`, `dimitrov2022liana`, `guinney2015cms`.

## 7. Open questions for the team

- Obtain the full text of Lee 2020 to confirm or correct R1 to R12 wording (confidence column in `docs/reproduction-targets.md`).
- Confirm in the GEO annotation tables which `Cell_subtype` values exist for Stromal cells, Myeloids and T cells; the target wording assumes the labels named in the project brief.
- Decide whether Milo-style neighbourhood tests are run as a sensitivity analysis or omitted (compute limit: 2 cores, about 8 GB RAM).
