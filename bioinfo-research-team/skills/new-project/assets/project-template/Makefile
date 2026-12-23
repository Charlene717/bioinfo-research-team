# Reproduction entry points. Every target must run non-interactively from the project root.
# Any failing step stops the build (pipefail: a failure before `| tee` is not hidden).
SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
R      ?= Rscript
PY     ?= python

.PHONY: all dirs data manifest verify-raw analysis figures manuscript test traps baseline gates minutes clean-derived

all: data analysis figures manuscript

dirs:            ## create output folders that git does not track
	@mkdir -p results/tables results/objects results/diagnostics results/logs results/qc \
	  figures/output data/processed data/reference

data:            ## fetch + verify raw data as documented in data/README.md
	@echo ">> data: implement in workflow/ or data/scripts/ (e.g., snakemake --cores 4 data)"

manifest:        ## add checksums for NEW files in data/raw/ to MANIFEST.sha256 (never rewrites existing lines)
	@bash tools/raw-manifest.sh add

verify-raw:      ## check data/raw/ against MANIFEST.sha256 (the real guarantee that raw data are unchanged)
	@bash tools/raw-manifest.sh verify

analysis: dirs verify-raw   ## run analysis/NN_* scripts (.R, .py, .sh) in numeric order, mixed languages
	@shopt -s nullglob; scripts=(analysis/[0-9][0-9]_*.R analysis/[0-9][0-9]_*.py analysis/[0-9][0-9]_*.sh); \
	if [ $${#scripts[@]} -eq 0 ]; then echo "no analysis scripts yet"; exit 0; fi; \
	for s in $$(printf '%s\n' "$${scripts[@]}" | sort -t/ -k2,2); do \
	  name=$$(basename "$$s"); echo ">> $$s"; \
	  case "$$s" in \
	    *.R)  $(R)  "$$s" 2>&1 | tee "results/logs/$${name%.*}.log" ;; \
	    *.py) $(PY) "$$s" 2>&1 | tee "results/logs/$${name%.*}.log" ;; \
	    *.sh) bash  "$$s" 2>&1 | tee "results/logs/$${name%.*}.log" ;; \
	  esac; \
	done

figures: dirs    ## one script per figure in figures/scripts/
	@shopt -s nullglob; for s in figures/scripts/*.R; do echo ">> $$s"; $(R) "$$s"; done; \
	for s in figures/scripts/*.py; do echo ">> $$s"; $(PY) "$$s"; done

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
	if [ $${#pys[@]} -gt 0 ]; then echo ">> pytest"; $(PY) -m pytest -q tests; ran=1; fi; \
	if [ $$ran -eq 0 ]; then echo "no tests yet"; fi

traps:           ## (re)generate the synthetic trap datasets in tests/traps/ (seed 1234)
	@$(PY) tools/make_trap_data.py --out tests/traps

baseline:        ## lock current results/tables/*.tsv as the numerical baseline (REASON="..."; FORCE=1 to replace)
	@$(PY) tools/lock_baseline.py --reason "$${REASON:-}" $$( [ -n "$${FORCE:-}" ] && echo --force )

gates:           ## recompute G1–G5 from the report files and compare with PROJECT.md
	@bash tools/check-gates.sh

minutes:         ## Word copies of the team minutes (notebook/MEETING-MINUTES*.md -> .docx; needs python-docx)
	@$(PY) tools/minutes_to_docx.py

clean-derived:   ## remove regenerable outputs (never touches data/raw)
	rm -rf results/objects/* results/diagnostics/* figures/output/*
