"""HTTP contract tests; no network calls or API credentials."""
import pytest
from app import create_app
from app.schemas.business_analysis import BusinessAnalysis

CONTEXT = "Purchase order approvals are currently handled by email."


class FakeProvider:
    def __init__(self):
        self.received = None

    def generate(self, business_context):
        self.received = business_context
        return BusinessAnalysis(
            title="Test draft", executive_summary="Synthetic test fixture.",
            problem_statement="Manual approvals", in_scope=[], out_of_scope=[],
            objectives=[], stakeholders=[], business_requirements=[],
            system_requirements=[], user_stories=[], risks=[], constraints=[],
            assumptions=[], open_questions=[], kpis=[], automation_opportunities=[],
        )


@pytest.fixture
def client():
    return create_app({"TESTING": True}).test_client()


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok", "provider_configured": False}


def test_schema(client):
    assert client.get("/api/schema").json == BusinessAnalysis.model_json_schema()


def test_missing_provider(client):
    response = client.post("/api/analyze", json={"business_context": CONTEXT})
    assert response.status_code == 503
    assert response.json["error"]["code"] == "provider_unavailable"


@pytest.mark.parametrize("payload", [{}, {"business_context": "   "},
    {"business_context": 123}, {"business_context": "x" * 12001},
    {"business_context": CONTEXT, "extra": True}, []])
def test_invalid_input(client, payload):
    response = client.post("/api/analyze", json=payload)
    assert response.status_code == 400
    assert response.json["error"]["code"] == "invalid_input"


def test_malformed_json(client):
    response = client.post("/api/analyze", data="{", content_type="application/json")
    assert response.status_code == 400
    assert response.json["error"]["code"] == "bad_request"


def test_wrong_content_type(client):
    assert client.post("/api/analyze", data=CONTEXT).status_code == 415


def test_body_size_limit(client):
    assert client.post("/api/analyze", json={"business_context": "x" * 140000}).status_code == 413


def test_injected_provider():
    provider = FakeProvider()
    client = create_app({"TESTING": True}, provider=provider).test_client()
    response = client.post("/api/analyze", json={"business_context": f"  {CONTEXT}  "})
    assert response.status_code == 200
    assert provider.received == CONTEXT
    assert response.json["review_required"] is True
    assert BusinessAnalysis.model_validate(response.json["analysis"]).title == "Test draft"
    assert client.get("/api/health").json["provider_configured"] is True


def test_invalid_provider_output():
    class BrokenProvider:
        def generate(self, business_context):
            return {"title": "incomplete"}
    client = create_app({"TESTING": True}, provider=BrokenProvider()).test_client()
    response = client.post("/api/analyze", json={"business_context": CONTEXT})
    assert response.status_code == 502
    assert response.json["error"]["code"] == "invalid_provider_output"


def test_unknown_route(client):
    response = client.get("/api/missing")
    assert response.status_code == 404
    assert response.is_json


def test_wrong_method(client):
    response = client.get("/api/analyze")
    assert response.status_code == 405
    assert "POST" in response.headers["Allow"]
