#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
previous=${1:-$(cat .deploy/previous 2>/dev/null || true)}
[[ -n "$previous" ]] || { echo 'Informe a imagem anterior.' >&2; exit 1; }
bash scripts/deploy.sh "$previous"
