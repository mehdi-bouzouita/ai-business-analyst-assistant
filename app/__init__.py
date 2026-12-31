"""AnalystAI application factory."""
from pathlib import Path
from flask import Flask, redirect, url_for
from werkzeug.exceptions import HTTPException
from app.providers.base import AnalysisProvider
from app.routes.api import api
from app.services.analysis_service import AnalysisService


def create_app(config: dict | None = None, *, provider: AnalysisProvider | None = None) -> Flask:
    frontend = Path(__file__).resolve().parents[1] / "frontend"
    app = Flask(__name__, static_folder=str(frontend), static_url_path="/workspace")
    app.config.from_mapping(MAX_CONTENT_LENGTH=128 * 1024)
    if config is not None:
        app.config.update(config)
    if provider is None and not app.testing:
        from app.providers.configuration import provider_from_environment
        provider = provider_from_environment()
    app.extensions["analysis_service"] = AnalysisService(provider)
    app.register_blueprint(api)

    @app.get("/")
    def home():
        return redirect(url_for("workspace"))

    @app.get("/workspace/")
    def workspace():
        return app.send_static_file("index.html")

    @app.errorhandler(HTTPException)
    def handle_http_error(exc):
        messages = {
            400: ("bad_request", "Malformed request."),
            404: ("not_found", "Endpoint not found."),
            405: ("method_not_allowed", "Method not allowed."),
            413: ("payload_too_large", "Request body exceeds the size limit."),
            415: ("unsupported_media_type", "Send application/json."),
            500: ("internal_error", "An unexpected server error occurred."),
        }
        code, message = messages.get(exc.code, ("http_error", "Request failed."))
        response = exc.get_response()  # Preserve headers such as Allow on 405.
        response.set_data(app.json.dumps({"error": {"code": code, "message": message}}))
        response.content_type = "application/json"
        return response

    return app
