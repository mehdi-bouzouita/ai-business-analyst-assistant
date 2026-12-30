"""HTTP endpoints; no direct LLM or persistence logic."""
from flask import Blueprint, current_app, jsonify, request
from pydantic import ValidationError
from app.providers.base import ProviderUnavailable
from app.schemas.analysis_request import AnalysisRequest
from app.schemas.business_analysis import BusinessAnalysis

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
    except ValidationError:
        return error("invalid_provider_output", "The provider returned an invalid analysis.", 502)

    return jsonify(analysis=draft.model_dump(mode="json"), review_required=True)
