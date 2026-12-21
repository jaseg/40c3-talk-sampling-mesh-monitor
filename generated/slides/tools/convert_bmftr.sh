#!/bin/sh
# Converts the BMFTR funding logo (EPS, repo root) to SVG for the deck. Needs ghostscript and poppler.
set -e
cd "$(dirname "$0")/.."
gs -q -dNOPAUSE -dBATCH -dEPSCrop -sDEVICE=pdfwrite -o /tmp/bmftr.pdf ../../BMFTR_en_grau_gef_durch.eps
pdftocairo -svg /tmp/bmftr.pdf img/logos/bmftr.svg
# then: node tools/dark_logos.js (dark-mode BMFTR and TUDa variants)
