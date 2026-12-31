# Frontend workspace

The same dependency-free HTML/CSS/JavaScript client is served by Flask at `/workspace/` and can be deployed as a static directory. The public demo starts with a recorded AI generation for a fictional ERP scenario. Its quality report is computed by the Python quality engine before publication, not fabricated in JavaScript. No credentials or external assets are required.

## Running locally

- Connected or demo-only Flask mode: `python -m flask --app app:create_app run --host 127.0.0.1 --port 5001`, then open `http://127.0.0.1:5001/`.
- Static demo: `python -m http.server 8000 --bind 127.0.0.1 --directory frontend`, then open `http://127.0.0.1:8000/`. Do not open `index.html` directly from the filesystem.

The client probes `/api/health` only on a loopback host under the Flask `/workspace/` path. Live generation is enabled only if the provider is configured. All requests are same-origin; the client never holds the API key. The public GitHub Pages deployment will not probe the backend. No browser persistence or automatic retry is implemented. A failed generation preserves the previous result. The interface renders model output with text nodes rather than HTML. Do not expose the development server publicly; authentication, quotas and deployment hardening are outside the local MVP.

## Sections

Overview (including original context, scope, stakeholders, assumptions and questions), filterable requirements, user stories and acceptance criteria, risks and KPIs, automation, traceability, quality findings and a custom generation form. A recorded result is clearly labeled separately from a live result. A configured provider is not proof of valid API credentials.

## Known limitations

Three fictional scenarios and five export options are available; see [demo and exports](demo-and-exports.md). No editing, persistent storage, public live inference or authentication. Quality rules check observable structural properties, not semantic correctness; all results require stakeholder review. The client is coupled to the current API response contract. A future non-loopback connected deployment needs explicit environment configuration and security review.

## Manual browser checks

1. Start the static server. Verify the ERP example loads and shows 14 requirements, 5 stories, 0 errors and 7 warnings. Check each navigation section.
2. Filter requirements by non-functional (2 rows), then search for NFR-02 (1 row). Reset filters.
3. Verify the traceability table contains nine rows and the quality report contains seven findings. Confirm new analysis is disabled in demo-only mode.
4. Start Flask and verify the same UI loads. If a provider is configured, confirm the form is enabled. Use only approved fictional context for a live request (paid); verify result origin and errors. Do not repeat paid calls unnecessarily.
5. Resize to a mobile viewport and ensure all navigation remains reachable; wide tables scroll inside their panel.
