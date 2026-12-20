#!/bin/bash
set -euo pipefail
name=demo-$(date -u +%Y%m%dT%H%M%SZ)
dir="reports/runs/$name"
mkdir -p "$dir"
cmd=("$@" compose exec -T visual)
topics=(/clock /tug/sim/traffic /tug/lidar/points /tug/sim/scene /tug/sim/truth /tug/perception/estimate
        /tug/fusion/estimate /tug/audit/comparison /tug/camera/front /tug/camera/overview
        /tug/camera/recognition /tug/perception/center)
status=0
"${cmd[@]}" /tug_entrypoint.sh timeout -s INT 35 ros2 bag record --use-sim-time -s mcap \
    --storage-preset-profile zstd_fast -o "/tmp/$name" --topics "${topics[@]}" || status=$?
[[ "$status" == 124 || "$status" == 0 ]] || exit "$status"
"${cmd[@]}" /tug_entrypoint.sh ros2 bag info "/tmp/$name" | tee "$dir/info.txt"
"${cmd[@]}" tar -C "/tmp/$name" -cf - . | tar -C "$dir" -xf -
(cd "$dir"; sha256sum *.mcap metadata.yaml info.txt > SHA256SUMS)
echo "$dir"
