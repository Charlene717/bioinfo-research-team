"""Shared plumbing for the Aim-3 scripts: config, output stamping, vocabulary guard, ledger rows.

Imports `analysis/lib` read-only (that package is hashed by the trap gate and must not change while a run
is live). Every table written through `write_aim3_table` carries `evidence_level` (and, in deviation mode,
the `deviation` column that `lib.tableio.write_table` stamps on every table).
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from lib.aim import load_cfg
from lib.common import ROOT, TABLES
from lib.tableio import write_table

LEDGER_COLUMNS = ["analysis", "hypothesis", "prior_art_bib_key", "verdict",
                  "criterion_and_what_was_shown", "effect_with_interval",
                  "n_patients", "consistency_in_kul3", "what_would_falsify_it",
                  "main_alternative_explanations", "required_validation_experiment", "control_caveats",
                  "mechanism_established", "evidence_level", "source_tables"]

# the three exploratory outcomes the plan allows for a ledger row (plan §4 success criterion, §7.6)
LEDGER_VERDICTS = ("support", "contradict", "inconclusive", "not run")


def load_cfg3() -> dict:
    """Frozen config + `config/aim-3.yaml` under `cfg["aim"]` (same mechanism as Aims 1-2)."""
    return load_cfg(3)


def evidence_level(cfg: dict) -> str:
    return str(cfg["aim"]["evidence_level"])


def forbidden_words(cfg: dict) -> list[str]:
    return [str(w).lower() for w in cfg["aim"]["forbidden_vocabulary"]]


def find_forbidden(text: str, words: list[str]) -> list[str]:
    """Verdict vocabulary that may never appear in an Aim-3 output (plan §7.6, §9 risk 13).

    Word-boundary match, case-insensitive. A quoted *statement of the rule itself* (e.g. the phrase
    "no verdict vocabulary") is not special-cased: Aim-3 outputs simply never use these words.
    """
    low = str(text)
    hits = []
    for w in words:
        if re.search(rf"(?<![A-Za-z]){re.escape(w)}(?![A-Za-z])", low, flags=re.IGNORECASE):
            hits.append(w)
    return sorted(set(hits))


def check_vocabulary(df: pd.DataFrame, cfg: dict, where: str) -> None:
    """Raise if any string cell or column name of an Aim-3 table uses verdict vocabulary."""
    words = forbidden_words(cfg)
    bad = {}
    if df.columns.duplicated().any():
        raise SystemExit(f"AIM 3: {where} has duplicate column names "
                         f"{sorted(set(df.columns[df.columns.duplicated()]))}")
    for col in df.columns:
        hits = find_forbidden(str(col), words)
        if hits:
            bad[f"column:{col}"] = hits
        if df[col].dtype == object or str(df[col].dtype).startswith("str"):
            for i, v in enumerate(df[col].astype(str).tolist()):
                hits = find_forbidden(v, words)
                if hits:
                    bad[f"{col}[{i}]"] = hits
                    break
    if bad:
        raise SystemExit(f"AIM 3 VOCABULARY: {where} uses verdict vocabulary {bad}; Aim 3 is "
                         f"hypothesis-generating only (plan §7.6, §9 risk 13)")


def write_aim3_table(df: pd.DataFrame, name: str, cfg: dict, log=None) -> Path:
    """Write `results/tables/<prefix><name>.tsv` with `evidence_level`, after the vocabulary check."""
    out = df.copy()
    out["evidence_level"] = evidence_level(cfg)
    check_vocabulary(out, cfg, f"table {name}")
    path = TABLES / f"{cfg['aim']['reporting']['table_prefix']}{name}.tsv"
    write_table(out, path)
    if log:
        log.info("wrote %s (%d rows)", path.name, len(out))
    return path


def ledger_row(**kwargs) -> dict:
    """One hypothesis-ledger row (plan §7.6 'Hypothesis ledger'), with every column present."""
    row = {c: "" for c in LEDGER_COLUMNS}
    row["mechanism_established"] = "NO"
    row.update(kwargs)
    if str(row["verdict"]) not in LEDGER_VERDICTS:
        raise SystemExit(f"AIM 3 LEDGER: verdict {row['verdict']!r} is not one of {LEDGER_VERDICTS}")
    return row


def append_ledger(rows: list[dict], cfg: dict, log=None) -> Path:
    """Append this script's ledger rows to the shared Aim-3 ledger table (idempotent per analysis)."""
    path = TABLES / f"{cfg['aim']['reporting']['table_prefix']}hypothesis_ledger.tsv"
    new = pd.DataFrame([ledger_row(**r) for r in rows])[LEDGER_COLUMNS]
    if path.exists():
        from lib.tableio import read_table

        old = read_table(path, dtype=str)
        old = old.loc[:, ~old.columns.duplicated()]
        if "analysis" in old.columns:
            old = old[~old["analysis"].isin(set(new["analysis"]))]
        old = old.reindex(columns=LEDGER_COLUMNS)
        new = pd.concat([old, new], ignore_index=True)[LEDGER_COLUMNS]
    new = new.sort_values("analysis", kind="stable").reset_index(drop=True)
    new["evidence_level"] = evidence_level(cfg)
    check_vocabulary(new, cfg, "hypothesis ledger")
    write_table(new, path)
    if log:
        log.info("ledger: %s (%d rows)", path.name, len(new))
    return path


