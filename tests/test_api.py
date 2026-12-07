import pytest
from app import create_app
from app.database.repository import MetricsRepository
from app.services.controller import SystemController


@pytest.fixture
def client(tmp_path):
    app = create_app()
    app.config["TESTING"] = True

    # Stop the background poller and swap in a temp DB for clean tests
    app.config["POLLER"].stop()
    test_repo = MetricsRepository(db_path=tmp_path / "api_test.db")
    app.config["REPO"] = test_repo
    app.config["CONTROLLER"] = SystemController(test_repo)

    with app.test_client() as test_client:
        yield test_client


def test_status_endpoint(client):
    res = client.get("/api/status")
    assert res.status_code == 200
    data = res.get_json()
    assert "hostname" in data
    assert "kernel" in data
    assert data["uptime_seconds"] >= 0


def test_metrics_history_endpoint(client):
    res = client.get("/api/metrics/history?minutes=30")
    assert res.status_code == 200
    assert isinstance(res.get_json(), list)


def test_ports_and_workloads_endpoints(client):
    assert client.get("/api/ports").status_code == 200
    assert client.get("/api/workloads").status_code == 200


def test_refuses_to_kill_pid_1(client):
    res = client.delete("/api/ports/1")
    assert res.status_code == 400
    data = res.get_json()
    assert data["status"] == "error"
    assert "protected" in data["message"].lower()


def test_ollama_action_validation(client):
    res = client.post("/api/ollama/action", json={})
    assert res.status_code == 400
    assert res.get_json()["status"] == "error"