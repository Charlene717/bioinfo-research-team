#!/bin/sh
# Reads file paths on stdin (one per line). Prints the ones that must never be published
# and exits 1 if there is any. Used by the pre-commit and pre-push hooks and by update_repo.sh.
bad=$(grep -E -i \
  -e '(^|/)private/' \
  -e '(^|/)charlene-profile\.md$' -e '(^|/)scan_patterns\.txt$' -e '(^|/)deidentify_rules\.tsv$' \
  -e '^Code_Old_Version/' -e '^dist/' \
  -e '(^|/)\.Rproj\.user/' -e '\.Rproj$' -e '(^|/)\.Rhistory$' -e '(^|/)\.RData$' -e '(^|/)\.Ruserdata$' \
  -e '\.(zip|tgz|tar\.gz|plugin|skill)$' \
  | grep -E -v '(^|/)private/(README\.md|README\.zh-TW\.md|charlene-profile\.template\.md)$')
if [ -n "$bad" ]; then
  echo "BLOCKED: these files are private or local-only and must not be published:" >&2
  echo "$bad" | sed 's/^/    /' >&2
  exit 1
fi
exit 0
