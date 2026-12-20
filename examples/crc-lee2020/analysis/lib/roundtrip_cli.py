#!/usr/bin/env python
"""Command-line wrapper around the project's table I/O helper (trap target `roundtrip`).

  python analysis/lib/roundtrip_cli.py --table <table.tsv> --out <out.tsv>

Reads with `analysis/lib/tableio.read_table` and writes the frame back unchanged. The trap checks that
sample ids such as "01"/"1.0", the literal string "NA" and gene symbols such as "MARCH1" survive a
read + write as strings (pandas 3.0 would otherwise coerce "NA" to a missing value).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.tableio import roundtrip  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--table", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = roundtrip(a.table, a.out)
    print(f"round-tripped {a.table} -> {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
