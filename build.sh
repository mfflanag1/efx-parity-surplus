#!/bin/sh
set -eu
cd "$(dirname "$0")"
export SOURCE_DATE_EPOCH=1797163200
export FORCE_SOURCE_DATE=1
mkdir -p tmp/pdfs
for pass in 1 2 3; do
  pdflatex -shell-restricted -halt-on-error -file-line-error -interaction=nonstopmode -output-directory=tmp/pdfs manuscript.tex >tmp/pdfs/build.txt || { tail -40 tmp/pdfs/build.txt; exit 1; }
done
if grep -E 'LaTeX Warning|Package .* Warning|Overfull|Underfull|undefined references|missing character|Missing character' tmp/pdfs/manuscript.log; then
  echo 'Review the log above before distributing the preprint.' >&2
  exit 1
fi
cp tmp/pdfs/manuscript.pdf efx-parity-surplus.pdf
rm -rf tmp
