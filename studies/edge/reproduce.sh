#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export RAW=$(mktemp -d)
echo "Large sensor files in $RAW"
node mesh.js
python3 path.py
bash compile.sh
python3 link.py
python3 sweep.py
for p in normal stress; do
 n=4
 if [[ $p == stress ]];then n=7;fi
 mkdir -p samples/$p
 ./sim "$p" 0 300 "$n" > "$RAW/$p.bin"
 ./edge "$p.csv" "samples/$p" < "$RAW/$p.bin"
done
bash optics.sh normal wide 4 22 4
bash optics.sh normal revised 4 23 4
bash optics.sh stress wideStress 4 22 7
bash optics.sh stress holdout 4 23 7
bash runone.sh fault 0 300 32
bash runone.sh shared 0 45 21
bash runone.sh night 0 100 19
bash runone.sh wet 0 110 35
bash faults4.sh
bash darkness.sh
bash challenge.sh
python3 challenge_sweep.py
bash extra.sh
bash guard.sh
python3 score.py
python3 dashboard.py
python3 bench.py "$RAW/normal.bin" 3 > machine.txt
