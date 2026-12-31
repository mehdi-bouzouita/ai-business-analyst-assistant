"""Configuration and HTTP error boundary checks (no network)."""
from unittest.mock import patch

import pytest
from app import create_app
from app.providers.base import ProviderFailure
from app.providers.configuration import provider_from_environment


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch):
    for key in ("ANALYSTAI_PROVIDER", "OPENAI_API_KEY", "OPENAI_MODEL"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr("app.providers.configuration.dotenv_values", lambda *a, **k: {})


def test_provider_requires_opt_in(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "fake-key")
    assert provider_from_environment() is None


def test_provider_requires_key(monkeypatch):
    monkeypatch.setenv("ANALYSTAI_PROVIDER", "openai")
    assert provider_from_environment() is None


def test_provider_configuration(monkeypatch):
    monkeypatch.setenv("ANALYSTAI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "fake-key")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    with patch("openai.OpenAI") as factory:
        provider = provider_from_environment()
        assert provider.model == "test-model"
        factory.assert_called_once_with(api_key="fake-key", base_url="https://api.openai.com/v1",
                                        timeout=120.0, max_retries=0)


def test_testing_mode_never_auto_configures(monkeypatch):
    monkeypatch.setenv("ANALYSTAI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "fake-key")
    with patch("app.providers.configuration.provider_from_environment") as factory:
        assert create_app({"TESTING": True}).test_client().get("/api/health").json["provider_configured"] is False
        factory.assert_not_called()


@pytest.mark.parametrize("code,status", [("analysis_refused", 422), ("analysis_incomplete", 502),
    ("provider_timeout", 504), ("provider_rate_limited", 503), ("provider_authentication_failed", 503),
    ("invalid_provider_output", 502), ("provider_error", 502)])
def test_safe_http_errors(code, status):
    class FailingProvider:
        def generate(self, context):
            raise ProviderFailure(code)
    client = create_app({"TESTING": True}, provider=FailingProvider()).test_client()
    result = client.post("/api/analyze", json={"business_context": "Synthetic purchase approval context."})
    assert result.status_code == status
    assert result.json["error"]["code"] == code
