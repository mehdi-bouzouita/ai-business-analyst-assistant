"""Explicit opt-in to the paid provider; environment overrides local .env."""
import os
from pathlib import Path

from dotenv import dotenv_values

from app.providers.base import AnalysisProvider
from app.providers.openai_provider import DEFAULT_MODEL, OpenAIProvider


def provider_from_environment() -> AnalysisProvider | None:
    env_path = Path(__file__).resolve().parents[2] / ".env"
    settings = {**dotenv_values(env_path, interpolate=False), **os.environ}
    if (settings.get("ANALYSTAI_PROVIDER") or "").strip().lower() != "openai":
        return None
    key = (settings.get("OPENAI_API_KEY") or "").strip()
    if not key or key == "replace_me":
        return None
    model = (settings.get("OPENAI_MODEL") or DEFAULT_MODEL).strip() or DEFAULT_MODEL
    from openai import OpenAI
    client = OpenAI(api_key=key, base_url="https://api.openai.com/v1",
                    timeout=120.0, max_retries=0)
    return OpenAIProvider(client, model)
