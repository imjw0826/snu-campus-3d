#!/bin/sh
# 전체 생성: sh make.sh [dem|net|surf|feat|pack|js] — 준 단계부터 끝까지
set -e; cd "$(dirname "$0")"; P=${W2_PY:-$HOME/snu-w2-work/v/bin/python}
case "${1:-dem}" in dem) $P dem.py;& net) $P network.py;& surf) $P surface.py;& feat) $P features.py;& pack) $P export.py; node pack.mjs;& js) npx esbuild src/main.js --bundle --minify --format=esm --target=es2022 --outfile=../../dist/world2/app.js --log-level=warning;; esac
