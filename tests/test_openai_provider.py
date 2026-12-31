"""Offline response and adapter tests; never call an external API."""
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from app.providers.base import ProviderFailure
from app.providers.openai_provider import OpenAIProvider, parse_response
from app.schemas.business_analysis import BusinessAnalysis


def example():
    return BusinessAnalysis(
        title="Synthetic", executive_summary="Test draft", problem_statement="Manual approvals",
        in_scope=[], out_of_scope=[], objectives=[], stakeholders=[], business_requirements=[],
        system_requirements=[], user_stories=[], risks=[], constraints=[], assumptions=[],
        open_questions=[], kpis=[], automation_opportunities=[],
    )


def response(status="completed", text=None, output=None):
    return NS(status=status, output_text=example().model_dump_json() if text is None else text,
              output=[] if output is None else output)


def test_parse_valid_response():
    assert parse_response(response()) == example()


@pytest.mark.parametrize("value,code", [
    (response(status="incomplete", text="{"), "analysis_incomplete"),
    (response(status="failed"), "provider_error"),
    (response(text="not JSON"), "invalid_provider_output"),
    (response(text='{"title":"missing fields"}'), "invalid_provider_output"),
    (response(output=[NS(type="message", content=[NS(type="refusal")])]), "analysis_refused"),
])
def test_reject_bad_response(value, code):
    with pytest.raises(ProviderFailure) as error:
        parse_response(value)
    assert error.value.code == code


def test_adapter_request_contract():
    client = Mock()
    client.responses.create.return_value = response()
    context = "A fictional business context for testing."
    assert OpenAIProvider(client, "test-model").generate(context) == example()
    client.responses.create.assert_called_once()
    kwargs = client.responses.create.call_args.kwargs
    assert kwargs["model"] == "test-model"
    assert kwargs["input"] == [{"role": "user", "content": context}]
    assert kwargs["instructions"]
    assert kwargs["store"] is False
    assert kwargs["max_output_tokens"] == 8000
    assert kwargs["text"]["format"]["strict"] is True
    assert kwargs["text"]["format"]["schema"] == BusinessAnalysis.model_json_schema()


def test_adapter_timeout():
    import httpx
    from openai import APITimeoutError
    client = Mock()
    client.responses.create.side_effect = APITimeoutError(request=httpx.Request("POST", "https://api.openai.com/v1/responses"))
    with pytest.raises(ProviderFailure) as error:
        OpenAIProvider(client).generate("Synthetic context")
    assert error.value.code == "provider_timeout"


@pytest.mark.parametrize("status,code", [(401, "provider_authentication_failed"),
    (429, "provider_rate_limited"), (500, "provider_error")])
def test_adapter_status_error(status, code):
    import httpx
    from openai import APIStatusError
    client = Mock()
    request = httpx.Request("POST", "https://api.openai.com/v1/responses")
    client.responses.create.side_effect = APIStatusError("sensitive upstream message",
        response=httpx.Response(status, request=request), body=None)
    with pytest.raises(ProviderFailure) as error:
        OpenAIProvider(client).generate("Synthetic context")
    assert str(error.value) == code
