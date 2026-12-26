#!/bin/bash
set -euo pipefail
mkdir -p lens4
sed 's/inline double F=6/inline double F=4/' geometry.hpp > lens4/geometry.hpp
sed 's/double mount=14/double mount=23/' simulate.cpp > lens4/simulate.cpp
(cd lens4 && g++ -O3 -I.. -std=c++17 simulate.cpp -o sim)
for p in shared fault night wet;do
 case $p in
 shared) n=45;seed=21;;
 fault) n=300;seed=32;;
 night) n=100;seed=19;;
 wet) n=110;seed=35;;
 esac
 mkdir -p samples/alt_$p
 ./lens4/sim "$p" 0 "$n" "$seed" | ./edge "alt_$p.csv" "samples/alt_$p" 4 23
done
