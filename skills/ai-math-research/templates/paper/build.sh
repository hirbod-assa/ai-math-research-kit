#!/bin/bash
# Minimal build. In a real project, run the data -> numbers/tables/figures scripts first, then compile; require 0 errors and 0 undefined references.
set -e; cd "$(dirname "$0")"
pdflatex -interaction=nonstopmode main.tex >/dev/null; bibtex main >/dev/null || true
pdflatex -interaction=nonstopmode main.tex >/dev/null; pdflatex -interaction=nonstopmode main.tex >/dev/null
echo "errors: $(grep -c '^!' main.log)  undefined: $(grep -c 'undefined' main.log)"
