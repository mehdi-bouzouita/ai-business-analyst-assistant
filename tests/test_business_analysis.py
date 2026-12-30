"""Offline tests for the structural contract (not LLM accuracy)."""

import json

import pytest
from pydantic import ValidationError

from app.schemas.business_analysis import BusinessAnalysis


@pytest.fixture
def draft():
    return {
        "title": "Purchase order approval",
        "executive_summary": "A proposed analysis of purchase approvals.",
        "problem_statement": "Approval is manual.",
        "in_scope": ["Purchase approvals"],
        "out_of_scope": [],
        "objectives": [],
        "stakeholders": [],
        "business_requirements": [],
        "system_requirements": [],
        "user_stories": [],
        "risks": [],
        "constraints": [],
        "assumptions": [],
        "open_questions": [],
        "kpis": [],
        "automation_opportunities": [],
    }


def test_valid_draft_round_trip(draft):
    analysis = BusinessAnalysis.model_validate(draft)
    assert json.loads(analysis.model_dump_json()) == draft


def test_missing_required_field(draft):
    del draft["stakeholders"]
    with pytest.raises(ValidationError):
        BusinessAnalysis.model_validate(draft)


def test_unknown_field(draft):
    draft["unexpected"] = True
    with pytest.raises(ValidationError):
        BusinessAnalysis.model_validate(draft)


def test_invalid_priority(draft):
    draft["business_requirements"] = [{
        "id": "BR-01", "description": "Reduce approval delays",
        "priority": "Urgent", "priority_rationale": "Proposed",
        "objective_ids": ["BO-01"],
        "evidence": {"origin": "proposed", "source_quote": None,
                     "rationale": "Requires stakeholder review"},
    }]
    with pytest.raises(ValidationError) as error:
        BusinessAnalysis.model_validate(draft)
    assert error.value.errors()[0]["loc"] == (
        "business_requirements", 0, "priority"
    )


def test_nullable_kpi_baseline_and_target(draft):
    draft["kpis"] = [{
        "id": "KPI-01", "name": "Approval time",
        "formula": "Total elapsed time / completed approvals", "unit": "hours",
        "data_source": "Approval timestamps", "frequency": "Weekly",
        "baseline": None, "proposed_target": None, "objective_ids": ["BO-01"],
    }]
    assert BusinessAnalysis.model_validate(draft).kpis[0].baseline is None


def test_schema_objects_require_all_fields_and_forbid_extras():
    schema = BusinessAnalysis.model_json_schema()
    def inspect(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                assert node.get("additionalProperties") is False
                assert set(node["properties"]) == set(node["required"])
            for value in node.values():
                inspect(value)
        elif isinstance(node, list):
            for value in node:
                inspect(value)
    inspect(schema)
