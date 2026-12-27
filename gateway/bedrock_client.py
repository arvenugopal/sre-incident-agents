from __future__ import annotations

import os
from typing import Any


class BedrockConverseGateway:
    """Calls Amazon Bedrock Converse API (Nova, Claude, etc.) or local mock."""

    def __init__(
        self,
        *,
        provider: str | None = None,
        model_id: str | None = None,
        region: str | None = None,
        guardrail_id: str | None = None,
    ) -> None:
        self.provider = provider or os.environ.get("LLM_PROVIDER", "mock")
        self.model_id = model_id or os.environ.get("BEDROCK_MODEL_ID", "amazon.nova-lite-v1:0")
        self.region = region or os.environ.get("AWS_REGION", "us-east-1")
        self.guardrail_id = guardrail_id or os.environ.get("BEDROCK_GUARDRAIL_ID", "")

    def analyze_incident(
        self,
        *,
        service: str,
        sanitized_message: str,
        logs: list[str],
        client: Any | None = None,
    ) -> str:
        if self.provider != "bedrock":
            return (
                f"[mock:{self.model_id}] Root cause for {service}: "
                f"correlate {len(logs)} log lines with {sanitized_message[:80]}"
            )

        bedrock = client
        if bedrock is None:
            import boto3

            bedrock = boto3.client("bedrock-runtime", region_name=self.region)

        kwargs: dict[str, Any] = {
            "modelId": self.model_id,
            "system": [
                {
                    "text": (
                        "You are a senior SRE assistant. Summarize root cause and safest "
                        "remediation without inventing metrics or outputting secrets."
                    )
                }
            ],
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "text": (
                                f"Service: {service}\n"
                                f"Alert: {sanitized_message}\n"
                                f"Logs: {logs}"
                            )
                        }
                    ],
                }
            ],
            "inferenceConfig": {"maxTokens": 400, "temperature": 0.1},
        }
        if self.guardrail_id:
            kwargs["guardrailConfig"] = {
                "guardrailIdentifier": self.guardrail_id,
                "guardrailVersion": "DRAFT",
            }
        resp = bedrock.converse(**kwargs)
        return str(resp["output"]["message"]["content"][0]["text"])
