# CyberRevive AI — Intelligent Cyber Fraud Detection and Adaptive Recovery System

## Project plan

CyberRevive AI is a college project for cyber fraud detection and adaptive recovery. Each phase should end with a demonstration and a documented verification step.

| Phase | Scope | Completion check |
| --- | --- | --- |
| 1 | Flask foundation and interface previews | All pages render locally. Account and evidence inputs are disabled, and planned features are marked Pending. |
| 2 | PostgreSQL and Flask authentication | Apply the initial migration, register, sign in, view your profile and private dashboard, and sign out. Verify duplicates, CSRF, and per-user incident ownership. |
| 3 | Phishing and URL/QR detection | Train a TF-IDF and Logistic Regression model on MeAJOR with source holdout and duplicate filtering. Decode QR images locally. Gate VirusTotal queries and submissions on public-root checks and explicit consent. Persist derived findings per user and show actual scan counts. |
| 4 | Evidence analysis and complaint reports | Completed. Live Gemini analysis passed for pasted and Tesseract-extracted text, and live complaint outlining passed. Verified editable drafts, PDF export, and PostgreSQL ownership. See the README for local Gemini and OCR setup. |
| 5 | Cyber Damage Mapping | Implemented and verified locally. PostgreSQL preserves revisions. Cytoscape.js shows reported events and possible effects with evidence. All 34 checks passed with database tests enabled. Live synthetic Gemini and Edge checks passed separately. |
| 6 | Adaptive Recovery Engine | Pending. Consume the owner-scoped v1 snapshot documented in README.md. Generate an ordered checklist from incident context and affected assets. Recompute priorities after tasks are completed or new evidence arrives. Verify that completed actions persist and each recommendation has a reason. |

## Innovations

**Cyber Damage Mapping** starts from a manual incident or an earlier scan or conversation. Python rules follow reported dependencies such as account resets, document access and linked wallets. Optional Gemini assistance selects an evidence-backed path and follow-up question. Demonstrate an email exposure, inspect the downstream risk, add a reported payment and compare saved versions. The map cannot verify external activity.

**Adaptive Recovery Engine** uses incident context and dependency rules to prioritize actions, including tasks that unlock later steps. An acknowledgement updates the plan and records progress without implying that any external action was verified.

Use synthetic evidence for development and demonstration. Later integrations need opt-in handling of external submissions, data minimization, access control, and server-side key storage.
