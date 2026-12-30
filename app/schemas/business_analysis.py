"""Shared data contract for generated and demonstration analyses."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

Priority = Literal["Must", "Should", "Could", "Won't"]
Origin = Literal["explicit", "inferred", "proposed"]
Level = Literal["Low", "Medium", "High", "Unknown"]


class AnalysisModel(BaseModel):
    """Reject unexpected fields throughout the analysis contract."""

    model_config = ConfigDict(extra="forbid")


class Evidence(AnalysisModel):
    origin: Origin
    source_quote: str | None
    rationale: str


class Objective(AnalysisModel):
    id: str
    description: str
    evidence: Evidence


class Stakeholder(AnalysisModel):
    id: str
    role: str
    needs: list[str]
    evidence: Evidence


class BusinessRequirement(AnalysisModel):
    id: str
    description: str
    priority: Priority
    priority_rationale: str
    objective_ids: list[str]
    evidence: Evidence


class SystemRequirement(AnalysisModel):
    id: str
    category: Literal["functional", "non-functional"]
    description: str
    priority: Priority
    priority_rationale: str
    business_requirement_ids: list[str]
    evidence: Evidence


class UserStory(AnalysisModel):
    id: str
    stakeholder_id: str
    want: str
    benefit: str
    requirement_ids: list[str]
    acceptance_criteria: list[str]


class Risk(AnalysisModel):
    id: str
    description: str
    likelihood: Level
    impact: Level
    mitigation: str


class KPI(AnalysisModel):
    id: str
    name: str
    formula: str
    unit: str
    data_source: str
    frequency: str
    baseline: str | None
    proposed_target: str | None
    objective_ids: list[str]


class AutomationOpportunity(AnalysisModel):
    id: str
    description: str
    trigger: str
    proposed_action: str
    integration: str
    expected_benefit: str
    complexity: Level
    human_oversight: str
    requirement_ids: list[str]


class Constraint(AnalysisModel):
    description: str
    evidence: Evidence


class OpenQuestion(AnalysisModel):
    question: str
    rationale: str


class BusinessAnalysis(AnalysisModel):
    """One structured draft, requiring human review before adoption."""

    title: str
    executive_summary: str
    problem_statement: str
    in_scope: list[str]
    out_of_scope: list[str]
    objectives: list[Objective]
    stakeholders: list[Stakeholder]
    business_requirements: list[BusinessRequirement]
    system_requirements: list[SystemRequirement]
    user_stories: list[UserStory]
    risks: list[Risk]
    constraints: list[Constraint]
    assumptions: list[str]
    open_questions: list[OpenQuestion]
    kpis: list[KPI]
    automation_opportunities: list[AutomationOpportunity]
