# Case Study: Autonomous Multi-Agent SRE & Incident Co-Pilot (`sre-incident-agents`)

## 1. Problem Statement
On-call engineering teams lose 20–45 minutes per production incident jumping between CloudWatch/Prometheus logs, Kubernetes pod events, and recent GitHub deployments. At the same time, enterprises cannot let unguarded LLM scripts run arbitrary mutations in production due to prompt-injection, secret-leakage, and outage risks.

---

## 2. Solution & Architecture
I built **`sre-incident-agents`** using **LangGraph** as the stateful multi-agent orchestrator, **MCP** for standardized tool access (`observability`, `kubernetes`, `github`, `runbooks`), **OPA** for deterministic policy gating, and **FastAPI** for real-time control and auditability.

- **Parallel Investigation:** `logs-agent` and `deploy-agent` run concurrently to correlate 5xx/OOMKill spikes with recent PRs.
- **Defense-in-Depth Guardrails:**
  1. Pre-LLM secret/PII scrubber (`safety/privacy.py`) strips AWS keys, Bearer tokens, and emails.
  2. Prompt-injection detector blocks destructive overrides before execution.
  3. OPA policy gate (`safety/opa.py`) auto-allows read-only tools and gates mutating tools (`rollback_deploy`, `restart_pod`) behind human approval (or configurable auto-remediation).
  4. `BudgetTracker`, `KillSwitchRegistry`, and a **SHA-256 hash-chained audit log** (`safety/audit_log.py`) enforce cost limits and tamper-evident traceability.

---

## 3. Outcomes (Offline Reference Benchmark)
- **Automated Triage:** End-to-end investigation, root-cause diagnosis, OPA gating, and postmortem generation verified in `<1.5s` in offline CI (`8/8` pytest tests, `4/4` eval cases passing).
- **Zero Secret Leakage & 100% Injection Block:** Verified by automated security tests.
- **Audit Integrity:** `verify_chain()` detects any single-field modification in the SHA-256 audit log.

---

## 4. Skills Needed to Implement & Operate This
1. **Python & Async APIs:** Python 3.12, FastAPI, Pydantic v2, `pytest`, `ruff`, `mypy`.
2. **Agentic Orchestration:** LangGraph (`StateGraph`, parallel branches, human interrupts) and MCP tool contracts.
3. **AI Security & Governance:** OPA policy-as-code, prompt-injection defense, PII/secret redaction, eval gates, and cryptographic audit logging.
4. **Cloud & DevOps (AWS):** Amazon Bedrock + Guardrails, ECS Fargate, S3, KMS, Secrets Manager, Terraform, Docker, and GitHub Actions CI/CD.

---

## 5. Residual Risks & Production Hardening
- Replace mock MCP adapters in `mcp/servers.py` with live Kubernetes, CloudWatch/Prometheus, and GitHub API clients.
- Back `IncidentRun` and `HashChainedAuditLog` with PostgreSQL and add OIDC/SSO authentication on `/api/v1/*`.
