"""Test the additive HTTP response contract without calling OpenAI."""
import json
from pathlib import Path
from app import create_app


def test_quality_report_in_analyze_response():
    fixture = json.loads((Path(__file__).parent / 'fixtures' / 'erp_live_generation.json').read_text(encoding='utf-8'))
    class ReplayProvider:
        def generate(self, business_context):
            assert business_context == fixture['business_context']
            return fixture['analysis']
    client = create_app({'TESTING': True}, provider=ReplayProvider()).test_client()
    response = client.post('/api/analyze', json={'business_context': fixture['business_context']})
    assert response.status_code == 200
    assert response.json['analysis'] == fixture['analysis']
    assert response.json['review_required'] is True
    assert response.json['quality_report']['status'] == 'review_needed'
    assert response.json['quality_report']['summary']['errors'] == 0