# --------------------------------------------------------------------------------------
# the G2 domain review's five interpretations, entered as proposed-but-untested ledger rows
# (round-1 follow-up item D(iii); docs/domain-review.md "Interpretations ... for the Aim-3 ledger")
# --------------------------------------------------------------------------------------

_PROPOSED = ("proposed by the G2 domain review (docs/domain-review.md), NOT tested by any analysis in this "
             "plan; entered here so the hypothesis is on the record with its falsifying observation")

DOMAIN_REVIEW_HYPOTHESES = (
    {"analysis": "H-1",
     "hypothesis": "The fibroblast change is a state replacement, not an addition: the ADAMDEC1 / PI16 / "
                   "CXCL14 lamina propria programme is lost in the same tissue in which the INHBA / CTHRC1 / "
                   "MMP11 / FAP programme appears, and the two are quantitatively reciprocal per patient",
     "prior_art_bib_key": "qi2022fap; calon2015stroma; tauriello2018tgfb", "verdict": "not run",
     "criterion_and_what_was_shown": _PROPOSED + ". Falsifying observation: the NORMAL_FIBRO and "
     "CAF_ACTIVATION pseudobulk scores are uncorrelated across patients once total fibroblast number and "
     "the Unknown share are adjusted for, or the normal programme persists at full level in tumours with a "
     "high CAF score. The R3 result is consistent with the idea but says nothing about whether the two "
     "programmes occupy the same cells",
     "effect_with_interval": "not estimated here", "n_patients": "not applicable",
     "consistency_in_kul3": "not examined",
     "what_would_falsify_it": "uncorrelated NORMAL_FIBRO and CAF_ACTIVATION scores after adjustment",
     "main_alternative_explanations": "fibroblast mass; sampling of tumour core versus normal mucosa; "
                                      "annotation circularity of the stromal labels",
     "required_validation_experiment": "within-fibroblast trajectory or spatial profiling showing whether "
                                       "the two programmes occupy the same cells or regions",
     "control_caveats": "inherits the C3 / C4 caveats of the stromal compartment",
     "source_tables": "docs/domain-review.md (H-1)"},
    {"analysis": "H-2",
     "hypothesis": "The SPP1-high myeloid state is a tumour-microenvironment-induced programme on a continuum "
                   "with the monocyte-derived Pro-inflammatory state, not a discrete lineage",
     "prior_art_bib_key": "zhang2020myeloid; bill2023cxcl9spp1; qi2022fap", "verdict": "not run",
     "criterion_and_what_was_shown": _PROPOSED + ". Falsifying observation: SPP1+ and Pro-inflammatory "
     "separate cleanly on SPP1-independent markers (TREM2, APOC1, FN1 versus FCN1, VCAN, S100A8/9) with no "
     "intermediate cells after depth matching. The R5a per-sample table is consistent with a continuum but "
     "was not designed to test it",
     "effect_with_interval": "not estimated here", "n_patients": "not applicable",
     "consistency_in_kul3": "not examined",
     "what_would_falsify_it": "a clean separation on SPP1-independent markers after depth matching",
     "main_alternative_explanations": "ambient SPP1 from malignant epithelium; label assignment to the "
                                      "nearest cluster centroid in normal mucosa",
     "required_validation_experiment": "ambient-corrected re-clustering of the myeloid compartment at two or "
                                       "more resolutions; SPP1 / TREM2 protein or RNAscope in tissue",
     "control_caveats": "C2 shows myeloid libraries carry epithelial transcripts, which is the artefact "
                        "channel for SPP1",
     "source_tables": "docs/domain-review.md (H-2)"},
    {"analysis": "H-3",
     "hypothesis": "The tumour-high checkpoint signal in CD8+ T cells is driven more by a shift in CD8 "
                   "subtype composition than by a uniform per-cell increase",
     "prior_art_bib_key": "zhang2018tcell", "verdict": "not run",
     "criterion_and_what_was_shown": _PROPOSED + ". Falsifying observation: a within-CD8 decomposition that "
     "attributes the majority of the CTLA4 / HAVCR2 change to the within-population term. What was shown "
     "elsewhere: the all-T decomposition attributes a large share of the CTLA4 and TIGIT change to "
     "composition; the within-CD8 version is not computable from these pseudobulks because CD8+ T cells is "
     "itself the finest author label (see the post-hoc annex)",
     "effect_with_interval": "not estimated here", "n_patients": "not applicable",
     "consistency_in_kul3": "not examined",
     "what_would_falsify_it": "a within-CD8 decomposition dominated by the within-population term",
     "main_alternative_explanations": "ambient CXCL13 in a CXCL13-rich tumour; dissociation-induced "
                                      "checkpoint expression (the C4 direction argues against it)",
     "required_validation_experiment": "a re-clustering of the T-cell compartment, or a protein panel "
                                       "(PD-1, TIM-3, CD39) or TCR-clonality-linked analysis",
     "control_caveats": "inherits the C4 flag of the T-cell compartment",
     "source_tables": "docs/domain-review.md (H-3)"},
    {"analysis": "H-4",
     "hypothesis": "The author labels are condition-associated states rather than portable cell types, and "
                   "this - not biology - sets the magnitude of the composition results",
     "prior_art_bib_key": "lee2020lineage; khaliq2022atlas; joanito2022icms", "verdict": "inconclusive",
     "criterion_and_what_was_shown": "proposed by the G2 domain review; analysis 3d bears on it directly. "
     "What was shown: a re-clustering of the stromal compartment at two frozen resolutions re-derives a "
     "myofibroblast-like cluster whose per-patient direction matches the author label, with the "
     "cluster-to-label match purity reported per resolution for every matched cluster. What was NOT shown: "
     "that the labels are portable - the matching rule is itself annotation-circular, the authors' QC is "
     "inherited, no independent atlas was used, and the re-clustering re-uses these same cells, so it is a "
     "label-robustness check and not independent evidence. Falsifying observation: an independent re-clustering recovers the same "
     "labels with the same arm distribution, and normal-mucosa SPP1+ cells express SPP1 at a low but "
     "non-zero level after ambient correction",
     "effect_with_interval": "see the 3d row", "n_patients": "see the 3d row",
     "consistency_in_kul3": "not run in KUL3 (plan §7.6 3d is SMC stromal only)",
     "what_would_falsify_it": "label transfer to an independent harmonised CRC atlas that recovers the same "
                              "labels with the same class distribution",
     "main_alternative_explanations": "resolution choice at the myofibroblast / pericyte boundary; HVG "
                                      "selection; inherited QC",
     "required_validation_experiment": "label transfer between this taxonomy and an independent harmonised "
                                       "CRC atlas (public data, no wet-lab work)",
     "control_caveats": "C3 failed for Myofibroblasts, with a pericyte-only comparator in the failing sample",
     "source_tables": "docs/domain-review.md (H-4); the 3d tables"},
    {"analysis": "H-5",
     "hypothesis": "Part of the tumour-versus-normal immune and stromal contrast is tissue architecture "
                   "rather than disease state: the normal samples contain lamina propria, muscularis "
                   "mucosae and lymphoid follicles that the tumour pieces largely lack",
     "prior_art_bib_key": "none cited in the review", "verdict": "not run",
     "criterion_and_what_was_shown": _PROPOSED + ". Falsifying observation: the KUL3 border samples, which "
     "contain both architectures, behave like normal mucosa rather than intermediate on the "
     "architecture-linked readouts (plasma isotype, endothelial subtype ratio) while still behaving like "
     "tumour on the CAF and Treg readouts. Analysis 3b is the available probe of the border samples but was "
     "specified for the three target fractions, not for the architecture-linked readouts, and at these "
     "numbers of triples it cannot separate the two accounts",
     "effect_with_interval": "not estimated here", "n_patients": "not applicable",
     "consistency_in_kul3": "the border samples are the available probe (descriptive)",
     "what_would_falsify_it": "border samples behaving like normal mucosa on architecture-linked readouts "
                              "while behaving like tumour on CAF and Treg readouts",
     "main_alternative_explanations": "disease biology itself, which cannot be separated from architecture "
                                      "in these data; sampling of tumour core versus mucosa",
     "required_validation_experiment": "a pathologist-annotated spatial dataset of the invasive front",
     "control_caveats": "the clinical metadata do not say how normal mucosa was sampled relative to the "
                        "tumour (open question for the PI)",
     "source_tables": "docs/domain-review.md (H-5)"},
)


