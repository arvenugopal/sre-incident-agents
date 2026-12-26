from __future__ import annotations

from typing import Any


class MCPToolRegistry:
    """Unified MCP tool router for Kubernetes, Observability, GitHub, and Runbooks."""

    def call_tool(self, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        service = str(args.get("service", "payments-api"))
        if tool_name == "observability.get_logs":
            return {
                "server": "observability",
                "logs": [
                    f"ERROR {service}: OutOfMemoryError / HTTP 502 spike after v2.4.1",
                    f"WARN {service}: readiness probe failed on pod {service}-7d9b",
                ],
            }
        if tool_name == "observability.get_metrics":
            return {"server": "observability", "error_rate_pct": 18.4, "p99_ms": 1420}
        if tool_name == "kubernetes.get_pods":
            return {
                "server": "kubernetes",
                "pods": [{"name": f"{service}-7d9b", "status": "CrashLoopBackOff"}],
            }
        if tool_name == "github.get_recent_deploys":
            return {
                "server": "github",
                "latest_commit": "a1b2c3d",
                "pr": "#412 bump worker memory limit",
                "previous_tag": "v2.4.0",
            }
        if tool_name == "runbooks.search":
            return {
                "server": "runbooks",
                "match": (
                    "RB-04: On 5xx spike after deploy, rollback to previous_tag and verify /health"
                ),
            }
        if tool_name == "github.rollback_deploy":
            return {"server": "github", "status": "rolled_back", "target_tag": "v2.4.0"}
        if tool_name == "kubernetes.restart_pod":
            return {"server": "kubernetes", "status": "restarted", "service": service}
        if tool_name == "kubernetes.scale_deployment":
            return {"server": "kubernetes", "status": "scaled", "replicas": 4}
        raise ValueError(f"Unknown MCP tool: {tool_name}")
