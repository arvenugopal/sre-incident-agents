from __future__ import annotations

from typing import Any

from gateway.bedrock_client import BedrockConverseGateway


class _FakeBedrockClient:
    def __init__(self) -> None:
        self.last_kwargs: dict[str, Any] = {}

    def converse(self, **kwargs: Any) -> dict[str, Any]:
        self.last_kwargs = kwargs
        return {
            "output": {
                "message": {
                    "content": [{"text": "Root cause: OOMKill on v2.4.1; rollback to v2.4.0."}]
                }
            }
        }


def test_bedrock_gateway_mock_and_converse_mode() -> None:
    mock_gw = BedrockConverseGateway(provider="mock", model_id="amazon.nova-lite-v1:0")
    mock_out = mock_gw.analyze_incident(
        service="payments-api",
        sanitized_message="502 spike",
        logs=["ERROR OOM"],
    )
    assert "amazon.nova-lite-v1:0" in mock_out

    fake = _FakeBedrockClient()
    live_gw = BedrockConverseGateway(
        provider="bedrock",
        model_id="amazon.nova-lite-v1:0",
        region="us-east-1",
        guardrail_id="gr-123",
    )
    live_out = live_gw.analyze_incident(
        service="payments-api",
        sanitized_message="502 spike",
        logs=["ERROR OOM"],
        client=fake,
    )
    assert "OOMKill" in live_out
    assert fake.last_kwargs["modelId"] == "amazon.nova-lite-v1:0"
    assert fake.last_kwargs["guardrailConfig"]["guardrailIdentifier"] == "gr-123"
