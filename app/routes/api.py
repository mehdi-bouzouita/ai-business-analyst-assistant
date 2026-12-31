"""HTTP endpoints; no direct LLM or persistence logic."""
from flask import Blueprint, current_app, jsonify, request
from pydantic import ValidationError
from app.providers.base import ProviderFailure, ProviderUnavailable
from app.schemas.analysis_request import AnalysisRequest
from app.schemas.business_analysis import BusinessAnalysis
from app.services.quality_service import evaluate_quality

api = Blueprint("api", __name__, url_prefix="/api")


def error(code: str, message: str, status: int):
    return jsonify(error={"code": code, "message": message}), status


@api.get("/health")
def health():
    service = current_app.extensions["analysis_service"]
    return jsonify(status="ok", provider_configured=service.provider is not None)


@api.get("/schema")
def schema():
    return jsonify(BusinessAnalysis.model_json_schema())


@api.post("/analyze")
def analyze():
    if not request.is_json:
        return error("unsupported_media_type", "Send application/json.", 415)
    try:
        # Malformed JSON is handled by the application HTTP error handler.
        payload = AnalysisRequest.model_validate(request.get_json())
    except ValidationError:
        return error("invalid_input", "Provide only business_context (20–12000 characters).", 400)

    service = current_app.extensions["analysis_service"]
    try:
        draft = service.analyze(payload.business_context)
    except ProviderUnavailable:
        return error("provider_unavailable", "No analysis provider is configured or available.", 503)
    except ProviderFailure as exc:
        failures = {
            "analysis_refused": (422, "The provider declined this analysis."),
            "analysis_incomplete": (502, "The provider returned an incomplete analysis."),
            "invalid_provider_output": (502, "The provider returned an invalid analysis."),
            "provider_timeout": (504, "The analysis provider timed out."),
            "provider_unavailable": (503, "The analysis provider is unavailable."),
            "provider_authentication_failed": (503, "Check the server API credentials and permissions."),
            "provider_rate_limited": (503, "Check API quota, billing or rate limits."),
        }
        status, message = failures.get(exc.code, (502, "The analysis provider failed."))
        code = exc.code if exc.code in failures else "provider_error"
        return error(code, message, status)
    except ValidationError:
        return error("invalid_provider_output", "The provider returned an invalid analysis.", 502)

    return jsonify(analysis=draft.model_dump(mode="json"), review_required=True,
                   quality_report=evaluate_quality(draft, payload.business_context))
