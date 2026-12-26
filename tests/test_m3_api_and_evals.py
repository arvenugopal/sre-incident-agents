from __future__ import annotations

from fastapi.testclient import TestClient

from api.app import create_app
from evals.runner import run_eval_gate


def test_fastapi_incident_lifecycle_ui_and_audit() -> None:
    app = create_app()
    client = TestClient(app)

    assert client.get("/health").status_code == 200
    assert "sre-incident-agents" in client.get("/").text

    res = client.post(
        "/api/v1/alerts",
        json={
            "alert_id": "ALT-500",
            "service": "checkout-api",
            "environment": "prod",
            "title": "502 Spike",
            "raw_message": "5xx spike after deploy",
        },
    )
    assert res.status_code == 200
    run_id = res.json()["run_id"]
    assert res.json()["status"] == "waiting_approval"

    approved = client.post(
        f"/api/v1/runs/{run_id}/approve",
        json={"approved": True, "actor": "sre-lead"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "completed"

    audit = client.get("/api/v1/audit/verify")
    assert audit.status_code == 200
    assert audit.json()["chain_valid"] is True


def test_eval_gate_passes_threshold() -> None:
    report = run_eval_gate(min_pass_rate=0.9)
    assert report["gate_passed"] is True
    assert report["pass_rate"] == 1.0
