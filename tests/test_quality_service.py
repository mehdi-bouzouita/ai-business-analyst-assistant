"""Regression tests using a real generation from a wholly fictional ERP brief."""
import json
from pathlib import Path

import pytest

from app.schemas.business_analysis import BusinessAnalysis
from app.services.quality_service import evaluate_quality


@pytest.fixture
def sample():
    data = json.loads((Path(__file__).parent / 'fixtures' / 'erp_live_generation.json').read_text(encoding='utf-8'))
    return BusinessAnalysis.model_validate(data['analysis']), data['business_context']


def codes(report):
    return {issue['code'] for issue in report['issues']}


def test_live_fixture(sample):
    draft, context = sample
    report = evaluate_quality(draft, context)
    assert report['status'] == 'review_needed'
    assert report['summary']['errors'] == 0
    assert report['metrics']['identifier_count'] == 38
    assert report['metrics']['references_valid'] == report['metrics']['references_total']
    assert report['metrics']['explicit_quotes_verified'] == report['metrics']['explicit_quotes_total'] == 9
    assert report['metrics']['objectives_with_kpi'] == 3
    assert report['metrics']['in_scope_system_requirements_with_story'] == 9
    assert report['metrics']['priority_distribution']['Must'] == 14
    assert codes(report) == {'objective_without_kpi', 'nfr_measurement_pending', 'risk_rating_pending', 'must_priority_concentration'}


def test_traceability(sample):
    draft, context = sample
    report = evaluate_quality(draft, context)
    row = next(r for r in report['traceability'] if r['system_requirement_id'] == 'FR-03')
    assert row['business_requirement_ids'] == ['BR-03']
    assert row['objective_ids'] == ['BO-01', 'BO-03']
    assert row['user_story_ids'] == ['US-02', 'US-03']
    assert row['acceptance_criteria_count'] == 4
    assert row['kpi_ids'] == ['KPI-01']


def test_deterministic_and_non_mutating(sample):
    draft, context = sample
    before = draft.model_dump()
    assert evaluate_quality(draft, context) == evaluate_quality(draft, context)
    assert draft.model_dump() == before


def test_duplicate_id(sample):
    draft, context = sample
    draft.objectives[1].id = draft.objectives[0].id
    report = evaluate_quality(draft, context)
    assert report['status'] == 'errors_found'
    assert {'duplicate_id', 'invalid_reference'} <= codes(report)


def test_invalid_id_prefix(sample):
    draft, context = sample
    draft.system_requirements[0].id = 'NFR-55'
    assert 'invalid_id' in codes(evaluate_quality(draft, context))


@pytest.mark.parametrize('ref', ['FR-999', 'BO-01'])
def test_missing_or_wrong_type_reference(sample, ref):
    draft, context = sample
    draft.user_stories[0].requirement_ids.append(ref)
    report = evaluate_quality(draft, context)
    assert 'invalid_reference' in codes(report)
    assert report['metrics']['references_valid'] < report['metrics']['references_total']


def test_empty_reference_list(sample):
    draft, context = sample
    draft.business_requirements[0].objective_ids = []
    assert 'missing_reference' in codes(evaluate_quality(draft, context))


def test_duplicate_reference(sample):
    draft, context = sample
    draft.user_stories[0].requirement_ids.append('FR-01')
    assert 'duplicate_reference' in codes(evaluate_quality(draft, context))


@pytest.mark.parametrize('quote', [None, ' ', 'An invented budget of $500,000'])
def test_unverified_explicit_evidence(sample, quote):
    draft, context = sample
    draft.objectives[0].evidence.source_quote = quote
    assert 'unverified_quote' in codes(evaluate_quality(draft, context))


def test_whitespace_normalization(sample):
    draft, context = sample
    report = evaluate_quality(draft, ' '.join(context.split()))
    assert report['metrics']['explicit_quotes_verified'] == 9


def test_proposed_quote(sample):
    draft, context = sample
    draft.system_requirements[0].evidence.source_quote = 'centralize purchase requests'
    assert 'unexpected_quote' in codes(evaluate_quality(draft, context))


@pytest.mark.parametrize('criteria', [[], [' ']])
def test_missing_acceptance_criteria(sample, criteria):
    draft, context = sample
    draft.user_stories[0].acceptance_criteria = criteria
    assert 'missing_acceptance_criteria' in codes(evaluate_quality(draft, context))


def test_uncovered_system_requirement(sample):
    draft, context = sample
    draft.user_stories[0].requirement_ids.remove('FR-02')
    assert 'system_requirement_without_story' in codes(evaluate_quality(draft, context))


def test_wont_excluded_from_coverage(sample):
    draft, context = sample
    draft.system_requirements[1].priority = "Won't"
    draft.user_stories[0].requirement_ids.remove('FR-02')
    report = evaluate_quality(draft, context)
    assert 'system_requirement_without_story' not in codes(report)
    assert report['metrics']['in_scope_system_requirements_total'] == 8


def test_wont_story_conflict(sample):
    draft, context = sample
    draft.system_requirements[1].priority = "Won't"
    assert 'scope_conflict' in codes(evaluate_quality(draft, context))


def test_missing_kpi_formula(sample):
    draft, context = sample
    draft.kpis[0].formula = ''
    assert 'incomplete_kpi' in codes(evaluate_quality(draft, context))


def test_no_invented_targets_required(sample):
    draft, context = sample
    assert draft.kpis[1].baseline is None
    assert 'incomplete_kpi' not in codes(evaluate_quality(draft, context))


def test_missing_human_oversight(sample):
    draft, context = sample
    draft.automation_opportunities[0].human_oversight = ''
    assert 'missing_human_oversight' in codes(evaluate_quality(draft, context))


def test_empty_analysis_flags_review(sample):
    draft, context = sample
    for key in ('objectives', 'stakeholders', 'business_requirements', 'system_requirements', 'user_stories', 'kpis', 'risks', 'automation_opportunities'):
        setattr(draft, key, [])
    report = evaluate_quality(draft, context)
    assert report['status'] == 'review_needed'
    assert 'empty_section' in codes(report)


def test_clean_report_still_not_approval(sample):
    draft, context = sample
    draft.kpis[0].objective_ids.append('BO-03')
    draft.system_requirements[-1].description = 'Display recorded events within 60 seconds (proposed).'
    for risk in draft.risks:
        risk.impact = risk.likelihood = 'Medium'
    for requirement in draft.system_requirements[:4]:
        requirement.priority = 'Should'
    report = evaluate_quality(draft, context)
    assert report['status'] == 'checks_passed'
    assert report['summary'] == {'errors': 0, 'warnings': 0}
