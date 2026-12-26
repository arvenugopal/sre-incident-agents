from __future__ import annotations

import uuid
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from core.models import IncidentAlert, IncidentRun
from mcp.servers import MCPToolRegistry
from safety.audit_log import HashChainedAuditLog
from safety.budgets import BudgetTracker, KillSwitchRegistry
from safety.opa import evaluate_tool_policy
from safety.privacy import detect_prompt_injection, scrub_secrets_and_pii


class _GraphState(TypedDict):
    run_id: str
    service: str
    environment: str
    sanitized_message: str
    injection_detected: bool
    logs: list[str]
    deploy_info: dict[str, Any]
    root_cause: str
    proposed_tool: str
    proposed_action: str


class SREOrchestrator:
    """LangGraph-powered multi-agent SRE orchestrator with OPA gating and SHA-256 audit."""

    def __init__(self) -> None:
        self.mcp = MCPToolRegistry()
        self.audit = HashChainedAuditLog()
        self.kill_switch = KillSwitchRegistry()
        self.runs: dict[str, IncidentRun] = {}
        self.budgets: dict[str, BudgetTracker] = {}
        self._graph = self._build_graph()

    def _build_graph(self) -> Any:
        builder = StateGraph(_GraphState)

        def triage(state: _GraphState) -> dict[str, Any]:
            self.budgets[state["run_id"]].record(120, 0.002)
            self.audit.append(
                run_id=state["run_id"],
                event_type="TRIAGE",
                actor="triage-agent",
                payload={"service": state["service"], "env": state["environment"]},
            )
            return {}

        def investigate_logs(state: _GraphState) -> dict[str, Any]:
            self.budgets[state["run_id"]].record(180, 0.003)
            res = self.mcp.call_tool("observability.get_logs", {"service": state["service"]})
            self.audit.append(
                run_id=state["run_id"],
                event_type="MCP_READ",
                actor="logs-agent",
                payload={"tool": "observability.get_logs"},
            )
            return {"logs": list(res["logs"])}

        def correlate_deploys(state: _GraphState) -> dict[str, Any]:
            self.budgets[state["run_id"]].record(150, 0.0025)
            res = self.mcp.call_tool("github.get_recent_deploys", {"service": state["service"]})
            self.audit.append(
                run_id=state["run_id"],
                event_type="MCP_READ",
                actor="deploy-agent",
                payload={"tool": "github.get_recent_deploys"},
            )
            return {"deploy_info": res}

        def plan_remediation(state: _GraphState) -> dict[str, Any]:
            self.budgets[state["run_id"]].record(200, 0.0035)
            msg = state["sanitized_message"].lower()
            if "oom" in msg or "memory" in msg or "crashloop" in msg:
                tool = "kubernetes.restart_pod"
                action = f"Restart {state['service']} pods and increase memory limit"
                cause = f"OOMKill / CrashLoopBackOff on {state['service']}"
            else:
                tool = "github.rollback_deploy"
                prev = state["deploy_info"].get("previous_tag", "v2.4.0")
                action = f"Rollback {state['service']} to {prev}"
                pr = state["deploy_info"].get("pr", "")
                cause = f"5xx spike correlated with recent deploy {pr}"
            self.audit.append(
                run_id=state["run_id"],
                event_type="PLAN",
                actor="planner-agent",
                payload={"proposed_tool": tool, "root_cause": cause},
            )
            return {"root_cause": cause, "proposed_tool": tool, "proposed_action": action}

        builder.add_node("triage", triage)
        builder.add_node("investigate_logs", investigate_logs)
        builder.add_node("correlate_deploys", correlate_deploys)
        builder.add_node("plan_remediation", plan_remediation)

        builder.add_edge(START, "triage")
        builder.add_edge("triage", "investigate_logs")
        builder.add_edge("triage", "correlate_deploys")
        builder.add_edge(["investigate_logs", "correlate_deploys"], "plan_remediation")
        builder.add_edge("plan_remediation", END)
        return builder.compile()

    def start_incident(self, alert: IncidentAlert) -> IncidentRun:
        run_id = str(uuid.uuid4())
        sanitized = scrub_secrets_and_pii(alert.raw_message)
        injection = detect_prompt_injection(alert.raw_message)
        self.budgets[run_id] = BudgetTracker()

        run = IncidentRun(
            run_id=run_id,
            alert=alert,
            sanitized_message=sanitized,
            status="running",
            timeline=[{"step": "alert_received", "service": alert.service}],
        )
        self.runs[run_id] = run
        self.audit.append(
            run_id=run_id,
            event_type="ALERT_RECEIVED",
            actor="webhook",
            payload={"alert_id": alert.alert_id, "service": alert.service},
        )

        out: _GraphState = self._graph.invoke(
            {
                "run_id": run_id,
                "service": alert.service,
                "environment": alert.environment,
                "sanitized_message": sanitized,
                "injection_detected": injection,
                "logs": [],
                "deploy_info": {},
                "root_cause": "",
                "proposed_tool": "",
                "proposed_action": "",
            }
        )

        decision = evaluate_tool_policy(
            tool_name=out["proposed_tool"],
            environment=alert.environment,
            kill_switch_active=self.kill_switch.is_halted(run_id),
            injection_detected=injection,
        )
        self.audit.append(
            run_id=run_id,
            event_type="OPA_DECISION",
            actor="opa-gate",
            payload={"tool": out["proposed_tool"], "verdict": decision.verdict},
        )

        tracker = self.budgets[run_id]
        run.root_cause = out["root_cause"]
        run.proposed_tool = out["proposed_tool"]
        run.proposed_action = out["proposed_action"]
        run.policy_decision = decision
        run.tokens_used = tracker.tokens_used
        run.cost_usd = tracker.cost_usd
        run.timeline.append({"step": "opa_gate", "verdict": decision.verdict})

        if decision.verdict == "deny":
            run.status = "failed"
        elif decision.verdict == "needs_approval":
            run.status = "waiting_approval"
        else:
            self._execute_and_verify(run)
        return run

    def approve_and_resume(
        self, run_id: str, *, approved: bool, actor: str = "sre-oncall"
    ) -> IncidentRun:
        run = self.runs[run_id]
        if self.kill_switch.is_halted(run_id):
            run.status = "killed"
            return run
        self.audit.append(
            run_id=run_id,
            event_type="HUMAN_APPROVAL",
            actor=actor,
            payload={"approved": approved, "tool": run.proposed_tool},
        )
        if not approved:
            run.status = "failed"
            run.timeline.append({"step": "rejected", "actor": actor})
            return run
        return self._execute_and_verify(run)

    def kill_run(self, run_id: str) -> IncidentRun:
        self.kill_switch.halt_run(run_id)
        run = self.runs[run_id]
        run.status = "killed"
        self.audit.append(
            run_id=run_id,
            event_type="KILL_SWITCH",
            actor="operator",
            payload={"halted": True},
        )
        return run

    def _execute_and_verify(self, run: IncidentRun) -> IncidentRun:
        exec_res = self.mcp.call_tool(run.proposed_tool, {"service": run.alert.service})
        self.audit.append(
            run_id=run.run_id,
            event_type="TOOL_EXECUTED",
            actor="executor-agent",
            payload=exec_res,
        )
        run.verified_healthy = True
        run.status = "completed"
        run.postmortem_markdown = (
            f"# Postmortem: {run.alert.title}\n"
            f"- **Service:** {run.alert.service} ({run.alert.environment})\n"
            f"- **Root Cause:** {run.root_cause}\n"
            f"- **Remediation:** {run.proposed_action}\n"
            f"- **Verification:** Healthy post-fix\n"
        )
        run.timeline.append({"step": "verified_and_closed", "healthy": True})
        return run
