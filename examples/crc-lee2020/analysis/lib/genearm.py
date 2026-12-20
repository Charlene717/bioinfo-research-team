"""Map an NCBI gene_info `map_location` string to a single chromosome arm (control C7 input).

Rules (plan 7.0 C7): empty, ambiguous or multi-arm entries are dropped (returned as None with a reason).
Examples: '7p22.1' -> '7p'; '16p13.3-p13.2' -> '16p'; 'Xq22.1-q22.3' -> 'Xq';
          '10p11.2-q11.1' -> None (multi-arm); '-' -> None; '1q21 or 3p11' -> None (ambiguous).
"""
from __future__ import annotations

import re

_START = re.compile(r"^(\d{1,2}|X|Y)([pq])")
_NEXT = re.compile(r"^([pq])")


def arm_from_map_location(loc: str):
    """Return (arm or None, reason). reason is 'ok' when an arm is returned."""
    if loc is None:
        return None, "empty"
    s = str(loc).strip()
    if s in ("", "-", "NA"):
        return None, "empty"
    if any(tok in s for tok in (" or ", "|", ";", ",", " ")):
        return None, "ambiguous"
    toks = s.split("-")
    m = _START.match(toks[0])
    if not m:
        return None, "no_arm_in_location"
    chrom, arm = m.group(1), m.group(2)
    arms = {chrom + arm}
    for t in toks[1:]:
        if not t:
            continue
        mm = _NEXT.match(t)
        if mm:
            arms.add(chrom + mm.group(1))
            continue
        m2 = _START.match(t)
        if m2:
            arms.add(m2.group(1) + m2.group(2))
            continue
        return None, "unparsed_token"
    if len(arms) != 1:
        return None, "multi_arm"
    return arms.pop(), "ok"
