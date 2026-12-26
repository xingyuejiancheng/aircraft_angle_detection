#!/bin/bash
set -euo pipefail
p=$1
mkdir -p "samples/$p"
./sim "$p" "${2:-0}" "${3:-300}" "${4:-17}" | ./edge "$p.csv" "samples/$p"
test "$(wc -l < "$p.csv")" -eq "$((${3:-300}-${2:-0}+1))"
