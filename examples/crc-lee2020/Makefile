# Reproduction entry points. Every target must run non-interactively from the project root.
# Any failing step stops the build (pipefail: a failure before `| tee` is not hidden).
SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
R      ?= Rscript
PY     ?= python

.PHONY: all dirs data manifest verify-raw analysis figures interactive slides manuscript test traps baseline gates clean-derived

all: data analysis figures manuscript

dirs:            ## create output folders that git does not track
	@mkdir -p results/tables results/objects results/diagnostics results/logs results/qc results/summary \
	  figures/output data/processed data/reference

data: dirs       ## scripts 01-09: download, h5ad, sample sheet, pseudobulk, QC, controls C1/C8, env record, data/README.md
	@set -e; for s in analysis/0[1-9]_*.py; do \
	  echo ">> $$s"; $(PY) "$$s"; \
	done
	@$(MAKE) --no-print-directory verify-raw

manifest:        ## add checksums for NEW files in data/raw/ to MANIFEST.sha256 (never rewrites existing lines)
	@bash tools/raw-manifest.sh add

verify-raw:      ## check data/raw/ against MANIFEST.sha256 (the real guarantee that raw data are unchanged)
	@bash tools/raw-manifest.sh verify

analysis: dirs verify-raw   ## run analysis/10_* and later (.R, .py, .sh) in numeric order; 01-09 belong to `make data`
	@# Order: 10-19 Aim 1, 20-29 Aim 2, 30-39 Aim 3 (docs/study-plan.md 7). Scripts are idempotent: each
	@# skips when its output exists, so pass FORCE=1 to recompute after a code change. The scorecard
	@# scripts (18, 28) refuse to write a verdict unless `make test` has reported every required trap as
	@# PASSED in results/logs/trap_status.tsv (plan 11 task 10), so run `make test` before `make analysis`.
	@# Exit code 4 of the C6 controls script means "pre-registered STOP, deviation analysis permitted"
	@# (plan 7.0 C6 amendment 3): the build continues and every later output is labelled -A3. Code 3
	@# (STOP under both rules) and every other non-zero code abort the build.
	@set +e; shopt -s nullglob; scripts=(analysis/[1-9][0-9]_*.R analysis/[1-9][0-9]_*.py analysis/[1-9][0-9]_*.sh); \
	if [ $${#scripts[@]} -eq 0 ]; then echo "no analysis scripts yet"; exit 0; fi; \
	for s in $$(printf '%s\n' "$${scripts[@]}" | sort -t/ -k2,2); do \
	  name=$$(basename "$$s"); echo ">> $$s"; \
	  case "$$s" in \
	    *.R)  $(R)  "$$s" $${FORCE:+--force} 2>&1 | tee "results/logs/$${name%.*}.log" ;; \
	    *.py) $(PY) "$$s" $${FORCE:+--force} 2>&1 | tee "results/logs/$${name%.*}.log" ;; \
	    *.sh) bash  "$$s" $${FORCE:+--force} 2>&1 | tee "results/logs/$${name%.*}.log" ;; \
	  esac; \
	  st=$${PIPESTATUS[0]}; \
	  if [ $$st -eq 4 ] && [ "$$name" = "10_aim1_controls_c2_c6.py" ]; then \
	    echo ">> $$s exited 4: pre-registered STOP at C6; continuing as a labelled deviation analysis (-A3)"; \
	  elif [ $$st -ne 0 ]; then \
	    echo ">> $$s FAILED with exit code $$st; stopping"; exit $$st; \
	  fi; \
	done

figures: dirs    ## one script per figure in figures/scripts/
	@shopt -s nullglob; for s in figures/scripts/*.R; do echo ">> $$s"; $(R) "$$s"; done; \
	for s in figures/scripts/fig*.py; do echo ">> $$s"; $(PY) "$$s"; done   # _common.py is an import-only helper

interactive:    ## single-file results page from results/tables (data.json -> build)
	cd interactive/_source && $(PY) make_data.py && $(PY) build.py ../crc-lee2020-results.html

slides:          ## bilingual walkthrough decks (pptx) + pdf + png from results/tables (needs python-pptx, soffice, pdftoppm)
	$(PY) slides/build_deck.py --strict
	bash slides/export.sh

manuscript:      ## build docx from pandoc markdown
	@if [ ! -f manuscript/manuscript.md ]; then echo "no manuscript/manuscript.md yet"; exit 0; fi; \
	pandoc manuscript/manuscript.md --citeproc --bibliography refs/references.bib \
	  $$( [ -f submission/style.csl ] && echo --csl submission/style.csl ) \
	  -o manuscript/manuscript.docx; \
	echo ">> wrote manuscript/manuscript.docx"

test:            ## smoke (*.sh) + pytest (trap, baseline, regression) — any failing test fails the target
	@shopt -s nullglob; ran=0; \
	for t in tests/*.sh; do echo ">> $$t"; bash "$$t"; ran=1; done; \
	pys=(tests/test_*.py); \
	if [ $${#pys[@]} -gt 0 ]; then echo ">> pytest"; $(PY) -m pytest -q tests tests_aim3; ran=1; fi; \
	if [ $$ran -eq 0 ]; then echo "no tests yet"; fi

traps:           ## (re)generate the synthetic trap datasets in tests/traps/ (seed 1234)
	@$(PY) tools/make_trap_data.py --out tests/traps

baseline:        ## lock current results/tables/*.tsv as the numerical baseline (REASON="..."; FORCE=1 to replace)
	@$(PY) tools/lock_baseline.py --reason "$${REASON:-}" $$( [ -n "$${FORCE:-}" ] && echo --force )

gates:           ## recompute G1–G5 from the report files and compare with PROJECT.md
	@bash tools/check-gates.sh

clean-derived:   ## remove regenerable outputs (never touches data/raw)
	rm -rf results/objects/* results/diagnostics/* figures/output/*
