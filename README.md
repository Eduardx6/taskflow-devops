# TaskFlow API – DevOps na Prática (Fases 1 e 2)

API REST simples de gerenciamento de tarefas, usada como base para praticar integração contínua (GitHub Actions) e infraestrutura como código (Terraform / AWS).

## Estrutura

```
app/                  Aplicação Flask
tests/                Testes automatizados (pytest)
Dockerfile            Imagem da aplicação
.github/workflows/    Pipeline de CI (GitHub Actions)
infra/                Terraform (módulos network e compute + bucket S3)
```

## Executar localmente

```bash
pip install -r requirements-dev.txt
flake8 .
pytest --cov=app
python -m app.main        # http://localhost:8000/health
```

## Endpoints

| Método | Rota             | Descrição                         |
|--------|------------------|-----------------------------------|
| GET    | /health          | Verificação de saúde              |
| GET    | /tasks           | Lista tarefas (`?status=`)        |
| POST   | /tasks           | Cria tarefa (`{"title": "..."}`)  |
| GET    | /tasks/{id}      | Consulta tarefa                   |
| PATCH  | /tasks/{id}      | Altera status                     |
| DELETE | /tasks/{id}      | Remove tarefa                     |

## Pipeline de CI

`.github/workflows/ci.yml` roda em todo push/PR na `main`: lint (flake8) e testes com cobertura mínima de 80% (Python 3.11 e 3.12), build da imagem Docker com smoke test e `terraform fmt/validate`.

## Infraestrutura (Terraform)

```bash
cd infra
cp terraform.tfvars.example terraform.tfvars   # ajuste seu IP e a imagem
terraform init
terraform plan
terraform apply
```

Cria VPC, sub-rede pública, Internet Gateway, Security Group, uma EC2 que executa o container e um bucket S3 (versionado, criptografado e privado). Use `terraform destroy` ao terminar para evitar custos.

## Fase 2 — Entrega contínua, monitoramento e segurança

O workflow CI foi ampliado: depois de lint, testes, validação Terraform e smoke test,
no push à main uma imagem é construída, analisada pelo Trivy e publicada no GHCR
com tag do commit. O runner baixa a imagem publicada, usa seu digest e executa o
Docker Compose (API, Prometheus e Grafana), faz testes HTTP e guarda evidências.
PRs executam a CI sem publicação. O scan bloqueia vulnerabilidades HIGH/CRITICAL
com correção disponível; vulnerabilidades sem correção exigem revisão adicional.
Somente o job de entrega tem permissão packages: write. A imagem da API usa usuário
sem privilégios e o Compose limita capacidades e portas ao localhost.

### Executar localmente (Docker Desktop com Compose v2; Git Bash no Windows)

```bash
docker build -t taskflow-api:local .
bash scripts/deploy.sh taskflow-api:local
bash scripts/smoke-test.sh
docker compose ps
docker compose logs api
```

A API fica em http://localhost:8000/health, métricas em /metrics, Prometheus em
http://localhost:9090 e Grafana em http://localhost:3000 (admin / taskflow-local-demo,
credencial exclusivamente local; altere via variável GRAFANA_PASSWORD). No Grafana,
abra Explore, selecione Prometheus e consulte `up{job="taskflow"}` ou
`sum(rate(taskflow_http_requests_total[1m]))`. A fonte já está provisionada.

Para testar rollback, construa outra tag, faça deploy dela e execute
`bash scripts/rollback.sh`. O script retorna à imagem anterior registrada;
não recupera dados de tarefas armazenados em memória. Para encerrar: `docker compose down`.

### Evidências para entrega

No GitHub Actions abra a execução da main; confira todos os jobs, faça print da
execução e da versão em Packages. Baixe os artefatos coverage-report, trivy-report
e demonstracao-devops (containers, logs, health, métricas e consulta Prometheus).
Se um job falhar, corrija antes de declarar sucesso. O pacote GHCR pode nascer privado;
o token do workflow permite acesso ao próprio pacote. Para pull local de pacote privado,
faça login no GHCR com credencial autorizada, sem versionar tokens.

### Limitações e melhorias

O ambiente do GitHub Actions é temporário e encerrado após os testes; não representa
produção permanente nem provisionamento AWS executado. Terraform da Fase 1 foi
preservado e validado pelo pipeline, mas apply exige conta e pode gerar custos.
A API usa um único worker e memória volátil; evoluir para PostgreSQL, métricas
multiprocessos, alertas, TLS, autenticação, secrets gerenciados, imagens fixadas por
digest, assinatura de artefatos e deploy persistente com aprovação e rollback validado.
As imagens Prometheus/Grafana são fixadas por versão, mas o scan atual cobre a API.

Referências: https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images
 e https://github.com/aquasecurity/trivy-action
