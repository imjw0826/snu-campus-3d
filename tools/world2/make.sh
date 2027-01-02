#!/bin/sh
# 전체 생성: sh make.sh [dem|net|surf|feat|pack|js] — 준 단계부터 끝까지
set -e; cd "$(dirname "$0")"; P=${W2_PY:-$HOME/snu-w2-work/v/bin/python}
case "${1:-dem}" in dem) $P dem.py;& net) $P network.py;& surf) $P surface.py;& feat) $P features.py;& pack) $P export.py; node pack.mjs;& js) npx esbuild src/main.js --bundle --minify --format=esm --target=es2022 --legal-comments=none --outfile=../../dist/world2/app.js --log-level=warning; perl -0pi -e 's/\n\t+/\n/g; s/\n\/\/[^\n`]*(?=\n)//g; s/\n{2,}/\n/g' ../../dist/world2/app.js;; esac  # js 끝의 perl은 셰이더 문자열의 들여쓰기와 주석 줄을 걷는다
