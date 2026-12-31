"""Replay the fictional ERP analysis without API calls: python -m scripts.replay_quality."""
import json
from pathlib import Path

from app.schemas.business_analysis import BusinessAnalysis
from app.services.quality_service import evaluate_quality


def main():
    path = Path(__file__).resolve().parents[1] / 'tests' / 'fixtures' / 'erp_live_generation.json'
    fixture = json.loads(path.read_text(encoding='utf-8'))
    draft = BusinessAnalysis.model_validate(fixture['analysis'])
    print(json.dumps(evaluate_quality(draft, fixture['business_context']), indent=2))


if __name__ == '__main__':
    main()
