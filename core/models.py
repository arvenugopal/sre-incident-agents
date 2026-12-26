from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(UTC)


class IncidentAlert(BaseModel):
    """Inbound production alert payload from CloudWatch, Prometheus, or PagerDuty."""

    alert_id: str
    service: str
    environment: Literal["dev", "stage", "prod"] = "prod"
    severity: Literal["low", "medium", "high", "critical"] = "high"
    title: str
    raw_message: str


class PolicyDecision(BaseModel):
    """OPA policy evaluation output for a proposed SRE tool call."""

    verdict: Literal["allow", "needs_approval", "deny"]
    reason: str
    required_role: str | None = None


class IncidentRun(BaseModel):
    """Full stateful record of an automated SRE incident investigation and fix."""

    run_id: str
    alert: IncidentAlert
    sanitized_message: str
    status: Literal[
        "running", "waiting_approval", "completed", "failed", "killed"
    ] = "running"
    root_cause: str = ""
    proposed_action: str = ""
    proposed_tool: str = ""
    policy_decision: PolicyDecision | None = None
    verified_healthy: bool = False
    postmortem_markdown: str = ""
    tokens_used: int = 0
    cost_usd: float = 0.0
    timeline: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utcnow)
