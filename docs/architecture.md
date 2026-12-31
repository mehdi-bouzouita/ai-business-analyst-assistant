# Architecture and design decisions

## Context

AnalystAI is a local, single-user business analysis workspace and a static portfolio demonstration. It creates reviewable analysis drafts, not approved specifications or executable business actions. It has no integration to an operational ERP or CRM.

```mermaid
flowchart TD
    U[Consultant] --> UI[HTML / CSS / JavaScript workspace]
    UI -->|Public demo| F[Versioned fictional JSON fixtures]
    UI -->|Local connected mode| API[Flask REST API]
    API --> S[Analysis service]
    S --> P[Provider interface]
    P --> O[OpenAI Responses API]
    O --> S
    S --> V[Pydantic schema validation]
    V --> Q[Deterministic quality engine]
    Q --> API
    API --> UI
    F --> UI
    UI --> E[Client-side exports]
```

## Decisions

| Decision | Rationale | Trade-off |
| --- | --- | --- |
| Flask application factory, blueprints and injected provider | Separates HTTP, model, orchestration and provider; simplifies offline testing | API contract is maintained explicitly |
| Pydantic and strict structured outputs | Typed deliverables, predictable rendering and export | Schema compliance does not establish factual correctness |
| Deterministic Python quality rules | Repeatable structural checks with no extra inference cost | Semantic entailment and stakeholder approval remain human tasks |
| Single static frontend for two modes | Public demonstration works without backend or API key | Connected generation is intentionally limited to a loopback workspace |
| No database or user accounts | Small scope, no persistent server-side analysis history | No history, collaboration, or multi-user authorization |
| Browser-generated exports | Works in static demo and local mode | PDF uses browser printing; downstream consumers require review |
| Linux container with Gunicorn | Portable runtime and non-root process | Local-only deployment; no production SLA or public authorization |

## API contract

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Process availability and provider configuration |
| GET | `/api/schema` | JSON schema of `BusinessAnalysis` |
| POST | `/api/analyze` | Validate input, generate draft, validate structure, calculate quality report |

`POST /api/analyze` accepts JSON containing `business_context` (20–12,000 characters). It returns `analysis`, `review_required: true` and `quality_report`. Error responses carry stable codes. Requests are limited in size; provider timeout and output budget are finite and automatic provider retries are disabled. No secrets are returned to the browser. Public demo files use the same draft and report contract and add scenario metadata.

## Traceability

Objectives connect to business requirements, then system requirements, stories and story-level acceptance criteria. KPIs connect to objectives. The engine resolves these relationships, checks identifiers and references, compares explicit quotes to normalized original text, and raises warnings for incomplete coverage and other heuristics. A story can cover multiple requirements; its criteria count may therefore appear in multiple rows. See [quality engine](quality-engine.md).

## Data and trust boundaries

Connected input is sent to the configured external model provider. The frontend renders AI content as text; exports preserve draft status. A matching quotation is not proof of interpretation. `store=False` is sent to the Responses API; provider-side retention policies still apply. No real client data, browser API credentials, persistent backend history or external business actions are part of the project. Public demos use fictional data only. Local connected access assumes a trusted single user and trusted machine.
