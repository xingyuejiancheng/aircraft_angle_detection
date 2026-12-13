#!/usr/bin/env bash
set -euo pipefail

if (( EUID != 0 )); then
    printf '%s\n' 'Run this as root with sudo.' >&2
    exit 1
fi

if [[ $(ps -p 1 -o comm=) == systemd ]]; then
    systemctl start docker
    docker info --format '{{.ServerVersion}}'
    exit
fi

if ! grep -qi 'microsoft' /proc/sys/kernel/osrelease; then
    printf '%s\n' 'Start Docker with the service manager on this host.' >&2
    exit 1
fi

exec 9>/run/aircraft-tug-docker.lock
flock -x 9
if ! docker info >/dev/null 2>&1; then
    umask 027
    nohup setsid dockerd --bridge=none --iptables=false --ip6tables=false \
        --ip-forward=false --ip-masq=false </dev/null >>/var/log/docker-wsl.log 2>&1 9>&- &
fi
for ((attempt=0; attempt<25; attempt++)); do
    if docker info --format '{{.ServerVersion}} {{.Driver}}' 2>/dev/null; then
        exit 0
    fi
    sleep 1
done
tail -25 /var/log/docker-wsl.log >&2
exit 1
