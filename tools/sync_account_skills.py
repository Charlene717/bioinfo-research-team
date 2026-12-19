#!/usr/bin/env python3
"""Pull the latest versions of the analysis skills from your Claude account into the repo.

Claude Code downloads your account skills to ~/.claude/skills/synced/. This script copies the
ones listed in tools/analysis_skills.txt from there into bioinfo-research-team/skills/, applies your private de-identification
rules, and reports what changed. Then run tools/build_release.py, commit and push.

  python tools/sync_account_skills.py            # update the repo copies
  python tools/sync_account_skills.py --dry-run  # only show which skills differ
  python tools/sync_account_skills.py --add NAME # also start publishing another account skill

De-identification rules: bioinfo-research-team/private/deidentify_rules.tsv (never committed),
one rule per line:  <regex><TAB><replacement>.  tools/build_release.py still scans the result
and refuses to build if a personal pattern is left.
"""
import argparse, filecmp, re, shutil, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "bioinfo-research-team" / "skills"
LIST = ROOT / "tools" / "analysis_skills.txt"
RULES = ROOT / "bioinfo-research-team" / "private" / "deidentify_rules.tsv"
TEXT = {".md", ".py", ".R", ".r", ".js", ".json", ".html", ".txt", ".yaml", ".yml", ".sh", ".toml"}

def find_synced():
    for base in [Path.home() / ".claude" / "skills" / "synced"]:
        if base.exists():
            roots = [base] + [p for p in base.iterdir() if p.is_dir()]
            return [r for r in roots if any((r / d.name / "SKILL.md").exists() for d in r.iterdir() if d.is_dir())]
    return []
def load_rules():
    rules = []
    if RULES.exists():
        for line in RULES.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith("#") and "\t" in line:
                a, b = line.split("\t", 1); rules.append((re.compile(a), b))
    return rules
def prepare(src, dst, rules):
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
    for p in dst.rglob("*"):
        if p.is_file() and p.suffix in TEXT:
            try: t = p.read_text(encoding="utf-8")
            except UnicodeDecodeError: continue
            n = t
            for rx, rep in rules: n = rx.sub(rep, n)
            if n != t: p.write_text(n, encoding="utf-8")
def same(a, b):
    c = filecmp.dircmp(a, b)
    return not (c.left_only or c.right_only or c.diff_files) and all(same(a / d, b / d) for d in c.common_dirs)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--add", action="append", default=[])
    ap.add_argument("--from", dest="src", help="folder that holds the account skills (default: ~/.claude/skills/synced)")
    a = ap.parse_args()
    roots = [Path(a.src)] if a.src else find_synced()
    if not roots: sys.exit("No synced account skills found. Sign in to Claude Code with your claude.ai account, or pass --from <folder>.")
    rules = load_rules()
    if not rules: print("note: no private de-identification rules found; copying as is (build_release.py will still scan).")
    listed = [l.strip() for l in LIST.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    names = sorted(set(listed) | set(a.add))
    changed = []
    for name in names:
        src = next((r / name for r in roots if (r / name / "SKILL.md").exists()), None)
        if src is None: print(f"  - {name}: not in the account; kept the repo version"); continue
        with tempfile.TemporaryDirectory() as t:
            prepare(src, Path(t) / name, rules)
            if (DEST / name).exists() and same(Path(t) / name, DEST / name): print(f"  = {name}: up to date"); continue
            changed.append(name); print(f"  * {name}: {'would update' if a.dry_run else 'updated'}")
            if not a.dry_run:
                if (DEST / name).exists(): shutil.rmtree(DEST / name)
                shutil.copytree(Path(t) / name, DEST / name)
    new = [n for n in a.add if n not in listed and (DEST / n).exists()]
    if new and not a.dry_run:
        LIST.write_text(LIST.read_text(encoding="utf-8").rstrip("\n") + "\n" + "\n".join(new) + "\n", encoding="utf-8")
        print("added to tools/analysis_skills.txt: " + ", ".join(new) + "  (also add a row to the routing table in skills/team/SKILL.md)")
    if changed and not a.dry_run:
        print("\nNext: python tools/build_release.py   (checks, scans for personal details, builds dist/); first run tools/build_chatgpt_plugin.py")
    elif not changed: print("\nNothing to update.")
if __name__ == "__main__":
    main()
