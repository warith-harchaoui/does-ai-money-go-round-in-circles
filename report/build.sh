#!/bin/bash
# Builds the report in both languages: rapport.tex (French) and report-en.tex (English).
# Measures and debt first (make results debt at the repository root), then the numbers, then LuaLaTeX + biber.
set -e
cd "$(dirname "$0")"
export PYTHONPATH="$(cd .. && pwd)/src"
PY=${PY:-python3}
(cd .. && $PY -m csai.measures > /dev/null && $PY -m csai.debt > /dev/null)
$PY tools/gen_numbers.py
mkdir -p build
for f in rapport report-en; do
  latexmk -lualatex -interaction=nonstopmode -halt-on-error -outdir=build "$f.tex" > "build/$f.latexmk.log" 2>&1 ||
    { tail -40 "build/$f.latexmk.log"; exit 1; }
done
cp build/rapport.pdf l-argent-de-l-ia-tourne-t-il-en-rond.pdf
cp build/report-en.pdf does-ai-money-go-round-in-circles.pdf
echo "Wrote l-argent-de-l-ia-tourne-t-il-en-rond.pdf and does-ai-money-go-round-in-circles.pdf"
