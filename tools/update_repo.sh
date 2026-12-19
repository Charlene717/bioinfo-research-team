#!/bin/sh
# Update this repository from a release zip, safely, then commit and push.
#
#   git update-from-zip                 use the highest-version bioinfo-research-team_repo_v*.zip in Code_Old_Version/
#   git update-from-zip path/to/file.zip
#   git update-from-zip --yes           do not ask before commit and push
#
# First time (the alias does not exist yet), from the repository folder:
#   git -c "alias.u=!sh Code_Old_Version/update_repo.sh" u
#
# What it does, in order, and it stops at the first problem without committing anything:
#   1. unpacks the zip into a temporary folder and checks it is a complete copy of the repository
#   2. removes tracked files the new version no longer has; copies the new files in.
#      Untracked files (private/, Code_Old_Version/, RStudio files) are never touched,
#      and private files inside a zip are never copied.
#   3. stages, then refuses to go on if any private or local-only file is staged
#   4. shows a summary, asks, commits and pushes
set -u
say() { printf '%s\n' "$*"; }
die() { printf 'STOPPED: %s\n' "$*" >&2; [ -n "${tmp:-}" ] && rm -rf "$tmp"; exit 1; }

yes=0; zip=""
for a in "$@"; do case "$a" in --yes|-y) yes=1 ;; *) zip="$a" ;; esac; done

top=$(git rev-parse --show-toplevel 2>/dev/null) || die "this folder is not a git repository. Open PowerShell in the repository folder first."
cd "$top" || die "cannot enter $top"
git remote get-url origin 2>/dev/null | grep -q 'bioinfo-research-team' || die "the remote 'origin' is not the bioinfo-research-team repository."
[ -e .git/index.lock ] && die "git is busy (.git/index.lock exists). Close RStudio and other git windows, delete that file, and run again."

# --- find the zip: the highest version in Code_Old_Version/ (the folder is never published)
if [ -z "$zip" ]; then
  zip=$(ls "$top"/Code_Old_Version/bioinfo-research-team_repo_v*.zip 2>/dev/null | sort -V | tail -1)
fi
[ -n "$zip" ] && [ -f "$zip" ] || die "no release zip found in Code_Old_Version/. Put bioinfo-research-team_repo_v....zip there, or give its path:  git update-from-zip <path>"
say "Zip: $zip"

# --- unpack into a temporary folder (never over the repository)
tmp=$(mktemp -d 2>/dev/null) || die "cannot create a temporary folder"
if command -v unzip >/dev/null 2>&1; then unzip -q "$zip" -d "$tmp" || die "could not unpack the zip"
elif command -v powershell >/dev/null 2>&1; then
  powershell -NoProfile -Command "Expand-Archive -LiteralPath '$(cygpath -w "$zip" 2>/dev/null || echo "$zip")' -DestinationPath '$(cygpath -w "$tmp" 2>/dev/null || echo "$tmp")' -Force" || die "could not unpack the zip"
else die "no tool to unpack a zip (unzip or powershell)"; fi
new="$tmp/bioinfo-research-team"
for f in .gitignore .gitattributes .claude-plugin/marketplace.json bioinfo-research-team/.claude-plugin/plugin.json tools/git-hooks/check-paths.sh tools/git-hooks/pre-commit tools/update_repo.sh; do
  [ -f "$new/$f" ] || die "the zip is not a complete copy of the repository (missing $f). Nothing was changed."
done
check="$new/tools/git-hooks/check-paths.sh"

# --- private or local-only files inside the zip are never copied
( cd "$new" && find . -type f | sed 's|^\./||' ) > "$tmp/all.txt"
sh "$check" < "$tmp/all.txt" 2>/dev/null >/dev/null || {
  n=0
  while IFS= read -r p; do
    if ! printf '%s\n' "$p" | sh "$check" >/dev/null 2>&1; then rm -f "$new/$p"; n=$((n+1)); fi
  done < "$tmp/all.txt"
  say "Left out $n private or local-only file(s) that were inside the zip."
}

# --- protections that do not depend on .gitignore
mkdir -p .git/info
if ! grep -q 'bioinfo-research-team: never publish' .git/info/exclude 2>/dev/null; then
  cat >> .git/info/exclude <<'EOX'
# bioinfo-research-team: never publish (works even if .gitignore is missing)
**/private/*
!**/private/README.md
!**/private/README.zh-TW.md
!**/private/charlene-profile.template.md
Code_Old_Version/
dist/
.Rproj.user/
*.Rproj
.Rhistory
.RData
.Ruserdata
*.zip
*.tar.gz
*.plugin
EOX
fi

# --- remove tracked files the new version no longer has, then copy the new files in
git -c core.quotepath=false ls-files > "$tmp/tracked.txt"
removed=0
while IFS= read -r p; do
  [ -n "$p" ] || continue
  if [ ! -e "$new/$p" ] && [ -e "$p" ]; then rm -f "$p"; rmdir -p "$(dirname "$p")" 2>/dev/null; removed=$((removed+1)); fi
done < "$tmp/tracked.txt"
cp -R "$new"/. . || die "copying the new files failed"
[ -f .gitignore ] || die ".gitignore is missing after the copy. Nothing was committed."

# hooks are installed inside .git/ so they survive even if every tracked file is removed
mkdir -p .git/hooks
for h in pre-commit pre-push check-paths.sh; do cp "$new/tools/git-hooks/$h" ".git/hooks/$h" && chmod +x ".git/hooks/$h"; done
git config --unset core.hooksPath 2>/dev/null || true
git config alias.update-from-zip '!sh tools/update_repo.sh'

# --- stage and check
git add -A || die "git add failed"
if ! git -c core.quotepath=false diff --cached --name-only | sh "$check"; then
  git reset -q
  die "private or local-only files were about to be committed (listed above). Staging was undone; your files are not touched. Nothing was committed."
fi
if git diff --cached --quiet; then say "Already up to date: nothing to commit."; rm -rf "$tmp"; exit 0; fi

ver=$(sed -n 's/.*"version"[^"]*"\([^"]*\)".*/\1/p' bioinfo-research-team/.claude-plugin/plugin.json | head -1)
say ""
say "Version $ver. Changes to be committed:"
git diff --cached --name-status | awk '{c[$1]++} END {printf "  added %d, changed %d, deleted %d, renamed %d\n", c["A"], c["M"], c["D"], c["R100"]+0}'
git diff --cached --name-only | sed 's|/.*||' | sort | uniq -c | sed 's/^/  /'
say "Private check: passed (no private or local-only file is staged)."
say ""
if [ "$yes" -ne 1 ]; then
  printf 'Commit and push to GitHub? [y/N] '
  ans=""; read ans || true
  case "$ans" in y|Y|yes|YES) ;; *) git reset -q; say "Cancelled. Files are updated on disk but nothing was committed."; rm -rf "$tmp"; exit 0 ;; esac
fi
git commit -q -m "bioinfo-research-team v$ver" || die "the commit was refused (see the message above)."
branch=$(git rev-parse --abbrev-ref HEAD)
git push -u origin "$branch" || die "the push failed (see the message above). The commit exists locally; run 'git push' again after fixing it."
say ""
say "Done: $(git log -1 --format='%h %s') pushed to GitHub."
rm -rf "$tmp"
