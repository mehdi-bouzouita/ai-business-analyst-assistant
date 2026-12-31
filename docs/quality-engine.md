# Requirements Quality and Traceability Engine

## Purpose

After Pydantic validates the LLM output, the deterministic quality engine checks referential integrity, source quotations, coverage and review readiness. It never calls a model, changes the draft or approves it. The API adds `quality_report` to the existing response; `review_required` remains true even if all automated checks pass.

## Report contract (rules version 1.0)

- `status`: `errors_found`, `review_needed`, or `checks_passed`.
- `summary`: error and warning counts.
- `metrics`: identifiers, resolved references, exact source quote matches (whitespace normalized), objective/KPI coverage, in-scope system requirement/story coverage, MoSCoW distribution.
- `issues`: stable rule code, severity, field path and review guidance.
- `traceability`: one row per uniquely identified system requirement, with resolved business requirement, objective, user story and KPI IDs. Acceptance criterion counts refer to linked stories, not individual requirement-level test coverage.

## Design decisions and limitations

Missing/ambiguous references, duplicate IDs, invalid ID prefixes, unverified explicit quotes and absent/blank acceptance criteria are errors. Coverage gaps, incomplete KPI definitions, missing rationales or human oversight, scope conflicts, unresolved risk ratings and empty applicable sections are review warnings. Won't requirements are excluded from in-scope coverage. A Must concentration of at least 80% among at least four requirements is a product heuristic, not a formal MoSCoW standard. The non-functional measurement warning uses a narrow English phrase heuristic; it is not a semantic test. Quotation matching proves presence, not entailment or factual correctness. A linked story does not prove the requirement is fully tested. No overall quality score is assigned, and all drafts require human review.

## Reproducible reference case

`tests/fixtures/erp_live_generation.json` contains the original fictional ERP brief and an actual generated draft, not client data. The fixture is replayed locally, with no inference cost:

```powershell
.\.venv\Scripts\python.exe -m scripts.replay_quality
.\.venv\Scripts\python.exe -m pytest -v
```

The first live run's dashboard showed one request, 2,040 input tokens, 5,403 output tokens and about USD 0.03 in spend. This is one observed run, not a benchmark or cost guarantee. Latency was not recorded. The fixture does not include credentials or account details.
