#!/bin/bash
set -euo pipefail
python3 generalize.py
# Rebuild the ray caster with the alternative camera, no other changes.
sed 's/inline double F=6/inline double F=4/' geometry.hpp > challenge/geometry.hpp
sed 's/double mount=14/double mount=23/' simulate.cpp > challenge/simulate.cpp
mkdir -p samples/challenge
(cd challenge && g++ -O3 -I.. -std=c++17 simulate.cpp -o sim && ./sim stress 0 300 99) | ./edge challenge.csv samples/challenge 4 23
