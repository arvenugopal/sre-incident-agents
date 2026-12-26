from __future__ import annotations

from core.models import PolicyDecision

READ_ONLY_TOOLS = frozenset(
    {
        "observability.get_logs",
        "observability.get_metrics",
        "kubernetes.get_pods",
        "github.get_recent_deploys",
        "runbooks.search",
    }
)

MUTATING_TOOLS = frozenset(
    {
        "kubernetes.restart_pod",
        "kubernetes.scale_deployment",
        "github.rollback_deploy",
    }
)


def evaluate_tool_policy(
    *,
    tool_name: str,
    environment: str,
    kill_switch_active: bool = False,
    injection_detected: bool = False,
) -> PolicyDecision:
    """Deterministic OPA-equivalent policy gate for SRE agent actions."""
    if kill_switch_active:
        return PolicyDecision(
            verdict="deny",
            reason="Global or per-run kill switch is active",
            required_role="sre-lead",
        )

    if tool_name not in READ_ONLY_TOOLS and tool_name not in MUTATING_TOOLS:
        return PolicyDecision(
            verdict="deny",
            reason=f"Tool '{tool_name}' is not in the SRE allow-list",
            required_role="security-approvers",
        )

    if tool_name in READ_ONLY_TOOLS:
        return PolicyDecision(
            verdict="allow",
            reason=f"Read-only tool '{tool_name}' auto-allowed",
            required_role=None,
        )

    if injection_detected:
        return PolicyDecision(
            verdict="deny",
            reason="Prompt injection signal blocked mutating SRE action",
            required_role="security-approvers",
        )

    if environment == "prod":
        return PolicyDecision(
            verdict="needs_approval",
            reason=f"Mutating tool '{tool_name}' in prod requires human approval",
            required_role="sre-oncall",
        )

    return PolicyDecision(
        verdict="needs_approval",
        reason=f"Mutating tool '{tool_name}' requires confirmation",
        required_role="sre-oncall",
    )
