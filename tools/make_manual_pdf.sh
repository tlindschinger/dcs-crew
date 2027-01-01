#!/bin/bash
# v1.60 (Toni, 1 Jan): a fresh PDF of the manual in every build, for the release zip:
#   manual/DCSCrew_Manual_1.0.docx -> mod/DCSCrew/DCSCrew_Manual.pdf  (Saved Games\DCS\DCSCrew\ after install)
# Needs LibreOffice (soffice). Run from anywhere: bash tools/make_manual_pdf.sh
set -e
cd "$(dirname "$0")/.."
SRC=manual/DCSCrew_Manual_1.0.docx
OUT=mod/DCSCrew/DCSCrew_Manual.pdf
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
cp "$SRC" "$TMP/DCSCrew_Manual.docx"
soffice --headless -env:UserInstallation=file://$TMP/profile --convert-to pdf --outdir "$TMP" "$TMP/DCSCrew_Manual.docx" >/dev/null 2>&1
test -s "$TMP/DCSCrew_Manual.pdf" || { echo "make_manual_pdf: no PDF made" >&2; exit 1; }
head -c 5 "$TMP/DCSCrew_Manual.pdf" | grep -q '%PDF-' || { echo "make_manual_pdf: not a PDF" >&2; exit 1; }
mkdir -p mod/DCSCrew
cp "$TMP/DCSCrew_Manual.pdf" "$OUT"
echo "$OUT ($(stat -c %s "$OUT") bytes)"