NOT_INDEPENDENT_3D = ("re-clustering pooled tumour and normal stromal cells from these same data, so 3d "
                      "re-uses the same data and is a label-robustness check, not independent evidence; it "
                      "fed nothing back into Aims 1-2 (the scorecard is identical row by row)")


def _purity_text(purity_by_resolution: dict) -> str:
    """All clusters matched to the population, per resolution (stats-audit round 2, A4). Pure."""
    bits = []
    for r, p in sorted(purity_by_resolution.items()):
        vals = [float(x) for x in (p if isinstance(p, (list, tuple, set)) else [p])]
        vals = sorted(vals)
        if len(vals) == 1:
            bits.append(f"resolution {r}: match purity {vals[0]:.3f}")
        else:
            bits.append(f"resolution {r}: match purity "
                        + ", ".join(f"{v:.3f}" for v in vals)
                        + f" ({len(vals)} matched clusters)")
    return "; ".join(bits)


def outcome_3d(direction_unchanged: bool, n_patients_paired: int, verdict_exists: bool,
               purity_by_resolution: dict, rule_version: str = "") -> tuple[str, str]:
    """The plan's 3d criterion, stated explicitly (round-1 follow-up item D(i)). Pure.

    Plan §7.6 3d: *would support:* "R1's verdict unchanged under a re-derived label"; *would contradict:*
    "the verdict depends on the label definition". The criterion is therefore phrased in terms of R1's
    VERDICT, not its direction. Under the C6 STOP no verdict exists, so neither branch can be satisfied and
    the row stays *inconclusive* however clean the re-derived direction is. This function returns the label
    together with the sentence that says exactly which part of the criterion is unmet and what was shown.
    """
    purity_txt = _purity_text(purity_by_resolution)
    rule_txt = f" {rule_version.strip()}" if rule_version else ""
    if not verdict_exists:
        return "inconclusive", (
            "plan §7.6 3d decides on R1's VERDICT ('would support: R1's verdict unchanged under a re-derived "
            "label'), and under the C6 STOP no verdict was issued, so the support branch cannot be "
            "satisfied and the row is inconclusive BY CRITERION, not by the numbers. What was shown: the "
            f"re-derived label leaves the DIRECTION unchanged in {int(n_patients_paired)} paired patients "
            f"(patients with both a tumour and a matched-normal re-derived fraction) at both frozen "
            f"resolutions ({purity_txt}).{rule_txt} What was not shown: that any verdict is robust - there "
            "is none - and the plan sets no numeric purity bar, so the cluster-to-label match purity is "
            "reported and decides nothing. A re-derived label that mixes neighbouring stromal labels at the "
            f"myofibroblast / pericyte boundary remains the live alternative. Also: {NOT_INDEPENDENT_3D}.")
    if direction_unchanged:
        return "support", ("R1's label is unchanged under the re-derived myofibroblast label at both frozen "
                           f"resolutions, in {int(n_patients_paired)} paired patients ({purity_txt}).{rule_txt} "
                           f"{NOT_INDEPENDENT_3D}")
    return "contradict", ("the label outcome depends on the label definition - consistent with qi2022fap's "
                          f"MFAP5+ observation and itself a useful negative result ({purity_txt}).{rule_txt} "
                          f"{NOT_INDEPENDENT_3D}")


