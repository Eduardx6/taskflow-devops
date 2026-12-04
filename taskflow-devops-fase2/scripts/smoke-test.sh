#!/usr/bin/env bash
set -euo pipefail
base=http://localhost:8000
curl -fsS "$base/health"
created=$(curl -fsS -X POST "$base/tasks" -H 'Content-Type: application/json' -d '{"title":"Teste CD"}')
id=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])' <<< "$created")
curl -fsS "$base/tasks/$id"
curl -fsS -X PATCH "$base/tasks/$id" -H 'Content-Type: application/json' -d '{"status":"concluida"}'
curl -fsS -X DELETE "$base/tasks/$id"
curl -fsS "$base/metrics" | grep 'taskflow_http_requests_total'
for i in $(seq 1 30); do
  if curl -fsSG http://localhost:9090/api/v1/query --data-urlencode 'query=up{job="taskflow"}' | python3 -c 'import json,sys; d=json.load(sys.stdin); assert any(x["value"][1]=="1" for x in d["data"]["result"])'; then
    curl -fsS http://localhost:3000/api/health
    echo 'Smoke test, coleta Prometheus e Grafana OK'
    exit 0
  fi
  sleep 3
done
exit 1
