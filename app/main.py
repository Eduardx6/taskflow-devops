"""TaskFlow API - API REST simples para gerenciamento de tarefas."""
from collections import Counter
from threading import Lock

from flask import Flask, Response, jsonify, request

VALID_STATUS = {"pendente", "em_andamento", "concluida"}


def create_app() -> Flask:
    app = Flask(__name__)
    tasks: dict[int, dict] = {}
    counter = {"next_id": 1}

    requests = Counter()
    metrics_lock = Lock()

    @app.after_request
    def record_request(response):
        if request.path != "/metrics":
            with metrics_lock:
                requests[(request.method, response.status_code)] += 1
        return response

    @app.get("/metrics")
    def metrics():
        lines = ["# HELP taskflow_http_requests_total HTTP requests by method and status.",
                 "# TYPE taskflow_http_requests_total counter"]
        with metrics_lock:
            for (method, status), count in sorted(requests.items()):
                lines.append(
                    f'taskflow_http_requests_total{{method="{method}",status="{status}"}} {count}'
                )
        return Response("\n".join(lines) + "\n", mimetype="text/plain")

    @app.get("/health")
    def health():
        return jsonify(status="ok"), 200

    @app.get("/tasks")
    def list_tasks():
        status = request.args.get("status")
        items = list(tasks.values())
        if status:
            items = [t for t in items if t["status"] == status]
        return jsonify(items), 200

    @app.post("/tasks")
    def create_task():
        data = request.get_json(silent=True) or {}
        title = data.get("title", "") if isinstance(data, dict) else ""
        title = title.strip() if isinstance(title, str) else ""
        if not title:
            return jsonify(error="O campo 'title' é obrigatório"), 400
        task = {"id": counter["next_id"], "title": title, "status": "pendente"}
        tasks[task["id"]] = task
        counter["next_id"] += 1
        return jsonify(task), 201

    @app.get("/tasks/<int:task_id>")
    def get_task(task_id: int):
        task = tasks.get(task_id)
        if task is None:
            return jsonify(error="Tarefa não encontrada"), 404
        return jsonify(task), 200

    @app.patch("/tasks/<int:task_id>")
    def update_task(task_id: int):
        task = tasks.get(task_id)
        if task is None:
            return jsonify(error="Tarefa não encontrada"), 404
        data = request.get_json(silent=True) or {}
        status = data.get("status") if isinstance(data, dict) else None
        if not isinstance(status, str) or status not in VALID_STATUS:
            return jsonify(error="Status inválido"), 400
        task["status"] = status
        return jsonify(task), 200

    @app.delete("/tasks/<int:task_id>")
    def delete_task(task_id: int):
        if tasks.pop(task_id, None) is None:
            return jsonify(error="Tarefa não encontrada"), 404
        return "", 204

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
