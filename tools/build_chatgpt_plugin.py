#!/usr/bin/env python3
"""Generate the ChatGPT / Codex edition from the Claude plugin (single source of truth).

  python tools/build_chatgpt_plugin.py          # (re)generate bioinfo-research-team-chatgpt/
  python tools/build_chatgpt_plugin.py --check  # exit 1 if the committed copy is out of date

What changes for ChatGPT / Codex:
- every workflow and analysis skill is copied as is (same open SKILL.md format);
- each Claude agent (agents/<name>.md) becomes a role skill skills/role-<name>/SKILL.md,
  because plugins there cannot bundle custom subagents;
- the `team` skill gets a preamble explaining how to "brief an agent" with role skills;
- Claude hooks are not shipped (different hook system); raw data are protected by the
  rule in AGENTS.md plus `make verify-raw` and the tests;
- a portable plugin.json manifest is written.
"""
import argparse, filecmp, json, re, shutil, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "bioinfo-research-team"
DST = ROOT / "bioinfo-research-team-chatgpt"

PREAMBLE = """
> **ChatGPT / Codex edition.** This plugin was written for Claude Code and ported automatically.
> - Slash commands such as `/team` or `/analyze` are skills here: invoke them with `@team`, `$team`, or by asking in words.
> - Team members are **role skills** named `role-<member>` (for example `role-biostatistician`). "Brief `<member>`" means: load that role skill and do the work in that role, following its instructions and writing only the files it may write. If your host can start sub-agents or separate threads, run each role there and pass file paths, not pasted content.
> - **Auditors must not grade their own work.** Run `role-biostatistician`, `role-peer-reviewer` and `role-reproducibility-engineer` in a fresh sub-agent, thread or conversation that has not seen the analyst's reasoning; if that is impossible, tell the user and ask them to open a new chat for the audit.
> - There are no hooks in this edition. Never modify files under `data/raw/`; run `make verify-raw` before every analysis and `make test` and `make gates` before reporting. "The SessionStart hook shows …" means: read `PROJECT.md`, `notebook/HANDOFF.md` and run `make gates` yourself at the start.
> - "The Agent tool", "the Read tool" and similar mean your host's equivalent.
"""

def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(":")
        if sep and not line.startswith(" "):
            meta[k.strip()] = v.strip()
    return meta, m.group(2)

def build(dst: Path):
    if dst.exists():
        shutil.rmtree(dst)
    (dst / "skills").mkdir(parents=True)
    for skill in sorted((SRC / "skills").iterdir()):
        if skill.is_dir():
            shutil.copytree(skill, dst / "skills" / skill.name, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for md in (dst / "skills").rglob("SKILL.md"):
        t = md.read_text(encoding="utf-8")
        if "${CLAUDE_SKILL_DIR}" in t:
            md.write_text(t.replace("${CLAUDE_SKILL_DIR}", "<the folder that contains this SKILL.md>"), encoding="utf-8")
    team = dst / "skills" / "team" / "SKILL.md"
    meta, body = frontmatter(team.read_text(encoding="utf-8"))
    head = team.read_text(encoding="utf-8")[: len(team.read_text(encoding="utf-8")) - len(body)]
    team.write_text(head + PREAMBLE + body, encoding="utf-8")
    roles = []
    for agent in sorted((SRC / "agents").glob("*.md")):
        meta, body = frontmatter(agent.read_text(encoding="utf-8"))
        name = meta.get("name", agent.stem)
        desc = meta.get("description", "").strip().strip('"')
        d = dst / "skills" / f"role-{name}"
        d.mkdir()
        (d / "SKILL.md").write_text(
            f"---\nname: role-{name}\ndescription: \"Team role of bioinfo-research-team. {desc}\"\n---\n\n"
            f"> Role skill (ported from a Claude sub-agent). Work strictly in this role until its report is delivered; "
            f"see the `team` skill for how roles hand work to each other.\n{body}", encoding="utf-8")
        roles.append(name)
    for f in ["LICENSE", "CHANGELOG.md", "CHANGELOG.zh-TW.md"]:
        shutil.copy2(SRC / f, dst / f)
    src_manifest = json.loads((SRC / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    manifest = {
        "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        "name": "bioinfo-research-team",
        "version": src_manifest["version"],
        "description": "A bioinformatics research and publication team: role skills, slash-style workflows, quality gates, trap tests and tested analysis skills (scRNA-seq, bulk RNA-seq, enrichment, multi-omics).",
        "license": "MIT",
        "author": src_manifest.get("author", {"name": "Chia-Jung (Charlene) Chang"}),
        "repository": "https://github.com/Charlene717/bioinfo-research-team",
        "keywords": ["bioinformatics", "single-cell", "rna-seq", "reproducibility", "research"],
        "extensions": {"com.openai": {"interface": {"displayName": "Bioinfo Research Team"}}},
    }
    (dst / "plugin.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (dst / "README.md").write_text(
        "# bioinfo-research-team — ChatGPT / Codex edition\n\n"
        "**Generated** from `../bioinfo-research-team` by `tools/build_chatgpt_plugin.py`. Do not edit files here; "
        "edit the Claude plugin and regenerate.\n\n"
        f"- {len(roles)} role skills (`role-*`), one per team member\n"
        "- the workflow skills (`team`, `new-project`, `plan-study`, `analyze`, …) and the ten analysis skills\n"
        "- no hooks: raw-data protection relies on `AGENTS.md`, `make verify-raw` and `make test`\n\n"
        "Install and usage: see the repository README ([English](../README.md) · [繁體中文](../README.zh-TW.md)).\n",
        encoding="utf-8")
    return roles

def same(a: Path, b: Path):
    c = filecmp.dircmp(a, b)
    if c.left_only or c.right_only or c.diff_files or c.funny_files:
        return False
    return all(same(a / d, b / d) for d in c.common_dirs)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    if a.check:
        with tempfile.TemporaryDirectory() as t:
            build(Path(t) / "x")
            ok = DST.exists() and same(Path(t) / "x", DST)
        print("chatgpt edition: up to date" if ok else "chatgpt edition: OUT OF DATE — run tools/build_chatgpt_plugin.py")
        sys.exit(0 if ok else 1)
    roles = build(DST)
    n = len([p for p in (DST / "skills").iterdir() if p.is_dir()])
    print(f"wrote {DST.name}/: {n} skills ({len(roles)} role skills)")

if __name__ == "__main__":
    main()
