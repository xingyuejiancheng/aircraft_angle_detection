#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -O3 -std=c++17 edge.cpp -o edge
echo "Replay of predecoded native little-endian LP64 records only"
if [[ -f demo.bin ]];then
  python3 bench.py demo.bin "${1:-5}"
  ./edge replay.csv <demo.bin
  python3 - <<'PY'
import csv,math
a=list(csv.DictReader(open('expected.csv')))
b=list(csv.DictReader(open('replay.csv')))
assert len(a)==len(b)==10
for p,q in zip(a,b):
 assert all(p[k]==q[k] for k in ['frame','pts','state','guard'])
 assert abs(float(p['estimate'])-float(q['estimate']))<.005
print('10/10 sensor replay checks passed')
PY
else
  echo 'Generate demo.bin with ./sim normal 0 10 4 >demo.bin and ./edge expected.csv <demo.bin, or use the packaged sample.'
  exit 2
fi
