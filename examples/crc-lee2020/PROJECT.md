# PROJECT: crc-lee2020

| Field | Value |
|---|---|
| Research question | Can the tumour-versus-normal microenvironment changes reported for colorectal cancer by Lee et al. 2020 (Nat Genet, doi:10.1038/s41588-020-0636-z) be reproduced from the public count data at the patient level, do they hold in the independent cohort, and which follow-up hypotheses do the data support? |
| PI / corresponding author | Chia-Jung Chang (repository owner); this is a public worked example of the bioinfo-research-team plugin |
| Target venue (class) | none — worked example; scope ends at figures and report (no manuscript) |
| Data class | public (GEO GSE132465 discovery, GSE144735 validation; processed, de-identified count matrices and author annotations) |
| IRB / ethics approval | not required: public de-identified data |
| Started | 2026-12-19 |
| Current phase | 0 Setup → 1 Literature → 2 Plan → 3 Data → 4 Analysis → 5 Figures → 6 Manuscript → 7 Review → 8 Reproducibility → 9 Submission → 10 Revision |
| Gates passed | G1 ☑ G2 ☑ G3 ☐ G4 ☐ G5 ☐ |
| Gate check | run `make gates` — recomputes the gates from the report files; ☑ above must agree with it |

## Aims
1. Reproduce, at the patient level, the tumour-versus-normal cell-composition and expression changes reported in the discovery cohort (SMC, GSE132465).
2. Test the same pre-specified statements in the independent cohort (KUL3, GSE144735).
3. Exploratory: pre-listed follow-up analyses that end in a hypothesis ledger (hypotheses to test, not established mechanisms).

## Current status (keep to ~10 lines; update at the end of every work session)
- 2026-12-19: project scaffolded; scope approved by the PI (reproduce → validate → hypotheses; author annotations are the primary labels; stop once at G1; ends at figures, interactive page and bilingual report).
- 2026-12-19: G1 passed. Plan audited in three rounds (REVISE, REVISE, APPROVE WITH CHANGES; C1-C14 confirmed) and reviewed by the domain expert; tagged `g1-plan-approved`. Next: data acquisition, then Aims 1-3.
- 2026-12-19: data acquired and verified (C1 PASS; C8 PASS after amendment 1). Next: Aims 1-2.
- Compute: one cloud machine, 2 cores, about 8 GB RAM, Python only (no R).

## Open decisions for the PI
- [ ] Full text of the target paper (`lee2020lineage`): the team could not reach it. PI asked to download it through an institutional subscription and supply the PDF (`refs/fulltext/lee2020lineage.pdf`; list in `refs/fulltext/NEEDED.md`). If supplied, `literature-scout` re-checks R1-R12 against it; any change to a target is a plan amendment (decision-log row + tag `g1-plan-amend-<n>`). Until then every target keeps its abstract-level label.
- [x] Approve the study plan (Gate G1) — approved 2026-12-19 with all defaults (P1-P12).

## Decision log
| Date | Decision | Rationale | By |
|---|---|---|---|
| 2026-12-19 | Project created | — | user |
| 2026-12-19 | Dataset: colorectal cancer, Lee et al. 2020 (GSE132465 + GSE144735) | PI chose it from three verified public options; no overlap with ongoing unpublished work | PI |
| 2026-12-19 | Author cell annotations are the primary labels; own re-clustering is a sensitivity analysis only | memory limit of the machine; keeps the reproduction comparable with the paper | PI |
| 2026-12-19 | New observations are reported as hypotheses only | re-analysis of public data cannot establish mechanism | PI |
| 2026-12-19 | No cross-model (Codex) review | PI decision | PI |
| 2026-12-19 | Plan amendment 1 (post-data, control only; tag `g1-plan-amend-1`): numeric rule for the pair-identity control C8; the 20-cell composition minimum counts usable parent cells | the frozen plan had no detection rule for C8 and the 1-UMI default flagged 7 of 22 pairs from stray UMIs; decided from sex-gene counts only, before any target outcome was seen (`docs/stats-audit/plan-amendment-1.md`) | biostatistician / orchestrator; PI informed |
| 2026-12-19 | Plan amendment 2 (pre-outcome; tag `g1-plan-amend-2`): rule gaps found while coding Aims 1-2 closed before any script was run — C2 marker lists and a robust should-be-absent rule, numeric C7 rule, z-score scope, R11 gate eligibility, zero tolerance, trap gate hardening | the frozen plan was silent or not implementable at 18 points; the literal C2 rule would stop the T-cell compartment from ambient RNA alone (`docs/stats-audit/plan-amendment-2.md`) | biostatistician / orchestrator; PI informed |
| 2026-12-19 | C6 STOP fired (8 of 8 usable pairs down, but only 8 usable; rule needs 9). **Pre-registered result: stopped at C6, no verdict issued.** Aims 1-3 continue only as a labelled deviation analysis under post-data amendment 3 (tag `g1-plan-amend-3`) | the STOP fired on usability, not direction; auditor found no mapping problem and recommended keeping the STOP as the record (`docs/stats-audit/c6-stop-assessment.md`) | PI (chose "stop as the formal result + deviation analysis") |
| 2026-12-19 | Standing rule from the PI: when a key paper's full text cannot be reached, ask the PI to download it (or hand over a ready-to-run command) before relying on the abstract | the target paper was read at abstract level only; added `tools/fetch_fulltext.py` and `refs/fulltext/NEEDED.md` | PI |
| 2026-12-19 | G1: study plan approved with all defaults (P1-P12), incl. the conservative scorecard (9 of 10 usable pairs; annotation-sanity rows in their own family), consistency-only validation, and abstract-level provenance of the targets as a permanent caveat | plan audit round 3 APPROVE WITH CHANGES, changes confirmed | PI |

## Key files
- Plan: `docs/study-plan.md` · Domain brief: `docs/domain-brief.md` · Audits: `docs/stats-audit/round-N.md` · Results: `results/RESULTS-SUMMARY.md` (+ `results/summary/aim-N.md`) · Manuscript: `manuscript/manuscript.md` · Repro: `docs/reproducibility-report.md`
