# Handoff — crc-lee2020 (2026-12-19)

**Where the work stopped.** Gates G1 and G2 passed. Pre-registered result: stopped at control C6, no verdict issued; Aims 1-3 exist only as a labelled deviation analysis (amendment 3) and exploratory hypotheses. Figures 1-5, the interactive page and the bilingual report are written. This project is a worked example: G3-G5 (manuscript review, clean-room reproduction, submission) are not planned.

**Exact next command.** `make verify-raw && make test && make analysis && make figures && make interactive && make gates` reproduces everything (script 10 exits 4 by design).

**Open questions for the PI.**
1. Human visual check of the five figures (`figures/qc-log.md`, all PENDING) and a read-through of the interactive page (Chinese strings, CSV download, hover).
2. The target paper's full text was never obtained; reproduction targets R1-R12 are abstract-level. With the PDF, the literature scout re-checks them; any change needs a new amendment.
3. Six `[CITATION NEEDED]` items remain (listed in `REPORT.md`).

**Files in an unfinished state.** None. `docs/study-plan.md` section 10 still lists seven figures (five exist) and its R5a row still says `~ patient + population` (no model is fitted for R5a).

**Do not redo.** Do not re-run the audits or change any rule: plan and config are frozen at `g1-plan-amend-3`. Do not hand-edit `results/summary/*.md` or the built HTML (both are generated).
