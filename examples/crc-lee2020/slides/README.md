# crc-lee2020 walkthrough slides

*繁體中文版本：[README.zh-TW.md](README.zh-TW.md)*

This page shows the 26-slide walkthrough deck of the `crc-lee2020` worked example slide by slide. The example is a patient-level re-analysis of a public colorectal-cancer single-cell study (Lee et al. 2020, [PMID 32451460](https://pubmed.ncbi.nlm.nih.gov/32451460/); cohorts SMC = GSE132465 and KUL3 = GSE144735), run end to end by a team of AI agents with defined roles under a pre-registered plan. The point is the process, not the biology: what a pre-registered, audited pipeline does when its own rules fire against it. Each slide below is followed by what the presenter says; the speaker notes of the .pptx also hold the material for questions.

> **Pre-registered result: STOPPED at positive control C6. No verdict issued.**  
> All 8 usable matched pairs went in the expected direction (exact one-sided sign test p = 0.0039), but the frozen rule required at least 9 usable pairs. Everything else in the deck is a post-data deviation analysis (A3) chosen by the PI after the stop, or exploratory, and never replaces this result.

**Files**

- Slides: [English .pptx](crc-lee2020_walkthrough.en.pptx) · [English .pdf](crc-lee2020_walkthrough.en.pdf) · [Traditional Chinese .pptx](crc-lee2020_walkthrough.zh-TW.pptx) · [Traditional Chinese .pdf](crc-lee2020_walkthrough.zh-TW.pdf)
- Full report: [REPORT.md](../REPORT.md) (Traditional Chinese: [REPORT.zh-TW.md](../REPORT.zh-TW.md))
- Interactive results page: [interactive/crc-lee2020-results.html](../interactive/crc-lee2020-results.html) (download the file and open it locally in a browser; GitHub shows HTML as source text)
- Figures: [figures/output/](../figures/output/) with [legends](../figures/legends.md)
- Audits: [round 1](../docs/stats-audit/round-1.md), [round 2](../docs/stats-audit/round-2.md), [C6 stop assessment](../docs/stats-audit/c6-stop-assessment.md); claim-to-evidence map: [manuscript/claims.md](../manuscript/claims.md)
- Rebuild: `make slides` (runs `slides/build_deck.py` and `slides/export.sh`); visual QA record: [qc-log.md](qc-log.md)

---

### 1. A worked example, run end to end by an agent team

![slide 1](img/en/slide-01.png)

This deck walks through a finished worked example: an open-source team of AI agents, each with a defined role, carried out a bioinformatics study from plan to report. They re-analysed a published colorectal-cancer single-cell dataset. The biology is not the point, because most of it is already published. The point is what a pre-registered, audited pipeline does when its own rules fire against it. So the pre-registered result comes first: the study stopped at positive control C6 and issued no verdict. Everything after that is labelled either a post-data deviation analysis or exploratory. Along the way you will see what went wrong and what the process caught.

### 2. The pre-registered answer: the study stopped at control C6 and issued no verdict

![slide 2](img/en/slide-02.png)

Here is the whole answer on one slide. Positive control C6 asks whether markers of mature colon cells are lower in tumour epithelium than in matched normal epithelium. They were lower in all 8 usable pairs. But the frozen rule demanded at least 9 usable pairs, and only 8 existed, because two of the ten declared pairs had too few epithelial cells. So the control failed on usability, not on direction, and the plan said: stop. No target received a verdict. Everything else you will see is a separately labelled post-data deviation analysis, or exploratory, and never replaces this result.

### 3. Two public cohorts, the patient as the unit, and the authors' own cell labels

![slide 3](img/en/slide-03.png)

The question is simple: do the published findings of this colorectal-cancer study survive when each patient, rather than each cell, is the unit of analysis? Treating cells as independent samples inflates certainty, so every number here is one value per patient and class. We used two public cohorts: a Korean discovery cohort with ten tumour-normal pairs and a Belgian second cohort with core, border and normal tissue from each of six patients. We kept the authors' own cell labels. Twelve targets and eight controls were fixed in writing before any expression value was read.

### 4. Eight roles, five gates, and a plan frozen before the data were read

![slide 4](img/en/slide-04.png)

The team has eight roles: an orchestrator, a study designer, a data engineer, a lead analyst, a biostatistician, a domain expert, a figure designer, and the PI, who is the human with the final say. Work moves through five gates. At gate G1 the plan was approved and frozen. That plan fixed the estimand, a single primary test, every gene set, one numeric pass rule for each control, the ordered verdict lists and the multiple-testing family. The second cohort was declared a consistency check with no test. Gate G2 was the audited-results gate, and this example passed G1 and G2.

### 5. Three plan amendments: two before any target outcome, one after the stop

![slide 5](img/en/slide-05.png)

The plan changed three times, and the timing matters. Amendment one added a numeric detection rule for the pair-identity control. It was post-data but touched a control only, before any target outcome. Amendment two closed eighteen implementation gaps before any analysis script ran on real data. Amendment three came after the stop. It lets a clearly labelled deviation analysis run under an evidential bar instead of a pair count, while the pre-registered result stays as it was. The PI, not the agents, chose that path, and the biostatistician wrote the rule.

### 6. Controls run first; a failed gating control stops the analysis

![slide 6](img/en/slide-06.png)

This is the study flow. Data come in, the plan is frozen, and the controls run first. A gating control is a check that, if it fails, stops all biology, because it would mean something is wrong with the data or the pipeline. C6 is the one that fired. Two branches leave it. The thick grey box on the left is the pre-registered result: stopped, no verdict. The dashed box on the right is the post-data deviation analysis that amendment three allowed, covering Aim one in the discovery cohort, Aim two as a consistency check, and Aim three as exploratory hypotheses only.

### 7. C6: all 8 usable pairs went the right way, but the rule needed 9 pairs

![slide 7](img/en/slide-07.png)

Look at the panel on the left. Each row is one usable patient. The blue dot is normal epithelium, the vermillion square is tumour, and in every one of the eight rows the tumour score is lower, as biology predicts. So direction was fine. What failed was usability: the frozen rule demanded nine usable pairs and the data supplied eight. The auditor who wrote that rule later recorded that it was wrong, since it counted pairs instead of measuring evidence. The auditor laid out three options and their costs, and the PI chose to let the stop stand as the formal result while allowing a separate, labelled deviation analysis.

### 8. Other controls passed, but three only by a clause added before the outcomes

![slide 8](img/en/slide-08.png)

The other controls mostly passed, and the exceptions are worth seeing. C1 checked that every cell barcode joins one-to-one with its author label, in both cohorts. C8 checked pair identity using sex genes; zero of twenty-two pairs disagreed. C2 checks that marker genes rank where they should among the cell compartments. In this grid, dark cells are expected markers and light cells are markers that should be absent. The three hatched cells passed only through a ten-fold clause that amendment two had added, because ambient RNA makes myeloid cells carry epithelial transcripts. Under the literal old rule they would have failed.

### 9. The dissociation-stress flag points the reassuring way: stress is lower in tumour

![slide 9](img/en/slide-09.png)

This panel shows the dissociation-stress control, C4. Tissue dissociation itself switches on stress genes, so if tumour samples were more stressed than normal ones, stress could masquerade as a tumour effect. The control was flagged in four compartments. But look at the direction: the filled squares, which are the discovery cohort, sit left of zero, meaning the stress score is lower in tumour, not higher. So the flag cannot create a tumour-high result. What we do not claim is that tissue handling was equivalent: with ten pairs, no interval could be tight enough to show that.

### 10. C7 behaved as expected; C3 and the tip-like endothelium control carry caveats

![slide 10](img/en/slide-10.png)

Here are three more entries in the control record. C7 is a surrogate for chromosome-arm copy-number changes, built from pseudobulk expression. In seventeen of twenty-two evaluable tumours the expected arm pattern appears; each square is one tumour. C3, the ambient annex, failed for myofibroblasts in one of eight evaluable samples, but the only comparator was pericytes, which share contractile genes with myofibroblasts by construction, so this is a caveat on three targets and not evidence against the label. Finally, one descriptive control went backwards: tip-like endothelial cells were lower in tumour, which the domain expert reads as label semantics, not depletion.

### 11. Composition (A3): R1 and R7 are higher in tumour; R4 is uninformative, not negative

![slide 11](img/en/slide-11.png)

Each column is one target, plotted as the fraction of cells in a parent compartment. Lines join the two samples of one patient. For R1, myofibroblasts, nine of nine pairs are higher in tumour, but the normal samples hold between zero and four such cells, so the size is set by a continuity correction. We state direction only. R7, regulatory T cells, is higher in all ten pairs and is the cleanest row. R4 shows no difference, and it would be wrong to read that as no enrichment, as the next slide explains. All of this is a deviation analysis, A3, not a pre-registered verdict.

### 12. R4 is uninformative: normal-arm SPP1+ cells carry no SPP1 transcript

![slide 12](img/en/slide-12.png)

R4 is the row that looks like a negative result but is not one. On the left is the pre-registered definition: the paired difference sits near zero with an interval spanning zero. The domain expert noticed that the SPP1-positive cells in normal tissue have essentially no SPP1 transcript, so the label is mostly a misassignment there. On the right, a clearly post hoc re-tabulation keeps only cells with at least one SPP1 molecule, and the direction is the same in all ten pairs. We show it beside the primary row, never instead of it, and it changes no verdict.

### 13. Expression (A3): R3 and R9 genes are higher in tumour; SPP1 is direction only

![slide 13](img/en/slide-13.png)

This figure shows gene-level changes, tumour versus normal, as log2 fold change with and without adjusting for the dissociation-stress score. The solid squares are the main model. In the stromal compartment all five pre-specified CAF-activation genes are up. In CD8 T cells the checkpoint genes are up, although much of the all-T-cell change is composition rather than per-cell change. SPP1 is drawn as an arrow only, because normal myeloid samples have no SPP1 molecules, so any fold change would be an artefact of the model. The very small model-based p values must not be read as patient-level evidence.

### 14. Scorecard: “not issued” is the pre-registered column; the A3 labels sit beside it

![slide 14](img/en/slide-14.png)

The black band at the top of this scorecard states the pre-registered verdict: not issued. Below it, every row is a post-data deviation analysis, with the discovery cohort first and the second cohort beside it. In the second cohort, core and border tissue are each compared with normal and never pooled. R1 is directionally consistent in both. R4 and R7 are greyed as not testable, because too few pairs passed the inclusion rule. That is an inclusion outcome, not a null. This is a consistency check, not a replication, and the two cohorts differ in country, centre, handling and batch all at once.

### 15. Expression and correlation rows: R10 and R11 are inconclusive by design

![slide 15](img/en/slide-15.png)

The lower half of the scorecard covers expression and correlation. The expression rows for R3 are directionally consistent in the second cohort. For the correlation targets, R10 and R11, the plan had pre-set a minimum of twenty usable tumours. Four of the twenty-three tumours had too few stromal cells, which left nineteen, one short. The plan declares such rows inconclusive by design, regardless of how the p value looks. So the myofibroblast and regulatory T-cell correlation is neither support nor evidence against, and at nineteen tumours a correlation would need to be about 0.46 or larger just to pass a nominal test.

### 16. Aim 3 is hypotheses only: co-variation and zone ordering are uninformative

![slide 16](img/en/slide-16.png)

Aim three was a closed list of four exploratory analyses, each producing a hypothesis, never a finding. In panel A, the three cell fractions do not show a stable association across nineteen tumours: every interval spans zero, and the leave-one-out sign flips for two of three pairs. The ledger word is contradict, but that is the plan's wording for a leave-one-out instability, and the audit insisted it be paired with uninformative about absence. Panel B shows the ordering from normal to border to core within patients, which is inconclusive. Every ledger row states: mechanism established, no.

### 17. The Aim 3 caveats: zone cannot be separated from tumour content, and 3d reuses the same data

![slide 17](img/en/slide-17.png)

Two caveats decide how to read these panels. In panel C, the border samples already look tumour-like: their colonocyte score is low in most scored pieces, and the CMS share is zero in every border sample simply because those labels exist only in tumour samples. So the zone effect cannot be separated from how much tumour is in the piece. In panel D, re-clustering the cells gives the same direction for R1, but it uses the same data and a matching rule that is itself circular, so it is a robustness check, not independent evidence. The ligand-receptor analysis, 3c, could not be run as specified.

### 18. The hypothesis ledger: nine rows, and in every row mechanism established is NO

![slide 18](img/en/slide-18.png)

This is the hypothesis ledger, the only way Aim three results are allowed to appear. The first four rows are the closed list of exploratory analyses; the last five come from the domain review and are entered as not run, so each idea is on record together with the observation that would falsify it. Every row ends with the same statement, mechanism established: no. The right-hand column names the experiment that could test each hypothesis, such as spatial transcriptomics, multiplex staining or label transfer to an independent atlas. Nothing on this slide is a finding.

### 19. What went wrong (1): gaps in the plan and in the literature step, found before any outcome

![slide 19](img/en/slide-19.png)

This is the point of the example, so it gets two slides. The first failure was in the literature step: the agent never obtained the paper's full text, and said so only at the end, after the plan had been built and audited on that basis. So every target is an abstract-level statement, and the standing rule is to ask the PI for the PDF before the planning gate. Then a stop control, C8, had no numeric rule. Then the audit found eighteen plan gaps and twenty code defects. All of these were found and fixed before any real outcome was read.

### 20. What went wrong (2): defects found only by independent checking, and our own slips

![slide 20](img/en/slide-20.png)

The second slide of failures is about things the pipeline could not see in its own outputs. A blinding breach: a table built for an ambient-RNA check contains, by construction, myofibroblast counts, which are the numerator of target R1. The auditor read it and saw partial outcome knowledge before proposing amendment three, and said so. The count-model intervals were five to thirty times too narrow, found only by recomputing independently. A permutation p-value was on the wrong scale and was blanked. And one orchestrator commit swept in half-finished edits, so history labels them wrongly. We record that, rather than rewrite history.

### 21. What held up: independent recomputation matched, and the pre-registered file stayed clean

![slide 21](img/en/slide-21.png)

Against that list of failures, here is what held. When the audit recomputed the composition and expression results independently, they matched the pipeline: zero mismatches in thirty-nine composition fields, an exact match for the SPP1 fold change, and identical adjusted q values. The deliverable the plan had named, the reproduction scorecard, was kept free of post-data verdicts, with all thirty rows reading not issued. Five of the domain expert's positive controls came out cleanly. The study did not fail. It stopped by design, and it says so in plain words.

### 22. What may and may not be said, from the domain review

![slide 22](img/en/slide-22.png)

This slide is the most reusable one: plain sentences the report may say, and sentences it must not. On the left, supported statements, each carrying the deviation-analysis qualifier. For example, tumour stroma showed higher expression of all five pre-specified CAF-activation genes. On the right, the forbidden ones. Never say reproduced without the qualifier deviation analysis, A3, never quote an SPP1 fold change, never call R4 a failure, never call the second cohort a replication, and never state a mechanism. A few more are hypotheses only, such as CD8 cells being individually more exhausted.

### 23. Limitations: abstract-level targets, circular labels, and small n

![slide 23](img/en/slide-23.png)

The main limitations. The targets are abstract-level, because the full text was never obtained. The author labels were derived from these same cells with tumour and normal clustered together, so a condition-associated label produces a composition contrast by construction; myofibroblasts, nearly absent in normal tissue, are the clearest case. Where a label or transcript is absent from one arm, the size comes from a correction term, so we state direction only. There are only ten pairs in the discovery cohort. And clinical confounders such as stage, microsatellite status and how the normal mucosa was sampled are in neither annotation table.

### 24. How to reproduce: five make targets, and one script that exits with code 4 by design

![slide 24](img/en/slide-24.png)

Everything regenerates from the command line. Verify the raw data against its manifest, build the data, run the test suite, run the analysis, build the figures, and recompute the gates. One detail matters: the first Aim one script exits with code four, deliberately, meaning the pre-registered stop fired and a deviation analysis is permitted. The Makefile treats that single code from that single script as non-fatal, and labels every later output with the A3 suffix. Any other non-zero code aborts. Test must run before analysis, because the verdict scripts refuse to write anything unless the trap tests pass.

### 25. Where everything is: report, figures, interactive page, audits

![slide 25](img/en/slide-25.png)

Everything is in the repository. The full report exists in English and Traditional Chinese, and every claim sentence maps to a row in the claim-to-evidence file. The five figures and their legends are in the figures folder. The interactive page lets you browse the results; note that GitHub shows an HTML file as source, so download it and open it in a browser. The two audit rounds, and the assessment written when the stop fired, are in the stats-audit folder. Each number on these slides comes from a table under results, and the deck is rebuilt by one script.

### 26. Take-away: pre-registration, gates and honest negative results

![slide 26](img/en/slide-26.png)

What should a reader take away? First, pre-registration did its job. A rule written before the data fired against the team's own expectation, and nobody quietly rewrote it: the amendment that followed was made by the PI, tagged, and labelled post-data. Second, gates and independent audits found the real errors, such as plan gaps, code defects, an interval bug and an invalid p-value, none of which the pipeline's own outputs would have shown. Third, an honest negative result is still a result. Every later number carries its label, and the headline stays: stopped at control C6, no verdict issued.

---

Each slide carries a footer stating that the pre-registered result is a stop at control C6 and that what is shown is a post-data deviation analysis (A3) or exploratory; speaker notes (what to say, then questions and sources) are inside the .pptx files.
