from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from core.models import IncidentAlert
from core.orchestrator import SREOrchestrator

UI_PATH = Path(__file__).resolve().parent.parent / "ui" / "index.html"


class ApprovalInput(BaseModel):
    approved: bool
    actor: str = "sre-oncall"


def create_app() -> FastAPI:
    app = FastAPI(title="sre-incident-agents", version="0.1.0")
    orch = SREOrchestrator()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "orchestrator": "langgraph"}

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return UI_PATH.read_text(encoding="utf-8")

    @app.post("/api/v1/alerts")
    def ingest_alert(alert: IncidentAlert) -> dict[str, Any]:
        run = orch.start_incident(alert)
        return run.model_dump(mode="json")

    @app.get("/api/v1/runs")
    def list_runs() -> dict[str, Any]:
        return {"items": [r.model_dump(mode="json") for r in orch.runs.values()]}

    @app.post("/api/v1/runs/{run_id}/approve")
    def approve_run(run_id: str, body: ApprovalInput) -> dict[str, Any]:
        if run_id not in orch.runs:
            raise HTTPException(status_code=404, detail="Run not found")
        run = orch.approve_and_resume(run_id, approved=body.approved, actor=body.actor)
        return run.model_dump(mode="json")

    @app.post("/api/v1/runs/{run_id}/kill")
    def kill_run(run_id: str) -> dict[str, Any]:
        if run_id not in orch.runs:
            raise HTTPException(status_code=404, detail="Run not found")
        run = orch.kill_run(run_id)
        return run.model_dump(mode="json")

    @app.get("/api/v1/audit/verify")
    def verify_audit() -> dict[str, Any]:
        valid, bad_idx = orch.audit.verify_chain()
        latest = orch.audit.entries[-1].entry_hash if orch.audit.entries else ""
        return {
            "chain_valid": valid,
            "first_bad_index": bad_idx,
            "entries": len(orch.audit.entries),
            "latest_hash": latest,
        }

    return app


app = create_app()
