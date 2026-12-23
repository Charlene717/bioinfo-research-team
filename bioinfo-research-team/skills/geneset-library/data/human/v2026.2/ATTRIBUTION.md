# Attribution and licences - MSigDB 2026.2.Hs (human)

Built 2026-12-22 by `scripts/build_library.py` from MSigDB release **2026.2.Hs** (release date Oct 15, 2026; gene mapping Ensembl 116).
Public reference data only; no human-subject data.

## How to cite
- MSigDB: Subramanian A, et al. Gene set enrichment analysis. PNAS 2005 (PMID 16199517);
  Liberzon A, et al. Molecular signatures database (MSigDB) 3.0. Bioinformatics 2011 (PMID 21546393);
  Liberzon A, et al. The Molecular Signatures Database hallmark gene set collection. Cell Syst 2015 (PMID 26771021);
  Castanza AS, et al. Extending support for mouse data in MSigDB. Nat Methods 2023 (PMID 37704782).
- Also cite the original source of every collection you use (table below) and, per set, the PMID in `geneset_metadata.tsv.gz`.
- State the version in the text: "MSigDB 2026.2.Hs".

## Licence
MSigDB 2026.2.Hs is distributed under Creative Commons Attribution 4.0 (CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/); the terms are at https://www.gsea-msigdb.org/gsea/msigdb_license_terms.jsp
(read 2026-12-21). Redistribution here is a repackaging (gzip, sorted, plus metadata/hierarchy tables derived from it);
no set content was altered. Retain this notice when you redistribute.

## Bundled in the skill (core) - CC BY 4.0
| Collection | Sets | Original source |
|---|---|---|
| C2:CP | 19 | Canonical pathways, hand-picked from pathway databases |
| C2:CP:PID | 196 | NCI Pathway Interaction Database (archived) |
| C2:CP:REACTOME | 1867 | Reactome (https://reactome.org), pathway entries re-expressed as gene sets |
| C2:CP:WIKIPATHWAYS | 927 | WikiPathways (https://www.wikipathways.org) |
| C4:3CA | 148 | Curated Cancer Cell Atlas meta-programs (https://www.weizmann.ac.il/sites/3CA) |
| C5:GO:BP | 6905 | Gene Ontology Biological Process (https://geneontology.org), CC BY 4.0 |
| C5:GO:CC | 1094 | Gene Ontology Cellular Component, CC BY 4.0 |
| C5:GO:MF | 1918 | Gene Ontology Molecular Function, CC BY 4.0 |
| C6 | 189 | Oncogenic signatures (MSigDB; experimentally derived perturbation signatures) |
| C8 | 866 | Cell-type signatures curated from single-cell studies; per-set PMID in metadata |
| H | 50 | Hallmark: Liberzon et al. 2015 Cell Syst (PMID 26771021), derived from MSigDB founder sets |

## Extended pack (separate download) - CC BY 4.0
| Collection | Sets | Original source |
|---|---|---|
| C1 | 302 | Positional gene sets by cytogenetic band |
| C2:CGP | 3560 | Published chemical and genetic perturbation signatures; per-set PMID in metadata |
| C3:MIR:MIRDB | 2377 | miRDB predicted microRNA targets |
| C3:MIR:MIR_LEGACY | 221 | Legacy microRNA-target sets (MSigDB, earlier releases) |
| C3:TFT:GTRD | 504 | GTRD transcription-factor ChIP-seq targets |
| C3:TFT:TFT_LEGACY | 610 | Legacy transcription-factor-target sets (MSigDB) |
| C4:CGN | 427 | Cancer gene neighbourhoods (Subramanian et al. 2005 PNAS, PMID 16199517) |
| C4:CM | 431 | Cancer modules (Segal et al. 2004 Nat Genet) |
| C5:HPO | 5932 | Human Phenotype Ontology (https://hpo.jax.org) |
| C7:IMMUNESIGDB | 4872 | ImmuneSigDB (Godec et al. 2016 Immunity) |
| C7:VAX | 347 | HIPC vaccine-response signatures |
| C9 | 62 | Computational perturbation signatures |

## KEGG MEDICUS - treated as CC BY-SA 4.0 (extended pack only, own folder)
790 sets. The DB's per-set `license_code` for these is
`CC-BY-4.0 (790)`, but the MSigDB licence page states that KEGG MEDICUS-derived sets
((c) 2009- 2023 Kanehisa Laboratories) are subject to CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/), and the DB's own
`gene_set_license` table defines a `CC-BY-SA-4.0` entry that no set uses (0 sets carry it). We follow the stricter reading: MEDICUS
is **not** in the core, is shipped only in the extended pack under `medicus_cc-by-sa-4.0/` with its own notice, and anything derived from it that
you redistribute must carry CC BY-SA 4.0 and the Kanehisa Laboratories attribution. Open question for the owner: whether to distribute it at all.

## Excluded - not redistributable here
| Collection | Sets | DB licence code |
|---|---|---|
| C2:CP:BIOCARTA | 292 | `BIOCARTA` |
| C2:CP:KEGG_LEGACY | 186 | `KEGG` |

KEGG_LEGACY sets are (c) 1995-2017 Kanehisa Laboratories, all rights reserved, provided to the Broad Institute under licence; BIOCARTA sets are
(c) 2000-2017 BioCarta, all rights reserved, subject to BioCarta's disclaimer. Obtain them yourself from MSigDB (users supply the file; see
`SKILL.md`, resolution order step 1). No KEGG_LEGACY or BIOCARTA set name or member list appears anywhere in this repository.

## Derived tables
- `hierarchy/` - fixed theme layer. Sources and their versions: `hierarchy/HIERARCHY_SOURCES.tsv`; coverage: `hierarchy/HIERARCHY_COVERAGE.tsv`.
  GO terms/relations (CC BY 4.0, Gene Ontology Consortium; cite Ashburner 2000 and the GO Consortium 2023), Reactome (see reactome.org for its
  licence), Hallmark categories (Liberzon 2015 Table 1).
- `gene_ids.tsv.gz` - symbol to NCBI gene id as in the MSigDB release.
- **The Reactome hierarchy layer is ABSENT in this build** (ReactomePathways.txt / ReactomePathwaysRelation.txt were not available); every Reactome set is UNASSIGNED in the fixed layer until `build_library.py` is re-run with `--reactome-pathways`, `--reactome-relation` and `--reactome-release`.
