"""OpenAI Responses adapter; no HTTP framework or persistence dependencies."""
from typing import Any

from pydantic import ValidationError

from app.prompts.business_analysis import SYSTEM_PROMPT
from app.providers.base import ProviderFailure
from app.schemas.business_analysis import BusinessAnalysis

DEFAULT_MODEL = "gpt-6.1-terra"
MAX_OUTPUT_TOKENS = 8000


def parse_response(response: Any) -> BusinessAnalysis:
    """Reject refusals and incomplete responses before parsing JSON."""
    for item in response.output or []:
        if item.type == "message":
            if any(part.type == "refusal" for part in item.content):
                raise ProviderFailure("analysis_refused")
    if response.status == "incomplete":
        raise ProviderFailure("analysis_incomplete")
    if response.status != "completed":
        raise ProviderFailure("provider_error")
    try:
        return BusinessAnalysis.model_validate_json(response.output_text or "")
    except ValidationError:
        raise ProviderFailure("invalid_provider_output") from None


class OpenAIProvider:
    def __init__(self, client: Any, model: str = DEFAULT_MODEL):
        self.client = client
        self.model = model

    def generate(self, business_context: str) -> BusinessAnalysis:
        # Import here so the offline response parser is usable independently.
        from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAIError

        try:
            response = self.client.responses.create(
                model=self.model,
                instructions=SYSTEM_PROMPT,
                input=[{"role": "user", "content": business_context}],
                text={"format": {"type": "json_schema", "name": "business_analysis",
                                 "strict": True, "schema": BusinessAnalysis.model_json_schema()}},
                max_output_tokens=MAX_OUTPUT_TOKENS,
                store=False,
            )
        except APITimeoutError:
            raise ProviderFailure("provider_timeout") from None
        except APIConnectionError:
            raise ProviderFailure("provider_unavailable") from None
        except APIStatusError as exc:
            if exc.status_code in (401, 403):
                code = "provider_authentication_failed"
            elif exc.status_code == 429:
                code = "provider_rate_limited"
            else:
                code = "provider_error"
            raise ProviderFailure(code) from None
        except OpenAIError:
            raise ProviderFailure("provider_error") from None
        return parse_response(response)
