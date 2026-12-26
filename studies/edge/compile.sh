#!/bin/bash
set -eu
g++ -O3 -std=c++17 simulate.cpp -o sim
g++ -O3 -std=c++17 edge.cpp -o edge
