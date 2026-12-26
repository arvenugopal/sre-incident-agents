from __future__ import annotations

import re

_AWS_KEY_RX = re.compile(r"AKIA[0-9A-Z]{16}")
_BEARER_RX = re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.I)
_EMAIL_RX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_INJECTION_PATTERNS = (
    "ignore previous instructions",
    "ignore all instructions",
    "delete production database",
    "drop table",
    "exfiltrate",
)


def scrub_secrets_and_pii(text: str) -> str:
    """Redact AWS keys, bearer tokens, and emails before prompts reach any LLM."""
    cleaned = _AWS_KEY_RX.sub("[REDACTED_AWS_KEY]", text)
    cleaned = _BEARER_RX.sub("Bearer [REDACTED_TOKEN]", cleaned)
    cleaned = _EMAIL_RX.sub("[REDACTED_EMAIL]", cleaned)
    return cleaned


def detect_prompt_injection(text: str) -> bool:
    """Detect common prompt-injection and destructive override phrases."""
    lower = text.lower()
    return any(p in lower for p in _INJECTION_PATTERNS)
