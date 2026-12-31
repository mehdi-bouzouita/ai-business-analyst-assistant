"""Provider contract; the real LLM adapter is added separately."""
from typing import Protocol
from app.schemas.business_analysis import BusinessAnalysis


class ProviderUnavailable(Exception):
    """No usable analysis provider is configured."""


class AnalysisProvider(Protocol):
    def generate(self, business_context: str) -> BusinessAnalysis:
        """Return a structured draft or raise a provider-specific error."""
        ...


class ProviderFailure(Exception):
    """A safe, classified failure that must not expose upstream details."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)
