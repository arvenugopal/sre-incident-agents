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

## How It Helps Developers & SREs

- **Instant root-cause context:** When an alert fires, the Triage, Log & Metrics, and Deploy Correlator agents run in parallel so developers get correlated logs, error spikes, and the exact recent commit/deploy in seconds instead of digging across dashboards.
- **Safe by default:** Read-only investigation runs automatically, while any mutating action (`rollback_deploy`, `restart_pod`, `scale_replicas`) is blocked by **OPA policy** until a human approves.
- **Zero-key local development:** `LLM_PROVIDER=mock` (default) lets developers run the full LangGraph workflow, FastAPI control plane, pytest suite, and eval gate locally with no AWS account or API keys.
- **Production-ready AWS path:** Flip `LLM_PROVIDER=bedrock` to use **Amazon Bedrock Converse API** with **Bedrock Guardrails**, backed by Terraform (`infra/aws/`) with a `$25/month` AWS Budget alarm.
- **Audit & postmortems included:** Every step is recorded in a **SHA-256 hash-chained audit log**, and resolved incidents automatically generate a structured postmortem.

---

## Quick Start (Zero Cloud Keys Required)

### 1. Install & Run Tests

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest -v
```

### 2. Run Linting, Type Checks & Eval Gate

```bash
.venv/bin/ruff check .
.venv/bin/mypy core safety mcp api evals gateway
.venv/bin/python -m evals.runner --fail-on-threshold
```

### 3. Start the FastAPI Control Plane

```bash
.venv/bin/uvicorn api.main:app --reload --port 8000
```

Then open `http://localhost:8000/docs` for interactive API docs, or follow [docs/DEMO.md](docs/DEMO.md) to trigger a sample incident, approve a remediation, and verify the hash-chained audit log.

### 4. Switch to Amazon Bedrock (Optional)

```bash
export LLM_PROVIDER=bedrock
export AWS_REGION=us-east-1
export BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
export BEDROCK_GUARDRAIL_ID=<your-guardrail-id>
```

---

## Documentation

- [Demo Guide](docs/DEMO.md) — end-to-end walkthrough of incident triage, OPA approval, and audit verification
- [Test Cases](docs/TEST_CASES.md) — unit, safety, and eval scenarios
- [Case Study](docs/CASE_STUDY.md) — architecture decisions, outcomes, and required skills
- [AWS Terraform](infra/aws/main.tf) — Secrets Manager and `$25/month` AWS Budget alarm

---

## Cloud Equivalence

| Capability | AWS (Primary) | GCP Equivalent | Azure Equivalent |
|---|---|---|---|
| **LLM + Guardrails** | Amazon Bedrock + Guardrails | Vertex AI + Model Armor | Azure AI Foundry + Content Safety |
| **Compute** | ECS Fargate + ALB | Cloud Run | Azure Container Apps / AKS |
| **Database & Vectors** | Aurora PostgreSQL + pgvector | Cloud SQL + pgvector | Azure Database for PostgreSQL |
| **Secrets & KMS** | Secrets Manager + KMS | Secret Manager + Cloud KMS | Key Vault |

Licensed under [Apache License 2.0](LICENSE).
