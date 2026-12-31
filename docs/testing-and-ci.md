# Testing and continuous integration

The CI workflow runs on pushes to `main`, pull requests and manual dispatches. It grants the workflow read-only repository contents access and does not require an OpenAI secret. GitHub Actions usage is subject to account quotas, especially for private repositories. Publication is a separate milestone.

## Local verification

From the repository root on Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m ruff check app tests browser_tests scripts
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing --cov-report=xml
node --test tests/test_exports.mjs
.\.venv\Scripts\python.exe -m pytest browser_tests -v
.\.venv\Scripts\python.exe -m scripts.check_secrets
.\.venv\Scripts\python.exe -m pip_audit -r requirements.txt
```

The standard Python suite has 75 cases and uses Flask's test client and injected or mocked providers. The JavaScript suite has five export tests. The five Chromium cases load the actual static HTML, CSS and JavaScript modules via Playwright route interception and mock the API; no Flask server or paid inference is required. The connected success test replays the CRM fixture, and the failure test verifies preservation of the previous draft. The public-mode tests assert that there are no API requests. These are browser regression tests with simulated HTTP, not live OpenAI end-to-end tests. Real ERP and CRM calls were performed manually during development.

Coverage reports branch and statement execution for `app/`, not the quality of every assertion or correctness of AI output. The Windows baseline was 95.9%; the CI workflow now enforces a 90% combined statement/branch coverage threshold. Ruff initially gates syntax and selected correctness rules, not formatting. The dependency audit checks known advisories in resolved runtime packages; it needs network access to package and advisory services. Do not ignore a finding without investigating it. The preflight checks common credential patterns in tracked text files only; it does not prove the absence of secrets or inspect Git history. The final release requires a separate history audit.

The `quality`, `dependency-audit` and `container-smoke` jobs must all pass before release. Ubuntu 24.04 is selected explicitly for Playwright compatibility. The container job builds the runtime image and verifies the real loopback HTTP server without AI credentials. The coverage XML is available as a short-lived workflow artifact. A passing CI badge indicates the latest workflow result, not security certification or AI accuracy. The workflow references official action major tags; immutable SHA pinning and a full dependency lock remain release-hardening opportunities.
