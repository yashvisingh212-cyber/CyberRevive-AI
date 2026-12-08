# CyberRevive AI — Intelligent Cyber Fraud Detection and Adaptive Recovery System

## Project plan

CyberRevive AI is a college project for cyber fraud detection and adaptive recovery. Each phase should end with a demonstration and a documented verification step.

| Phase | Scope | Completion check |
| --- | --- | --- |
| 1 | Flask foundation and interface previews | All pages render locally. Account and evidence inputs are disabled, and planned features are marked Pending. |
| 2 | PostgreSQL and Flask authentication | Apply the initial migration, register, sign in, view your profile and private dashboard, and sign out. Verify duplicates, CSRF, and per-user incident ownership. |
| 3 | Phishing and URL/QR detection | Train a TF-IDF and Logistic Regression model on MeAJOR with source holdout and duplicate filtering. Decode QR images locally. Gate VirusTotal queries and submissions on public-root checks and explicit consent. Persist derived findings per user and show actual scan counts. |
| 4 | Evidence analysis and complaint reports | Completed. Live Gemini analysis passed for pasted and Tesseract-extracted text, and live complaint outlining passed. Verified editable drafts, PDF export, and PostgreSQL ownership. See the README for local Gemini and OCR setup. |
| 5 | Cyber Damage Mapping | Build a Cytoscape.js graph of accounts, devices, and relationships. Clicking an asset shows its evidence and impact state. Keep confirmed and inferred relationships distinguishable. |
| 6 | Adaptive Recovery Engine | Generate an ordered checklist from incident context and affected assets. Recompute priorities after tasks are completed or new evidence arrives. Verify that completed actions persist and each recommendation has a reason. |

## Proposed innovations

**Cyber Damage Mapping** starts from a suspected entry point and follows explicit relationships such as shared recovery email, device access, or linked payment accounts. Evaluate whether users can identify which assets need attention and why.

**Adaptive Recovery Engine** uses incident context and dependency rules to prioritize actions, including tasks that unlock later steps. An acknowledgement updates the plan and records progress without implying that any external action was verified.

Use synthetic evidence for development and demonstration. Later integrations need opt-in handling of external submissions, data minimization, access control, and server-side key storage.
