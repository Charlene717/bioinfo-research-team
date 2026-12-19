#!/usr/bin/env python3
"""One command to keep GitHub, the Claude account and ChatGPT in step.

  python tools/build_release.py            # check + build dist/
  python tools/build_release.py --check    # checks only (use before every git push)

Checks (any failure stops the build):
  1. versions agree: Claude plugin.json, ChatGPT plugin.json, top entry of both changelogs
  2. the ChatGPT edition is regenerated from the Claude plugin
  3. no private file is tracked by git or would enter a zip
  4. no personal pattern appears in public files (generic patterns below + your own list in
     bioinfo-research-team/private/scan_patterns.txt, one regex per line, never committed)
  5. every skill has name + description; `claude plugin validate --strict` passes if the CLI exists

Outputs in dist/ (git-ignored):
  bioinfo-research-team-claude-<version>.zip    upload on claude.ai > Plugins > Add > Upload plugin
  bioinfo-research-team-chatgpt-<version>.zip   the ChatGPT / Codex edition
  skills/<skill>-<version>.zip                  single skills, for people who want only one
  RELEASE.md                                    what to upload where, with checksums
"""
import argparse, hashlib, json, re, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAUDE = ROOT / "bioinfo-research-team"
CHATGPT = ROOT / "bioinfo-research-team-chatgpt"
DIST = ROOT / "dist"
PRIVATE_OK = {"README.md", "README.zh-TW.md", "charlene-profile.template.md"}
GENERIC_PATTERNS = [r"[A-Za-z]:\\Users\\[A-Za-z0-9_.-]+", r"/home/(?!claude/)[a-z][a-z0-9_-]+/", r"[A-Za-z0-9._%+-]+@(gmail|yahoo|hotmail|outlook)\.com"]
SKIP_DIRS = {".git", "dist", "__pycache__", ".pytest_cache", "private", "node_modules"}
TEXT_EXT = {".md", ".py", ".sh", ".json", ".yaml", ".yml", ".toml", ".R", ".r", ".js", ".html", ".txt", ".tsv", ".csv", ".bib", ".sbatch", ""}

errors = []
def fail(msg): errors.append(msg); print("  ✗ " + msg)
def ok(msg): print("  ✓ " + msg)

def public_files():
    for p in ROOT.rglob("*"):
        if p.is_file() and not (set(p.relative_to(ROOT).parts[:-1]) & SKIP_DIRS):
            yield p

