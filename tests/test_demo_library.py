"""All public examples are schema-valid and reproducible without an API key."""
import json
from pathlib import Path

import pytest
from app.schemas.business_analysis import BusinessAnalysis
from app.services.quality_service import evaluate_quality

ROOT = Path(__file__).resolve().parents[1] / 'frontend' / 'demo'

@pytest.mark.parametrize('name,provenance', [('erp','recorded_ai'),('crm','recorded_ai'),('operations','authored_example')])
def test_demo_report_is_reproducible(name, provenance):
    data = json.loads((ROOT / f'{name}.json').read_text(encoding='utf-8'))
    assert data['demo_metadata']['provenance'] == provenance
    assert data['review_required'] is True
    assert data['quality_report'] == evaluate_quality(BusinessAnalysis.model_validate(data['analysis']), data['business_context'])
    assert data['quality_report']['summary']['errors'] == 0
