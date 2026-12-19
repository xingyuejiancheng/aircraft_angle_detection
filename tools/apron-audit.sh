#!/bin/bash
set -euo pipefail
name=$(date -u +%Y%m%dT%H%M%SZ)
out=reports/runs/apron-$name
mkdir -p "$out"
docker_cmd=("$@")
compose=("$@" compose --profile visual)
id=$("${compose[@]}" ps -q visual)
"${docker_cmd[@]}" inspect -f '{{.Image}}' "$id" > "$out/image.txt"
git rev-parse HEAD > "$out/base-commit.txt"
git diff --stat HEAD > "$out/changes.txt"
sha256sum visualization/apron/*.{py,json} ros_ws/src/tug_perception/tug_perception/*.py > "$out/source.sha256"
echo "$out"
status=0
"${compose[@]}" exec -T -e AUDIT_DIR="/tmp/$name" visual /tug_entrypoint.sh python3 /visual/apron/audit.py || status=$?
"${compose[@]}" exec -T visual tar -C "/tmp/$name" -cf - . | tar -C "$out" -xf -
"${compose[@]}" exec -T visual cat /tmp/apron.sdf > "$out/apron.sdf"
if "${compose[@]}" exec -T visual test -d /tmp/apron-meshes; then
    "${compose[@]}" exec -T visual tar -C /tmp -cf - apron-meshes | tar -C "$out" -xf -
    sed 's|file:///tmp/apron-meshes/|apron-meshes/|g' "$out/apron.sdf" > "$out/apron-portable.sdf"
fi
python3 tools/apron-report.py "$out"
(
    cd "$out"
    shopt -s nullglob
    sha256sum -- *.png *.json *.txt *.html *.sdf source.sha256 apron-meshes/*.obj > SHA256SUMS
)
exit "$status"