def control_caveats(cohort: str, populations: list[str]) -> str:
    """C3 / C4 status for the named populations and their compartments, read from the control tables.

    Plan §7.0 C3 and §9 risk 3: a C3 failure makes the affected Aim-3c rows DESCRIPTIVE; a C4 flag has one
    exploratory consequence (3c IL1B-IL1R1). Returns a human-readable string for the ledger; the machine
    flags are produced by `c3_failed_populations` / `c4_flagged_compartments`.
    """
    bits = []
    c3 = c3_failed_populations(cohort)
    hit = [p for p in populations if p in c3]
    bits.append(f"C3 failed for: {', '.join(hit)} -> rows involving them are descriptive (plan §7.0 C3)"
                if hit else "C3: no involved population failed")
    flags = c4_flagged_compartments(cohort)
    bits.append(f"C4 flagged: {', '.join(flags)}" if flags else "C4: no compartment flagged")
    return "; ".join(bits)


def _status(cohort: str) -> pd.DataFrame:
    from lib.tableio import read_table_numeric

    path = TABLES / f"controls_status_{cohort}.tsv"
    if not path.exists():
        raise SystemExit(f"AIM 3: {path} missing; run the controls script of that cohort first")
    return read_table_numeric(path)


def _truthy(series) -> pd.Series:
    return series.astype(str).str.strip().str.lower().isin(("true", "1", "yes"))


