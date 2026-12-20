#!/usr/bin/env python
"""26 - POST-HOC annex for the KUL3 cohort (the cheap subset of analysis/16).

Run from the project root:
    python analysis/26_aim2_posthoc_annex.py [--force] [--with-h5ad]

The same descriptive, nominal checks as `analysis/16_aim1_posthoc_annex.py`, for the validation cohort,
with the h5ad-based R4 re-tabulation OFF by default (it is the only expensive step and the primary
question is about the discovery cohort). Delegates to the same implementation, so the labelling, the
output names (`aim2_posthoc_*.tsv`) and the "changes no verdict" guarantee are identical.
"""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    argv = sys.argv[1:]
    passthrough = [a for a in argv if a not in ("--with-h5ad",)]
    args = ["--aim", "2", "--cohort", "KUL3", "--contrast", "tumour_vs_normal"] + passthrough
    if "--with-h5ad" not in argv:
        args.append("--skip-h5ad")
    sys.argv = [str(HERE / "16_aim1_posthoc_annex.py")] + args
    runpy.run_path(str(HERE / "16_aim1_posthoc_annex.py"), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
