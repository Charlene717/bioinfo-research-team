#!/usr/bin/env bash
# Export both decks to PDF and per-slide PNGs (about 1600 px wide).
# Usage: bash slides/export.sh      (override the converter with SOFFICE=/path/to/soffice)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
SOFFICE="${SOFFICE:-soffice}"
for lang in en zh-TW; do
  base="crc-lee2020_walkthrough.${lang}"
  rm -f "${here}/${base}.pdf"
  "${SOFFICE}" --headless --convert-to pdf --outdir "${here}" "${here}/${base}.pptx" >/dev/null 2>&1
  mkdir -p "${here}/img/${lang}"
  rm -f "${here}/img/${lang}"/slide-*.png
  pdftoppm -png -scale-to-x 1600 -scale-to-y -1 "${here}/${base}.pdf" "${here}/img/${lang}/slide" 2>/dev/null
  # pdftoppm writes slide-01.png ... (zero-padded to the page-count width)
  echo "${lang}: $(ls "${here}/img/${lang}" | wc -l) images"
done
