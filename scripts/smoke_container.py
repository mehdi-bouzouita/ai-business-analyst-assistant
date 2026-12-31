"""Smoke-test the real loopback HTTP server with AI disabled; no paid inference."""
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = 'http://127.0.0.1:5002'


def get(path):
    with urlopen(BASE + path, timeout=5) as response:
        return response.read()


def main():
    for attempt in range(30):
        try:
            health = json.loads(get('/api/health'))
            break
        except (URLError, TimeoutError):
            if attempt == 29:
                raise
            time.sleep(1)
    # Never exercise the analysis endpoint if a real provider is configured.
    assert health == {'status': 'ok', 'provider_configured': False}, health
    assert b'AnalystAI' in get('/')
    for scenario in ('erp', 'crm', 'operations'):
        demo = json.loads(get(f'/workspace/demo/{scenario}.json'))
        assert demo['review_required'] is True
        assert demo['quality_report']['summary']['errors'] == 0
    schema = json.loads(get('/api/schema'))
    assert schema['title'] == 'BusinessAnalysis'
    request = Request(BASE + '/api/analyze', method='POST',
                      data=json.dumps({'business_context': 'A fictional company needs a centralized procurement workflow.'}).encode(),
                      headers={'Content-Type': 'application/json'})
    try:
        with urlopen(request, timeout=5):
            raise AssertionError('Demo-only server unexpectedly accepted generation.')
    except HTTPError as exc:
        assert exc.code == 503, exc.code
        assert json.load(exc)['error']['code'] == 'provider_unavailable'
    print('Container smoke checks passed: health, UI, three demos, schema, disabled provider.')


if __name__ == '__main__':
    main()
