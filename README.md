# `sre-incident-agents`

## Description

`sre-incident-agents` is a production-grade multi-agent AI DevOps & SRE platform built on **LangGraph**, **MCP (Model Context Protocol)**, **FastAPI**, **OPA**, and **Amazon Bedrock + Bedrock Guardrails** (with a zero-key deterministic mock mode for offline demos and CI). It ingests production alerts, investigates logs/metrics and recent deployments in parallel, plans safe remediations behind human-in-the-loop OPA approvals, verifies service health post-fix, and writes automated postmortems backed by a SHA-256 hash-chained audit log.

## Objective

Reduce Mean Time to Resolution (MTTR) and on-call alert fatigue without sacrificing production safety: read-only triage runs automatically in seconds, while any mutating action (`rollback_deploy`, `restart_pod`, `scale_replicas`) is deterministically gated by OPA policy until an engineer approves.

---

## Architecture

```mermaid
flowchart TB
    ALERTS["Alert Webhook (CloudWatch / Prometheus / PagerDuty)"] --> API["FastAPI Control Plane + SSE"]
    UI["Next.js Live Incident & Approval UI"] <--> API
    API --> LG["LangGraph Multi-Agent Orchestrator"]

    subgraph GRAPH["LangGraph Specialist Agents"]
        TRIAGE["Triage Agent"] --> LOGS["Log & Metrics Agent"]
        TRIAGE --> DEPLOY["Deploy Correlator"]
        LOGS --> PLAN["Remediation Planner"]
        DEPLOY --> PLAN
        PLAN --> OPA["OPA Policy Gate"]
        OPA -->|Mutating Action| HUMAN["Human Approval"]
        HUMAN -->|Approved| EXEC["Sandboxed Executor"]
        EXEC --> VERIFY["Independent Verifier"]
        VERIFY --> POST["Postmortem Writer"]
    end

    LG --> MCP["MCP Tool Servers (K8s, Observability, GitHub, Runbooks)"]
    LG --> GW["Model Gateway (Bedrock + Guardrails / Mock LLM)"]
    API --> AUDIT["SHA-256 Hash-Chained Audit Log"]
```

---

## Quick Start (Zero Cloud Keys Required)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest -v
```

---

## Cloud Equivalence

| Capability | AWS (Primary) | GCP Equivalent | Azure Equivalent |
|---|---|---|---|
| **LLM + Guardrails** | Amazon Bedrock + Guardrails | Vertex AI + Model Armor | Azure AI Foundry + Content Safety |
| **Compute** | ECS Fargate + ALB | Cloud Run | Azure Container Apps / AKS |
| **Database & Vectors** | Aurora PostgreSQL + pgvector | Cloud SQL + pgvector | Azure Database for PostgreSQL |
| **Secrets & KMS** | Secrets Manager + KMS | Secret Manager + Cloud KMS | Key Vault |

Licensed under [Apache License 2.0](LICENSE).
