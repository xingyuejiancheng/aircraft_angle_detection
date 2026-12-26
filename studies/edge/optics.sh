#!/bin/bash
set -euo pipefail
src=$1
label=$2
lens=$3
yaw=$4
seed=$5
mkdir -p "samples/$label"
./sim "$src" 0 300 "$seed" "$lens" "$yaw" < "${RAW:-/tmp/raw}/$src.bin" | ./edge "$label.csv" "samples/$label" "$lens" "$yaw"
cut -d, -f14 "$label.csv" | sort | uniq -c
