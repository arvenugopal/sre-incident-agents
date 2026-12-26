# `sre-incident-agents` — System Architecture

## 1. Overview

`sre-incident-agents` is an event-driven, multi-agent DevOps & SRE platform that automates production alert triage, root-cause correlation, guarded remediation, health verification, and postmortem generation.

---

## 2. Architecture Diagram

```mermaid
flowchart TB
    ALERTS["Alerts Webhook (CloudWatch / Prometheus / PagerDuty)"] --> API["FastAPI Control Plane (api/app.py)"]
    UI["Live SRE & Guardrails Console (ui/index.html)"] <--> API
    API --> ORCH["LangGraph Orchestrator (core/orchestrator.py)"]

    subgraph GRAPH["LangGraph Specialist Graph"]
        TRIAGE["Triage Agent"] --> LOGS["Logs & Metrics Agent"]
        TRIAGE --> DEPLOY["Deploy Correlator Agent"]
        LOGS --> PLAN["Remediation Planner"]
        DEPLOY --> PLAN
    end

    ORCH --> GRAPH
    PLAN --> OPA["OPA Policy Gate (safety/opa.py)"]
    OPA -->|Read-Only| EXEC["MCP Executor"]
    OPA -->|Mutating Action| HUMAN["Human Approval (UI / API)"]
    HUMAN -->|Approved| EXEC
    EXEC --> VERIFY["Health Verifier & Postmortem Writer"]

    ORCH --> SCRUB["Pre-LLM Secret & PII Scrubber (safety/privacy.py)"]
    ORCH --> BUDGET["BudgetTracker & KillSwitch (safety/budgets.py)"]
    ORCH --> AUDIT["SHA-256 Hash-Chained Audit Log (safety/audit_log.py)"]
    ORCH --> MCP["MCP Tool Registry (mcp/servers.py)"]
```

---

## 3. Core Components

| Component | Path | Responsibility |
|---|---|---|
| **Core Models** | `core/models.py` | `IncidentAlert`, `PolicyDecision`, and `IncidentRun` schemas. |
| **Orchestrator** | `core/orchestrator.py` | `LangGraph` `StateGraph` running parallel `investigate_logs` + `correlate_deploys`, OPA gating, human approval interrupts, and postmortem generation. |
| **MCP Servers** | `mcp/servers.py` | `observability`, `kubernetes`, `github`, and `runbooks` tool calls behind `MCPToolRegistry`. |
| **Privacy & Injection** | `safety/privacy.py` | Redacts AWS keys, Bearer tokens, and emails before LLM calls; detects prompt-injection phrases. |
| **OPA Policy Gate** | `safety/opa.py` | Auto-allows read-only tools, requires human approval for mutating tools, and denies unknown/injected/killed actions. |
| **Budgets & Kill Switch** | `safety/budgets.py` | Enforces per-run token/USD caps and supports instant halt. |
| **Audit Log** | `safety/audit_log.py` | Append-only SHA-256 hash-chained log with `verify_chain()`. |
| **API & UI** | `api/app.py`, `ui/index.html` | FastAPI endpoints (`/api/v1/alerts`, `/approve`, `/kill`, `/audit/verify`) and live browser console. |
| **Eval Gate** | `evals/runner.py` | Automated scenario suite failing CI if pass rate drops below threshold or audit chain breaks. |
| **AWS Terraform** | `infra/aws/main.tf` | ECS Fargate cluster, KMS-encrypted S3 audit bucket, and Secrets Manager (`ap-southeast-1`). |
