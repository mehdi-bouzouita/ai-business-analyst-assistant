"""Static workspace delivery and offline demo consistency."""
import json
from pathlib import Path

from app import create_app
from app.schemas.business_analysis import BusinessAnalysis
from app.services.quality_service import evaluate_quality

ROOT = Path(__file__).resolve().parents[1]


def test_workspace_redirect_and_page():
    client = create_app({'TESTING': True}).test_client()
    response = client.get('/')
    assert response.status_code == 302
    assert response.location == '/workspace/'
    page = client.get('/workspace/')
    assert page.status_code == 200
    assert b'AnalystAI' in page.data


def test_workspace_assets():
    client = create_app({'TESTING': True}).test_client()
    for path in ('css/workspace.css', 'js/workspace.js', 'demo/erp.json'):
        assert client.get('/workspace/' + path).status_code == 200
    assert client.get('/workspace/../.env').status_code == 404


def test_demo_is_reproducible():
    data = json.loads((ROOT / 'frontend/demo/erp.json').read_text(encoding='utf-8'))
    original = json.loads((ROOT / 'tests/fixtures/erp_live_generation.json').read_text(encoding='utf-8'))
    assert data['analysis'] == original['analysis']
    assert data['business_context'] == original['business_context']
    assert data['review_required'] is True
    assert data['quality_report'] == evaluate_quality(BusinessAnalysis.model_validate(data['analysis']), data['business_context'])
