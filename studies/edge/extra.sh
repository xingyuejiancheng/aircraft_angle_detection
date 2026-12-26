#!/bin/bash
set -euo pipefail
# Exploratory only. The harder trajectory informed this optical choice.
mkdir -p wide28 samples/extra
sed 's/inline double F=6/inline double F=2.8/' geometry.hpp > wide28/geometry.hpp
sed 's/double mount=14/double mount=32/' simulate.cpp > wide28/simulate.cpp
sed 's/mount==23/mount==23||mount==32/' edge.cpp > wide28/test.cpp
(cd wide28 && g++ -O3 -I.. -std=c++17 simulate.cpp -o sim && g++ -O3 -I.. -std=c++17 test.cpp -o edge)
(cd challenge && ../wide28/sim stress 0 300 99) | ./wide28/edge extra.csv samples/extra 2.8 32
