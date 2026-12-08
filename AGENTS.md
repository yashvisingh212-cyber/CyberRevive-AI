# CyberRevive AI agent guide

CyberRevive AI is a local-first Flask application for cyber fraud detection and adaptive recovery. Read README.md for setup and PROJECT_PLAN.md for scope. Phases 1–3 are complete. Phase 4 and later are pending.

## Architecture

- **UI** lives in app/templates and app/static. Jinja supplies server-rendered pages. Shared styles use a dark navy and cyan theme. app/features.py defines six feature cards and their availability.
- **App setup and auth** live in app/__init__.py, app/extensions.py, app/forms.py, and app/routes.py. Use the application factory and existing Flask-Login, CSRF, and Werkzeug scrypt password handling.
- **Persistence** uses PostgreSQL through SQLAlchemy and psycopg. app/models.py is the schema source, and migrations/ holds Alembic revisions. An incident belongs to a user. Scan results, complaint reports, digital assets, asset relationships, and recovery tasks belong to incidents.
- **Scans** enter through app/scans.py. app/phishing.py loads the locally trained TF-IDF and Logistic Regression model. app/link_scan.py performs local URL checks and optional VirusTotal lookups. app/qr_scan.py validates and decodes PNG and JPEG in memory.
- **Training** lives in scripts/train_phishing.py. It verifies the MeAJOR CSV checksum, holds out a source corpus, removes conflicting labels and duplicates, and writes the model and metrics to instance/. tests/test_scan_services.py exercises local services and mocks VirusTotal HTTP calls.

## Scope and invariants

- Phase 1 includes the branded responsive UI and six feature entry points. Phase 2 includes real PostgreSQL authentication, profile, logout, and private dashboard. Phase 3 includes phishing, URL, and QR scans, private history, and real dashboard counts.
- Screenshot and scam conversation analysis (Tesseract and Gemini), complaint reports (Gemini and ReportLab), Cyber Damage Mapping (Cytoscape.js), and Adaptive Recovery remain pending. Keep their pending indicators until implementation is requested and verified.
- Scope all private queries to the signed-in user through incident ownership. Preserve authenticated routes, CSRF for mutations, password hashing, and no-store headers for private responses.
- Treat messages, links and files as untrusted. Never navigate to inspected URLs. Keep VirusTotal calls restricted to consented public roots and retain only derived findings in scan history.
- Keep .env, database contents, user evidence, uploads, dataset files, serialized models, and logs local. Use .env.example to document variable names and synthetic examples for checks. Do not print credentials in logs or chat.

## Working checks

Use the project virtual environment (verified on Python 3.14.2 for Windows). The README has setup, migration, and training commands. Run:

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

For changes involving users or persistence, also verify with your local PostgreSQL instance and temporary test accounts. Distinguish live VirusTotal reports from mocked tests. Review CONTRIBUTING.md before opening a pull request.
