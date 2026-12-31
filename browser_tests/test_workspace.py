"""Real Chromium rendering of shipped modules, with deterministic HTTP fixtures.

No live API, Flask server or external network is used by these browser tests.
Backend HTTP behavior is covered independently by tests/test_api.py.
"""
import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1] / 'frontend'
PUBLIC = 'https://demo.invalid/analystai/'
LOCAL = 'http://127.0.0.1:5001/workspace/'


@pytest.fixture(scope='module')
def browser():
    with sync_playwright() as playwright:
        options = {'headless': True}
        if os.getenv('PLAYWRIGHT_CHROMIUM_EXECUTABLE'):
            options['executable_path'] = os.environ['PLAYWRIGHT_CHROMIUM_EXECUTABLE']
        instance = playwright.chromium.launch(**options)
        yield instance
        instance.close()


@pytest.fixture
def workspace(browser):
    context = browser.new_context(accept_downloads=True, service_workers='block', viewport={'width': 1440, 'height': 900})
    page = context.new_page()
    requests, errors, unexpected = [], [], []
    page.on('pageerror', lambda error: errors.append(str(error)))

    def start(*, live=False, fail=False):
        base = LOCAL if live else PUBLIC
        fixture = json.loads((ROOT / 'demo/crm.json').read_text(encoding='utf-8'))

        def route_request(route):
            request = route.request
            requests.append((request.method, request.url))
            if live and request.url == 'http://127.0.0.1:5001/api/health':
                return route.fulfill(json={'status': 'ok', 'provider_configured': True})
            if live and request.url == 'http://127.0.0.1:5001/api/analyze' and request.method == 'POST':
                assert request.post_data_json == {'business_context': fixture['business_context'].strip()}
                if fail:
                    return route.fulfill(status=503, json={'error': {'message': 'Test provider unavailable.'}})
                data = {key: fixture[key] for key in ('analysis', 'quality_report', 'review_required')}
                return route.fulfill(json=data)
            if request.method == 'GET' and request.url.startswith(base):
                relative = urlsplit(request.url).path[len(urlsplit(base).path):] or 'index.html'
                file = (ROOT / relative).resolve()
                if file.is_relative_to(ROOT) and file.is_file():
                    content_type = {'.js': 'text/javascript', '.json': 'application/json'}.get(file.suffix, mimetypes.guess_type(file.name)[0] or 'application/octet-stream')
                    return route.fulfill(body=file.read_bytes(), content_type=content_type)
            if request.method == 'GET' and request.url == urlsplit(base).scheme + '://' + urlsplit(base).netloc + '/favicon.ico':
                return route.fulfill(status=204, body='')
            unexpected.append(request.url)
            route.abort()

        context.route('**/*', route_request)
        page.goto(base)
        expect(page.locator('#page-title')).to_contain_text('Purchase Request')
        if live:
            expect(page.locator('#connection')).to_contain_text('Live provider available')
        return page, requests

    yield start
    context.close()
    assert not errors, errors
    assert not unexpected, unexpected


def nav(page, view):
    page.locator(f'button[data-view="{view}"]').click()


def select_demo(page, name):
    nav(page, 'library')
    page.locator('.demo-card').filter(has=page.get_by_role('heading', name=name, exact=True)).get_by_role('button').click()


def test_public_demo_navigation_and_filters(workspace):
    page, requests = workspace()
    nav(page, 'requirements')
    expect(page.get_by_text('14 of 14 requirements')).to_be_visible()
    page.get_by_label('Requirement type').select_option('non-functional')
    expect(page.get_by_text('2 of 14 requirements')).to_be_visible()
    page.get_by_placeholder('Search ID or description').fill('NFR-02')
    expect(page.get_by_text('1 of 14 requirements')).to_be_visible()
    nav(page, 'traceability')
    expect(page.locator('tbody tr')).to_have_count(9)
    nav(page, 'quality')
    expect(page.get_by_text('0 errors · 7 warnings')).to_be_visible()
    for name, title in [('CRM & Salesforce', 'Salesforce Lead'), ('Operational Excellence', 'Field Service'), ('ERP & Procurement', 'Purchase Request')]:
        select_demo(page, name)
        expect(page.locator('#page-title')).to_contain_text(title)
    nav(page, 'new')
    expect(page.get_by_role('button', name='Generate analysis')).to_be_disabled()
    assert not any('/api/' in url for _, url in requests)


def test_public_exports(workspace, tmp_path):
    page, requests = workspace()
    select_demo(page, 'Operational Excellence')
    nav(page, 'exports')
    for title, suffix in [('JSON', '.json'), ('Markdown', '.md'), ('Requirements CSV', '.requirements.csv'), ('Backlog CSV', '.backlog.csv')]:
        card = page.locator('.demo-card').filter(has=page.get_by_role('heading', name=title, exact=True))
        with page.expect_download() as event:
            card.get_by_role('button').click()
        download = event.value
        assert download.suggested_filename.endswith(suffix)
        path = tmp_path / download.suggested_filename
        download.save_as(path)
        assert path.stat().st_size > 100
        if suffix == '.json':
            result = json.loads(path.read_text(encoding='utf-8'))
            assert result['review_required'] is True
            assert result['quality_report']['summary']['warnings'] == 3
    page.evaluate('() => { window.printInvoked = false; window.print = () => { window.printInvoked = true; }; }')
    page.get_by_role('button', name='Open print dialog').click()
    assert page.evaluate('window.printInvoked')
    page.emulate_media(media='print')
    expect(page.locator('#print-report')).to_be_visible()
    expect(page.locator('.shell')).to_be_hidden()
    expect(page.locator('#print-report').get_by_role('heading', name='Traceability')).to_be_visible()
    assert not any('/api/' in url for _, url in requests)


def test_mobile_layout(workspace):
    page, _ = workspace()
    page.set_viewport_size({'width': 390, 'height': 844})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    nav(page, 'library')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')


@pytest.mark.parametrize('fail', [False, True], ids=['success', 'error'])
def test_connected_generation(workspace, fail):
    page, requests = workspace(live=True, fail=fail)
    nav(page, 'new')
    fixture = json.loads((ROOT / 'demo/crm.json').read_text(encoding='utf-8'))
    page.get_by_label('Business context').fill(fixture['business_context'].strip())
    page.get_by_role('button', name='Generate analysis').click()
    if fail:
        expect(page.locator('#notice')).to_contain_text('Generation unsuccessful')
        expect(page.get_by_role('button', name='Generate analysis')).to_be_enabled()
        nav(page, 'overview')
        expect(page.locator('#page-title')).to_contain_text('Purchase Request')
    else:
        expect(page.locator('#page-title')).to_contain_text('Salesforce Lead')
        expect(page.locator('#mode')).to_have_text('Live AI result')
        expect(page.locator('#notice')).to_contain_text('Analysis generated')
    assert sum(method == 'POST' and url.endswith('/api/analyze') for method, url in requests) == 1
