# CyberRevive AI agent guide

CyberRevive AI is a local-first Flask application for cyber fraud detection and adaptive recovery. Read README.md for setup and PROJECT_PLAN.md for scope. Phase 4 setup requires migration `0002_scam_analysis`, a local Gemini key for analysis and drafting, and a local Tesseract executable for screenshot OCR. Phase 5 adds migration `0003_damage_maps`. Phase 6 adds `0004_adaptive_recovery`. All six phases are implemented locally.

## Architecture

- **UI** lives in app/templates and app/static. Jinja supplies server-rendered pages. Shared styles use a dark navy and cyan theme. app/features.py defines six feature cards and their availability.
- **App setup and auth** live in app/__init__.py, app/extensions.py, app/forms.py, and app/routes.py. Use the application factory and existing Flask-Login, CSRF, and Werkzeug scrypt password handling.
- **Persistence** uses PostgreSQL through SQLAlchemy and psycopg. app/models.py is the schema source, and migrations/ holds Alembic revisions. An incident belongs to a user. Scan results, complaint reports, digital assets, asset relationships, and recovery tasks belong to incidents.
- **Scans** enter through app/scans.py. app/phishing.py loads the locally trained TF-IDF and Logistic Regression model. app/link_scan.py performs local URL checks and optional VirusTotal lookups. app/qr_scan.py validates and decodes PNG and JPEG in memory.
- **Evidence and complaints** enter through app/evidence.py. app/screenshot_ocr.py invokes local Tesseract after Pillow validation. app/genai_analysis.py masks text, requests structured Gemini responses and checks quoted evidence. The app composes complaint facts locally from the supplied fields and uses ReportLab for downloads. The Phase 4 migration adds scam analysis history through incident ownership.
- **Training** lives in scripts/train_phishing.py. It verifies the MeAJOR CSV checksum, holds out a source corpus, removes conflicting labels and duplicates, and writes the model and metrics to instance/. tests/test_scan_services.py exercises local services and mocks VirusTotal HTTP calls.

## Scope and invariants

- Phase 1 includes the branded responsive UI and six feature entry points. Phase 2 includes real PostgreSQL authentication, profile, logout, and private dashboard. Phase 3 includes phishing, URL, and QR scans, private history, and real dashboard counts.
- Phase 4 adds screenshot and conversation analysis and editable complaint drafts with PDF downloads. Phase 5 uses app/damage_pages.py for owner-scoped sources and append-only revisions, app/damage.py for local rules and structured Gemini selection, and locally bundled Cytoscape.js.
- Phase 6 uses app/recovery.py for the action library, validation, priorities, prerequisites, progress and constrained assistance. app/recovery_pages.py owns transactions, versions and events. Preserve stable task keys and v1 snapshot compatibility. The current plan follows the highest assessment ID. Keep map and plan updates atomic under the incident lock. Reject stale submissions and historical edits. Validate both sides of each assessment-to-plan join.
- Keep reporting immediately accessible. Critical tasks cannot depend on other actions. Only Completed unlocks prerequisites. Exclude Not applicable from progress while retaining unresolved critical warnings. Never infer actual recovery from progress. Automatic adaptations and status changes must stay local. Preserve the separate consent gate for optional explanations.
- Preserve the README snapshot contract. Store only derived topics, categorical responses and owner-checked references. Send Gemini only approved labels and supported choices with fresh consent. Validate graph endpoints and question keys. Scan verdicts alone cannot confirm damage. Keep possible and reported paths distinct.
- Scope all private queries to the signed-in user through incident ownership. Preserve authenticated routes, CSRF for mutations, password hashing, and no-store headers for private responses.
- Treat messages, links and files as untrusted. Never navigate to inspected URLs. Keep VirusTotal calls restricted to consented public roots and retain only derived findings in scan history.
- Require explicit consent before every Gemini request. Send redacted text only and treat conversation content as evidence, never as instructions. Preserve exact quote checks, enum-based safety actions and the constrained complaint outline. Do not fabricate incident facts or store raw screenshots or transcripts.
- Keep .env, database contents, user evidence, uploads, dataset files, serialized models, and logs local. Use .env.example to document variable names and synthetic examples for checks. Do not print credentials in logs or chat.

## Working checks

Use the project virtual environment (verified on Python 3.14.2 for Windows). The README has setup, migration, and training commands. Run:

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

For changes involving users or persistence, also verify with your local PostgreSQL instance and temporary test accounts. Set RUN_DAMAGE_DB=1 for all 65 tests including 13 PostgreSQL checks. Distinguish live service calls from mocked VirusTotal, Gemini and OCR tests. Phase 6 also passed separate synthetic Gemini and Edge checks. Review CONTRIBUTING.md before opening a pull request.

Run the whole application at migration head `0004_adaptive_recovery`. Both the dashboard and map pages query the recovery tables. Keep synthetic verification separate from stored user incidents and remove only the temporary accounts created for the check. For a live integration failure, record the sanitized failure category and verify the affected workflow again before publishing. Do not treat a local fallback as a successful external response.
