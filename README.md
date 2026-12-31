# AnalystAI — AI Business Analyst Assistant

**From business needs to structured, traceable analysis deliverables.**

[![CI](https://github.com/mehdi-bouzouita/ai-business-analyst-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/mehdi-bouzouita/ai-business-analyst-assistant/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.13-3776AB)
![Flask](https://img.shields.io/badge/Flask-REST%20API-172B4D)
![OpenAI](https://img.shields.io/badge/OpenAI-Structured%20Outputs-172B4D)

AnalystAI is an independent portfolio project that turns a natural-language business need into a structured business analysis workspace. It combines real LLM generation with deterministic validation, requirements traceability and human review. It is intended to demonstrate business analysis, IT consulting, software engineering and responsible AI design—not to replace a qualified analyst.


[![Launch AnalystAI](https://img.shields.io/badge/Launch_AnalystAI-Live_Demo-3459B7?style=for-the-badge&logo=github&logoColor=white)](https://mehdi-bouzouita.github.io/ai-business-analyst-assistant/)

**Try the interactive public demo — no account, installation or API key required.**

Explore three fictional business scenarios, structured requirements,
user stories, quality reports, traceability matrices and deliverable exports.

Live AI generation is available through the local Flask or Docker
installation with a configured OpenAI API key.


![AnalystAI overview, recorded ERP scenario running locally](assets/workspace.webp)

## Explore the product

The static public demo is prepared for GitHub Pages; the release link will be added when deployment is verified. For now, run the static workspace locally with the command below. No account, key or paid inference is required for the three examples or exports.

| Scenario | Focus | Provenance |
| --- | --- | --- |
| ERP & Procurement | Purchase requests, approvals, ERP integration, KPIs | Recorded AI generation |
| CRM & Salesforce | Lead routing, qualification, customer experience, AI governance | Recorded AI generation |
| Operational Excellence | Work orders, quality review, performance | Authored fictional example |

All scenarios use fictional organizations and data. The project does not connect to Salesforce, SAP or other operational systems.

## What makes it different

- **Structured analysis:** objectives, stakeholders, scope, business and system requirements, MoSCoW priorities, user stories, acceptance criteria, risks, assumptions, questions, KPIs and automation opportunities.
- **Evidence and traceability:** distinguish explicit, inferred and proposed content; resolve relationships between objectives, requirements, stories and KPIs.
- **Deterministic quality engine:** flag duplicate IDs, broken links, unverified explicit quotes, missing criteria, incomplete coverage and prioritization issues without a second LLM call.
- **Human review:** all analyses remain drafts; issues and unknown information are surfaced rather than silently corrected or hidden.
- **Deliverable exports:** complete JSON, Markdown report, requirements CSV, backlog CSV, and print / save as PDF.

![Demo library with three fictional scenarios](assets/demo-library.webp)
![Export center running locally](assets/export-center.webp)

## Architecture

```mermaid
flowchart LR
    UI[Workspace] -->|Demo| D[Static JSON]
    UI -->|Live locally| A[Flask API]
    A --> S[Analysis service]
    S --> P[OpenAI provider]
    P --> V[Pydantic validation]
    V --> Q[Quality engine]
    Q --> A
    A --> UI
    D --> UI
    UI --> E[Exports]
```

**Stack:** Python 3.13, Flask, Pydantic, OpenAI Responses API, HTML/CSS/JavaScript, Pytest, Node.js test runner, Playwright, Ruff, GitHub Actions, Docker and Gunicorn.

## Quick start

Clone the repository and change into its root directory. The following examples use Windows PowerShell and Python 3.13. Node.js 22+ is needed only for the JavaScript tests.

```powershell
git clone https://github.com/mehdi-bouzouita/ai-business-analyst-assistant.git
cd ai-business-analyst-assistant
py -3.13 -m venv .venv
```

### Static demo (no API key or runtime dependencies)

```powershell
.\.venv\Scripts\python.exe -m http.server 8000 --bind 127.0.0.1 --directory frontend
```

Open <http://127.0.0.1:8000/>. Do not open the HTML file directly; the demo loads JSON over HTTP.

### Local Flask and optional live AI

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

For live generation only, copy `.env.example` to `.env` if it does not exist, then set your own `OPENAI_API_KEY` in that ignored file. `ANALYSTAI_PROVIDER=openai` explicitly opts in; the configurable `OPENAI_MODEL` must be accessible to your API project. Without valid configuration the app remains in demo mode. API billing is separate from ChatGPT; do not use confidential inputs.

```powershell
.\.venv\Scripts\python.exe -m flask --app app:create_app run --host 127.0.0.1 --port 5001
```

Open <http://127.0.0.1:5001/>. On Linux/macOS use `python3.13 -m venv .venv` and `.venv/bin/python` instead of the Windows executable path.

### Docker (local demo by default)

```powershell
docker build --tag analystai:local .
docker run --detach --name analystai-demo --publish 127.0.0.1:5002:8000 analystai:local
```

Open <http://127.0.0.1:5002/>. See [container deployment](docs/deployment.md) for smoke checks, optional connected mode and cleanup. The image runs as a non-root user and excludes local secrets from the build context. Do not expose the connected application publicly.

## Validation evidence

Development baseline before containerization: **85 automated tests passed** (75 Python, 5 JavaScript, 5 Playwright), **95.9% combined statement/branch coverage** for the Python application on Windows, Ruff passed, and no known runtime dependency vulnerabilities were reported by pip-audit at that time. The CI workflow also passed on Ubuntu 24.04. The CI badge reflects subsequent runs; the container smoke job is a separate integration check.

| Metric | ERP | CRM | Operations |
| --- | ---: | ---: | ---: |
| Business and system requirements | 14 | 14 | 10 |
| Valid references | 45/45 | 47/47 | 27/27 |
| Verified explicit quotes | 9/9 | 11/11 | 4/4 |
| Errors detected | 0 | 0 | 0 |
| Review warnings | 7 | 7 | 3 |

Two real development API generations were observed at about US$0.03 each (rounded dashboard charges); these are illustrative observations, not a cost guarantee. The authored example and static demo incur no LLM inference charges. These results are not a benchmark of general LLM accuracy or realized client outcomes.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m ruff check app tests browser_tests scripts
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing --cov-fail-under=90
node --test tests/test_exports.mjs
.\.venv\Scripts\python.exe -m pytest browser_tests -v
.\.venv\Scripts\python.exe -m pip_audit -r requirements.txt
```

No paid API calls are used by automated tests. Browser tests use the actual UI with intercepted HTTP; real OpenAI calls were tested manually. Coverage and advisory scans do not guarantee correctness or security.

## Repository map and documentation

| Path | Responsibility |
| --- | --- |
| `app/` | Flask API, schemas, prompts, provider adapter and services |
| `frontend/` | Static workspace, three fixtures, export logic |
| `tests/`, `browser_tests/` | Python, JavaScript and browser regression tests |
| `scripts/` | Quality replay, secret preflight, container smoke checks |
| `docs/` | [Architecture](docs/architecture.md), [quality rules](docs/quality-engine.md), [frontend](docs/frontend.md), [demo & exports](docs/demo-and-exports.md), [CI](docs/testing-and-ci.md), [deployment](docs/deployment.md) |
| `.github/workflows/` | Automated quality, security and container verification |

## Limitations and next steps

- Human validation is required; structural checks do not establish semantic accuracy, fairness, or stakeholder approval.
- The local application has no authentication, persistent analysis history, multi-user support, or production authorization controls. Input is transmitted to the selected external provider in connected mode; provider retention policies apply.
- Direct dependencies are pinned, but a full immutable dependency lock and digest-pinned base image are not yet provided. Secret scans are heuristic.
- Future directions: interactive requirement editing, clarification workflow, evaluation across more varied inputs, optional local LLM provider and reviewed integrations.

## Author

**Mehdi Bouzouita** — IT consulting, business analysis, digital transformation and intelligent automation.

[GitHub profile](https://github.com/mehdi-bouzouita) · [Business Transformation Case Study](https://github.com/mehdi-bouzouita/business-transformation-case-study)

Independent, AI-assisted portfolio development. Architecture, implementation, tests and examples are provided for review; no claim of client endorsement, production deployment or professional certification is made.
