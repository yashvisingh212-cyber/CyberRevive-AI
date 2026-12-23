# CyberRevive AI — Intelligent Cyber Fraud Detection and Adaptive Recovery System

## Project plan

CyberRevive AI is a college project for cyber fraud detection and adaptive recovery. All six development phases are implemented. The verification target is a local Windows installation with PostgreSQL. Public deployment is outside this milestone.

| Phase | Scope | Completion check |
| --- | --- | --- |
| 1 | Flask foundation and responsive interface | Completed. All six feature cards are available. Checked the homepage, protected routes and shared assets. |
| 2 | PostgreSQL and Flask authentication | Completed. Registration, login, profile, private dashboard and logout use PostgreSQL and Flask-Login. CSRF and incident ownership checks protect private workflows. |
| 3 | Phishing and URL/QR detection | Completed. Verified the locally trained MeAJOR classifier, QR decoding, consent-gated VirusTotal report lookup and private scan counts. Training uses a source holdout and duplicate filtering. |
| 4 | Evidence analysis and complaint reports | Completed. Live Gemini analysis passed for pasted and Tesseract-extracted text, and live complaint outlining passed. Verified editable drafts, PDF export, and PostgreSQL ownership. See the README for local Gemini and OCR setup. |
| 5 | Cyber Damage Mapping | Implemented and verified locally. PostgreSQL preserves revisions. Cytoscape.js shows reported events and possible effects with evidence. All 34 checks passed with database tests enabled. Live synthetic Gemini and Edge checks passed separately. |
| 6 | Adaptive Recovery Engine | Completed locally. The engine validates v1 snapshots, orders approved actions, tracks prerequisites and preserves earlier versions. All 65 automated checks passed with database tests enabled. Separate checks covered synthetic live Gemini and Edge at desktop and mobile widths. |

## Innovations

**Cyber Damage Mapping** starts from a manual incident or an earlier scan or conversation. Python rules follow reported dependencies such as account resets, document access and linked wallets. Optional Gemini assistance selects an evidence-backed path and follow-up question. Demonstrate an email exposure, inspect the downstream risk, add a reported payment and compare saved versions. The map cannot verify external activity.

**Adaptive Recovery Engine** uses 21 local actions across four priority levels. Critical financial reporting stays immediately available. Demonstrate a suspicious installation, complete the trusted-device step and check that credential changes unlock. Add an unauthorized transaction to the map and compare the updated plan with the earlier checklist. Optional Gemini assistance selects only approved explanations, alternatives and follow-up questions. The checklist records user reports and cannot verify real recovery. See README.md for migration `0004_adaptive_recovery`, setup, schema and limitations.

Use synthetic evidence for development and demonstration. Later integrations need opt-in handling of external submissions, data minimization, access control, and server-side key storage.