def check_versions():
    v1 = json.loads((CLAUDE / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    v2 = json.loads((CHATGPT / "plugin.json").read_text(encoding="utf-8"))["version"] if (CHATGPT / "plugin.json").exists() else None
    tops = []
    for f in ["CHANGELOG.md", "CHANGELOG.zh-TW.md"]:
        m = re.search(r"^## (\d+\.\d+\.\d+)", (CLAUDE / f).read_text(encoding="utf-8"), re.M)
        tops.append(m.group(1) if m else None)
    if len({v1, v2, *tops}) == 1: ok(f"version {v1} everywhere")
    else: fail(f"versions differ: team {v1}, chatgpt {v2}, changelogs {tops}")
    return v1

def check_chatgpt():
    r = subprocess.run([sys.executable, str(ROOT / "tools/build_chatgpt_plugin.py"), "--check"], capture_output=True, text=True)
    ok("ChatGPT edition matches the Claude plugin") if r.returncode == 0 else fail("ChatGPT edition is out of date (run tools/build_chatgpt_plugin.py)")

def check_private():
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    if tracked.returncode == 0:
        bad = [f for f in tracked.stdout.splitlines() if "/private/" in f"/{f}" and Path(f).name not in PRIVATE_OK]
        fail(f"private files tracked by git: {bad}") if bad else ok("no private file is tracked by git")
    else:
        print("  - not a git repository here; skipped the tracked-file check")

def check_patterns():
    pats = list(GENERIC_PATTERNS)
    extra = CLAUDE / "private" / "scan_patterns.txt"
    if extra.exists():
        pats += [l.strip() for l in extra.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    rx = re.compile("|".join(f"(?:{p})" for p in pats))
    hits = []
    for p in public_files():
        if p.suffix not in TEXT_EXT or p.stat().st_size > 2_000_000 or p.name == "build_release.py":
            continue
        try: text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError: continue
        for i, line in enumerate(text.splitlines(), 1):
            m = rx.search(line)
            if m: hits.append(f"{p.relative_to(ROOT)}:{i}: {m.group(0)}")
    if hits:
        fail(f"{len(hits)} personal-pattern hit(s) in public files:"); [print("      " + h) for h in hits[:25]]
    else:
        ok(f"no personal patterns in public files ({len(pats)} patterns" + (", including your private list)" if extra.exists() else "; add your own in private/scan_patterns.txt)"))

def check_skills():
    bad = []
    for base in (CLAUDE, CHATGPT):
        for md in (base / "skills").glob("*/SKILL.md"):
            head = md.read_text(encoding="utf-8")[:4000]
            if not (re.search(r"^name:\s*\S", head, re.M) and re.search(r"^description:\s*\S", head, re.M)):
                bad.append(str(md.relative_to(ROOT)))
    fail(f"skills missing name/description: {bad}") if bad else ok("every skill has name and description")
    # Rules a Claude account applies when a plugin is saved (stricter than `claude plugin validate`)
    acct = []
    for base in (CLAUDE, CHATGPT):
        for md in list((base / "skills").glob("*/SKILL.md")) + list((base / "agents").glob("*.md")):
            m = re.match(r"^---\n(.*?)\n---", md.read_text(encoding="utf-8"), re.S)
            if not m: continue
            fm = m.group(1); rel = str(md.relative_to(ROOT))
            nm = re.search(r"^name:\s*(.+)$", fm, re.M); name = nm.group(1).strip().strip("\"'") if nm else ""
            dm = re.search(r"^description:\s*(.*(?:\n[ \t]+.*)*)", fm, re.M); desc = dm.group(1) if dm else ""
            if re.search(r"<[^>\n]*>", desc): acct.append(f"{rel}: description contains an angle-bracket tag")
            if len(desc) > 1024: acct.append(f"{rel}: description is {len(desc)} characters (limit 1024)")
            if md.name == "SKILL.md" and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name): acct.append(f"{rel}: name '{name}' must be lowercase letters, digits and hyphens")
            if len(name) > 64 or re.search(r"claude|anthropic", name): acct.append(f"{rel}: name '{name}' is too long or uses a reserved word")
    fail("Claude account rules: " + "; ".join(acct)) if acct else ok("skill and agent names/descriptions meet the Claude account rules")
    if shutil.which("claude"):
        for d in (ROOT, CLAUDE):
            r = subprocess.run(["claude", "plugin", "validate", str(d), "--strict"], capture_output=True, text=True)
            if r.returncode != 0: fail(f"claude plugin validate failed for {d.name}: {(r.stdout + r.stderr)[-300:]}")
        ok("claude plugin validate --strict (marketplace and plugin)")

def zip_dir(src: Path, dest: Path, top: str, with_private=False, drop_dependencies=False):
    """Zip a plugin folder. drop_dependencies: an uploaded plugin has no marketplace to
    resolve a dependency from and would fail to load, so the upload zip omits the entry."""
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(src.rglob("*")):
            rel = p.relative_to(src)
            if not p.is_file() or set(rel.parts) & {"__pycache__", ".pytest_cache", ".git"}: continue
            if "private" in rel.parts and p.name not in PRIVATE_OK and not (with_private and p.name == "charlene-profile.md"): continue
            if drop_dependencies and rel.as_posix() == ".claude-plugin/plugin.json":
                m = json.loads(p.read_text(encoding="utf-8")); m.pop("dependencies", None)
                z.writestr(f"{top}/{rel.as_posix()}", json.dumps(m, ensure_ascii=False, indent=2) + "\n"); continue
            z.write(p, f"{top}/{rel.as_posix()}")
    return hashlib.sha256(dest.read_bytes()).hexdigest()[:16]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="run the checks only")
    ap.add_argument("--with-private", action="store_true", help="include private/charlene-profile.md in the Claude zip (for your own account only)")
    a = ap.parse_args()
    print("Checks")
    version = check_versions(); check_chatgpt(); check_private(); check_patterns(); check_skills()
    if errors:
        sys.exit(f"\n{len(errors)} check(s) failed — nothing built.")
    if a.check:
        print("\nAll checks passed."); return
    if DIST.exists(): shutil.rmtree(DIST)
    (DIST / "skills").mkdir(parents=True)
    rows = []
    name = f"bioinfo-research-team-claude-{version}" + ("-with-private" if a.with_private else "") + ".zip"
    rows.append((name, zip_dir(CLAUDE, DIST / name, "bioinfo-research-team", a.with_private), "claude.ai › Plugins › Add › Upload plugin (replaces the previous version)"))
    name = f"bioinfo-research-team-chatgpt-{version}.zip"
    rows.append((name, zip_dir(CHATGPT, DIST / name, "bioinfo-research-team"), "ChatGPT / Codex: install as a plugin, or unzip and copy skills/ into ~/.agents/skills"))
    n = 0
    for skill in sorted((CLAUDE / "skills").iterdir()):
        if skill.is_dir():
            zip_dir(skill, DIST / "skills" / f"{skill.name}-{version}.zip", skill.name); n += 1
    lines = [f"# Release {version}", "", "| File | sha256 (first 16) | Where it goes |", "|---|---|---|"]
    lines += [f"| `{f}` | `{h}` | {w} |" for f, h, w in rows]
    lines += [f"| `skills/*.zip` ({n} files) | — | single skills: claude.ai › Plugins › Add › Upload plugin, or ChatGPT skills |", "",
              "Order: 1) `git push` (GitHub is the source of truth) 2) update the Claude account: refresh the marketplace on the Plugins page, or upload the Claude zip 3) ChatGPT users upgrade the marketplace.", ""]
    (DIST / "RELEASE.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"\nBuilt dist/ for version {version}:"); [print(f"  {f}") for f, _, _ in rows]; print(f"  skills/ ({n} zips)\n  RELEASE.md")

if __name__ == "__main__":
    main()
