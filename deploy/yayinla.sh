#!/usr/bin/env bash
# Sunucuda main'in son hâlini yayına alır.
# GitHub Actions'ın SSH anahtarı authorized_keys'te bu betiğe kilitlidir (command=...):
# o anahtarla başka bir komut çalıştırılamaz.
set -euo pipefail

cd "$(dirname "$0")/.."

git fetch --quiet origin main
git reset --hard --quiet origin/main
echo "Yayınlanan sürüm: $(git log -1 --format='%h %s')"

docker compose up -d --build --remove-orphans --wait
docker image prune -f >/dev/null
docker compose ps
