#!/bin/sh
# Render every view of both cases. usage: ./render_all.sh [samples] [res_x]
set -e
cd "$(dirname "$0")"
S=${1:-32}; X=${2:-1500}
for job in "single300 top" "double200 top" "single300 section" "double200 section" "double200 bottom"; do
    set -- $job
    python3 scene3.py "$1" "$2" "renders/${1}_${2}.png" "$S" "$X"
done
