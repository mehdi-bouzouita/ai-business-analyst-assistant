"""Orchestrate generation without depending on Flask or a specific LLM."""
from app.providers.base import AnalysisProvider, ProviderUnavailable
from app.schemas.business_analysis import BusinessAnalysis


class AnalysisService:
    def __init__(self, provider: AnalysisProvider | None = None):
        self.provider = provider

    def analyze(self, business_context: str) -> BusinessAnalysis:
        if self.provider is None:
            raise ProviderUnavailable()
        # Validate at the boundary, even if the provider claims a valid result.
        draft = self.provider.generate(business_context)
        if isinstance(draft, BusinessAnalysis):
            draft = draft.model_dump()
        return BusinessAnalysis.model_validate(draft)
