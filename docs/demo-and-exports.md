# Demo library and deliverable exports

The same static workspace supports three fictional scenarios. ERP and CRM preserve actual recorded AI-generated drafts; Operational Excellence is an authored example, not an API response. All three use the same Pydantic schema and deterministic quality engine. The CRM fixture preserves the submitted context, including the original space before the comma after CRM. Quality reports are recomputed in tests. Selecting a scenario does not call the API. Demo files are fetched using relative paths, suitable for static project hosting. Live generation still requires a configured local backend.

Exports are client-side and work in both modes. JSON retains the entire envelope and adds provenance metadata. Markdown and the printable report include all draft sections, quality findings, traceability and original context. CSV exports provide requirements and backlog separately, with UTF-8 BOM, quoted cells, and formula-prefix neutralization. CSV is intended for review, not automatic ingestion as executable instructions. Text is rendered through DOM text nodes; Markdown escapes raw markup and formatting characters and normalizes whitespace. These precautions are not a guarantee against all downstream consumer behavior.

The PDF option uses the browser print dialog (select Save as PDF); it does not generate a binary PDF directly. Print styles omit navigation and show a dedicated report. Original context may contain sensitive information; review before sharing. There is no persistent history, and changing examples replaces the current workspace. All outputs remain drafts requiring human review. No new runtime dependencies.

## Tests

- `python -m pytest -v` validates fixtures and existing API behavior.
- `node --test tests/test_exports.mjs` (Node.js 22+) validates export transformations. Node is only needed for these tests, not for running the frontend.
