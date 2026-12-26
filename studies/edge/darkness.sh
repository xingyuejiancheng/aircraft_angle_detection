#!/bin/bash
set -euo pipefail
# Same input twice. Only compare the visual contrast threshold, not a trained classifier.
sed 's/if(best>14)/if(best>4.5)/' edge.cpp > dark_test.cpp
g++ -O3 -std=c++17 dark_test.cpp -o dark_test
for kind in night shared;do
 n=100; seed=19
 if [[ $kind = shared ]];then n=45;seed=21;fi
 mkdir -p samples/low_$kind
 ./sim "$kind" 0 "$n" "$seed" | ./dark_test "low_$kind.csv" "samples/low_$kind"
done