def c3_failed_populations(cohort: str) -> set:
    st = _status(cohort)
    c3 = st[st["control"].astype(str) == "C3"]
    return set(c3.loc[~_truthy(c3["passes"]), "scope"].astype(str))


def c4_flagged_compartments(cohort: str) -> set:
    st = _status(cohort)
    c4 = st[st["control"].astype(str) == "C4"]
    if c4.empty or "flag" not in c4.columns:
        return set()
    return set(c4.loc[_truthy(c4["flag"]), "scope"].astype(str))


def boxed_statement(cfg: dict, mode: dict) -> list[str]:
    """The pre-registration / deviation box that opens results/summary/aim-3.md."""
    lines = []
    if mode["deviation"]:
        lines += [
            "> ## PRE-REGISTERED RESULT: STOPPED AT CONTROL C6 - NO VERDICT ISSUED",
            ">",
            f"> The discovery cohort's positive control C6 did not pass its frozen rule, so the "
            f"pre-registered result of this study is `{mode['verdict_preregistered']}`. Everything in this "
            f"file is a **post-data deviation analysis** under plan amendment 3: {mode['deviation_label']}. "
            f"Every table carries the column `deviation`; rule ids carry `{mode['suffix']}`.",
            ">",
        ]
    lines += [
        "> ## AIM 3 IS EXPLORATORY: HYPOTHESES ONLY",
        ">",
        "> Plan §7.6: the four analyses below are a closed list, each yields **one hypothesis-ledger row**, "
        "and nothing here is evidence about the paper. Nominal p-values only; no multiplicity-corrected "
        "decision; no interval decides anything except the exploratory support criterion of 3a that the plan "
        "names. No sentence states a mechanism, an interaction or a recruitment event, and every ledger row "
        "carries **mechanism established: NO**. The three fractions are fractions of *recovered* cells, and "
        "expression co-occurrence in dissociated data is **not** signalling (plan §7.6 3c). The wording rules "
        "of `manuscript/claims.md` apply to every sentence taken from this file.",
        "",
    ]
    return lines


def write_summary(lines: list[str], cfg: dict, log=None) -> Path:
    path = ROOT / str(cfg["aim"]["reporting"]["summary_file"])
    text = "\n".join(lines) + "\n"
    hits = find_forbidden(text, forbidden_words(cfg))
    if hits:
        raise SystemExit(f"AIM 3 VOCABULARY: {path.name} uses verdict vocabulary {hits}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if log:
        log.info("wrote %s (%d lines)", path.relative_to(ROOT), len(lines))
    return path


def ledger_verdict_cell(analysis: str, verdict: str, qualifier: str = "") -> str:
    """The rendered ledger cell: the frozen outcome word plus why it is that word (round 2, A3 and A5).

    The `verdict` COLUMN of the ledger table keeps the frozen vocabulary word (support / contradict /
    inconclusive / not run) so that machine readers and the vocabulary guard are unaffected; only the text
    rendered into `results/summary/aim-3.md` carries the qualifier. Pure.
    """
    v = str(verdict).strip()
    q = str(qualifier).strip()
    return f"{v} ({q})" if v and q else v


# (analysis, frozen verdict word) -> the qualifier rendered beside it. The 3a qualifier names the clause
# that fired, so it is keyed on the verdict: `contradict` comes from the leave-one-out instability clause.
LEDGER_QUALIFIERS = {
    ("3a", "contradict"): "plan's leave-one-out instability clause; uninformative about absence",
    ("3a", "inconclusive"): "the plan's three-part support criterion is not met; uninformative about absence",
    ("3d", "inconclusive"): "by criterion: plan §7.6 3d decides on R1's verdict and none was issued",
}


def ledger_qualifier(analysis: str, verdict: str, extra: dict | None = None) -> str:
    """Qualifier for a rendered ledger cell, keyed on (analysis, frozen verdict word). Pure."""
    key = (str(analysis).strip(), str(verdict).strip())
    if extra and key[0] in extra:
        return str(extra[key[0]])
    return LEDGER_QUALIFIERS.get(key, "")
