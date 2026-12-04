#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
image=${1:?Uso: bash scripts/deploy.sh IMAGEM}
mkdir -p .deploy
previous=$(cat .deploy/current 2>/dev/null || true)
export TASKFLOW_IMAGE="$image"
if ! docker image inspect "$image" >/dev/null 2>&1; then docker pull "$image"; fi
if docker compose up -d --wait --wait-timeout 120 && curl -fsS http://localhost:8000/health; then
  if [[ -n "$previous" && "$previous" != "$image" ]]; then
    printf '%s\n' "$previous" > .deploy/previous
  fi
  printf '%s\n' "$image" > .deploy/current
else
  docker compose logs --no-color --tail=100 || true
  if [[ -n "$previous" ]]; then
    echo "Falha no deploy; restaurando $previous"
    TASKFLOW_IMAGE="$previous" docker compose up -d --wait --wait-timeout 120
  else
    docker compose down
  fi
  exit 1
fi
