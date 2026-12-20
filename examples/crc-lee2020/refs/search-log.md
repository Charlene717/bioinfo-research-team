# Search log

Date of all searches: 2026-12-19. Verification used PubMed E-utilities (esearch, esummary, efetch) and the Crossref REST API (works record, `update-to`, `relation`). No contact details were sent to any service.

| # | Source | Query (verbatim) | Hits | Outcome |
|---|---|---|---|---|
| 1 | PubMed efetch | PMID 32451460 | 1 | Target paper abstract and reference list retrieved |
| 2 | PubMed esearch | `Single-cell and spatial analysis reveal interaction of FAP+ fibroblasts and SPP1+ macrophages in colorectal cancer[ti]` | 1 | Qi 2022, PMID 35365629 |
| 3 | PubMed esearch | `Spatially organized multicellular immune hubs in human colorectal cancer[ti]` | 1 | Pelka 2021 |
| 4 | PubMed esearch | `Single-cell analyses inform mechanisms of myeloid-targeted therapies in colon cancer[ti]` | 1 | Zhang 2020 |
| 5 | PubMed esearch | `Reference component analysis of single-cell transcriptomes elucidates cellular heterogeneity in human colorectal tumors[ti]` | 3 | Li 2017 selected (28319088); other two hits (36536257, 30420650) not examined, likely related reports |
| 6 | PubMed esearch | `The consensus molecular subtypes of colorectal cancer[ti]` | 98 | Too many; Guinney 2015 retrieved by known PMID 26457759 and confirmed by esummary/Crossref |
| 7 | PubMed esearch | `Single-cell and bulk transcriptome sequencing identifies two epithelial tumor cell states[ti]` | 1 | Joanito 2022 |
| 8 | PubMed esearch | `Refining colorectal cancer classification and clinical stratification through a single-cell atlas[ti]` | 2 | Khaliq 2022 article (35538548) and erratum (35831907) |
| 9 | PubMed esearch | `Stromal gene expression defines poor-prognosis subtypes in colorectal cancer[ti]` | 2 | Calon 2015 (25706628) and companion Isella 2015 (25706627, retrieved by sequential PMID) |
| 10 | PubMed esearch | `Lineage tracking reveals dynamic relationships of T cells in colorectal cancer[ti]` | 1 | Zhang 2018 |
| 11 | PubMed esearch | `Confronting false discoveries in single-cell differential expression[ti]` | 1 | Squair 2021 |
| 12 | PubMed esearch | `Muscat detects subpopulation-specific state transitions from multi-sample multi-condition single-cell transcriptomics data[ti]` | 1 | Crowell 2020 |
| 13 | PubMed esearch | `scCODA compositional single-cell data[ti]` | 1 | Buttner 2021 |
| 14 | PubMed esearch | `Milo differential abundance k-NN graphs[ti]` then `Differential abundance testing on single-cell data using k-nearest neighbor graphs` | 0 then 1 | Dann 2022 |
| 15 | PubMed esearch | `Comparison of methods and resources for cell-cell communication inference from single-cell RNA-Seq data[ti]` | 1 | Dimitrov 2022 |
| 16 | PubMed esearch | `CXCL9:SPP1 macrophage polarity[ti]` then `Bill CXCL9 SPP1 macrophage polarity human cancers Science 2023` | 0 then 1 | Bill 2023 |
| 17 | PubMed esearch | `TGFbeta drives immune evasion in genetically reconstituted colon cancer metastasis[ti]` | 1 | Tauriello 2018 |
| 18 | PubMed esearch | `Best practices for single-cell analysis across modalities[ti]`, then with author/journal words | 0 then 1 | Heumos 2023 |
| 19 | PubMed esearch | `Deciphering cell-cell interactions and communication from gene expression[ti]` | 3 | Armingol 2021 (33168968) |
| 20 | PubMed esearch | `Efremova CellPhoneDB ...`; `Zimmerman pseudoreplication mixed model single-cell` | 1; 1 | Efremova 2020; Zimmerman 2021 |
| 21 | PubMed esearch | `colorectal cancer SPP1 macrophages fibroblasts single-cell` | 34 | Screened top 4 by title; mostly 2026 papers on other angles; none added |
| 22 | PubMed esearch | `colorectal cancer regulatory T cells fibroblasts single-cell RNA sequencing tumor microenvironment` | 14 | Top 4 screened by title; none added (not directly about the three-way question) |
| 23 | PubMed esearch | `colorectal cancer cancer-associated fibroblast macrophage crosstalk spatial transcriptomics` | 7 | Review of CRC metastasis crosstalk (Tang 2026) added as currency reference |
| 24 | PubMed esearch | `Spatial transcriptomics colorectal cancer SPP1 FAP` | 2 | Qi 2022 plus a lung-cancer paper (excluded: not CRC) |
| 25 | PubMed esearch | `myofibroblast regulatory T cells colorectal cancer TGF-beta` | 1 | Not examined further; no direct hit found for a three-way analysis |
| 26 | PubMed esearch | `pseudobulk differential expression single-cell benchmark`; `pseudoreplication single-cell differential expression Zimmerman` | 10; 1 | Newer 2026 methods items not added (not needed for the plan) |
| 27 | PubMed esearch | `Jin inference and analysis of cell-cell communication using CellChat` | 10 | Free-text search failed to surface it first; CellChat 2021 retrieved by PMID 33597522 and verified |
| 28 | NCBI GEO (E-utilities, db=gds) | `GSE132465[ACCN]`, `GSE144735[ACCN]` | 1 each | Series summaries, sample counts, linked PMID 32451460 confirmed; the GEO web pages were blocked by a browser check |
| 29 | Journal page (nature.com) | article page of Lee 2020 | n/a | Abstract and figure titles only (subscription preview) |
| 30 | Europe PMC REST | `EXT_ID:32451460`; Qi, Khaliq, Joanito | n/a | Lee 2020 not in PMC; the three others are open access; Europe PMC full-text endpoint returned HTTP 500 so PMC E-utilities (db=pmc) was used instead |
| 31 | WebSearch | Lee 2020 results keywords (myofibroblasts, Tregs, SPP1) | 10 | Only publisher/repository landing pages; no usable results text |
| 32 | Crossref | 25 DOIs, works endpoint | 25/25 | All resolved; title, first author and year consistent; no retraction notice; erratum for Khaliq 2022 (separate record) |

Note on query 27: the PMID in the table row is only a reminder; the verified PMID used in `references.bib` is 33597522 (Crossref DOI 10.1038/s41467-021-21246-9, PubMed title and first author Jin S matched).

## Excluded or not pursued

- Lung-cancer and pan-cancer SPP1/FAP papers (not CRC; outside scope).
- 2026 primary studies from title screening only (EOCRC, MSS ecosystem, P4HA1+ fibroblasts, liver metastasis niches): not read, so not cited.
- doi.org content negotiation: blocked in this environment; BibTeX was generated from Crossref's transform endpoint and year fields corrected to the PubMed print year for three records (Dann 2022, Armingol 2021, Dimitrov 2022).
- Not searched: bioRxiv/medRxiv preprints for newer CRC atlases; OpenAlex; Semantic Scholar. The gap analysis is therefore not exhaustive.
- Full text of Lee 2020: unavailable.
