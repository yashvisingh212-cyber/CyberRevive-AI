# CyberRevive AI — Intelligent Cyber Fraud Detection and Adaptive Recovery System

Project goal: Generative AI-powered cyber fraud detection, damage mapping and adaptive recovery system.

Phase 3 adds phishing detection, local URL checks, optional VirusTotal reputation, PNG/JPEG QR decoding, and private PostgreSQL scan history. Phase 4 adds Gemini scam conversation analysis, local screenshot OCR, and complaint drafting and PDF export. Phase 5 adds [Cyber Damage Mapping](#phase-5-cyber-damage-mapping) with optional Gemini assistance. Adaptive Recovery remains **Pending**. Registration, sign-in, sign-out, dashboard and profile continue to use PostgreSQL. You can browse the landing page without an account.

## Get the project from GitHub

1. Accept your invitation to the private **CyberRevive-AI** repository.
2. Install [Git for Windows](https://git-scm.com/install/windows), [Python](https://www.python.org/downloads/windows/), and [VS Code](https://code.visualstudio.com/). The project was verified on Python **3.14.2**, Windows AMD64.
3. On the GitHub repository page, select **Code**, copy the HTTPS URL, and open PowerShell in the folder where you want the project. Replace the placeholder with the repository owner's username or organization:

       git clone https://github.com/OWNER/CyberRevive-AI.git
       cd CyberRevive-AI
       code .

   Git may open a browser for GitHub authentication. If `code .` is unavailable, open VS Code and select **File ? Open Folder**, then choose **CyberRevive-AI**.
4. Open **Terminal ? New Terminal** in VS Code. Run the remaining PowerShell commands from that folder. Each teammate sets up a separate local database and .env.

## Set up PostgreSQL on Windows

1. Download the Windows x86-64 installer from the [official PostgreSQL Windows page](https://www.postgresql.org/download/windows/). In the wizard, include **PostgreSQL Server** and **Command Line Tools**. Select **pgAdmin 4** if you want a graphical database tool. You can clear the option to launch Stack Builder at the end. Keep port **5432** unless another server already uses it. Store the password you choose for the installer’s `postgres` administrator account.
2. Open **SQL Shell (psql)** from the Start menu. Press Enter for the defaults (localhost, postgres database, port 5432, postgres user), then enter the administrator password. Use your chosen port if you changed it.
3. At the SQL Shell prompt, create a separate app login and database:

   ```sql
   CREATE ROLE cyberrevive_app LOGIN;
   \password cyberrevive_app
   CREATE DATABASE cyberrevive_db OWNER cyberrevive_app;
   \q
   ```

   `\password` prompts for a new database password without placing it in the SQL command. Use a strong password distinct from the administrator password. The app connects as the database owner for local migrations and never needs the `postgres` administrator account.
4. If SQL Shell cannot connect, open Windows **Services** and check that your PostgreSQL service is running. You can also check its status in PowerShell with `Get-Service -Name '*postgres*'`.

For the graphical setup, open pgAdmin 4 and connect to the local PostgreSQL server using the `postgres` installer account. Right-click **Login/Group Roles ? Create ? Login/Group Role**. Set **Name** to `cyberrevive_app`, set its password under **Definition**, and enable only **Can login?** under **Privileges** while leaving default inheritance enabled. Right-click **Databases ? Create ? Database**. Enter `cyberrevive_db` and select `cyberrevive_app` as **Owner**. Use either this procedure or the SQL Shell procedure above. [pgAdmin role dialog](https://www.pgadmin.org/docs/pgadmin4/latest/role_dialog.html) ? [pgAdmin database dialog](https://www.pgadmin.org/docs/pgadmin4/latest/database_dialog.html)

## Configure and run the app

Open PowerShell in the project folder. If `.venv` already exists, skip the first line. If `.env` already exists, skip the copy command and edit the existing file.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

The commands create an isolated Python environment, install the app’s packages, copy the example settings, and generate a random Flask session signing key. If you just copied the template, paste the last command's output into your local `.env` as `SECRET_KEY`. Keep the existing key if one was already generated for you. Set `DATABASE_URL` using the app user and database you created:

```dotenv
DATABASE_URL=postgresql+psycopg://cyberrevive_app:YOUR_APP_PASSWORD@127.0.0.1:5432/cyberrevive_db
SECRET_KEY=YOUR_GENERATED_KEY
SESSION_COOKIE_SECURE=false
```

Replace the placeholders. URL-encode reserved characters in the database password, for example `@` becomes `%40`. Use `SESSION_COOKIE_SECURE=false` for local HTTP and `true` when serving over HTTPS. Keep your private `.env` out of Git. A VirusTotal key is optional. Phase 4 Gemini analysis and drafting require a Gemini key. Screenshot OCR requires the local Tesseract executable.

```powershell
.\.venv\Scripts\python.exe -m flask --app app db upgrade
.\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1
```

The first command applies the versioned schema to PostgreSQL. The second starts the local Flask development server. Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/), choose **Sign in**, then **Create an account**. Press **Ctrl+C** to stop the server. If port 5000 is busy, append `--port 5001` and open that port in your browser.

### Environment variables

| Variable | Local setup |
| --- | --- |
| `DATABASE_URL` | Required. Use the `postgresql+psycopg` scheme and the `cyberrevive_app` credentials for `cyberrevive_db`. |
| `SECRET_KEY` | Required. Generate it locally using the command above. Flask uses it to sign session cookies. |
| `SESSION_COOKIE_SECURE` | Use `false` for local HTTP and `true` under HTTPS. |
| `VIRUSTOTAL_API_KEY` | Optional. Leave empty for local URL and QR checks. |
| `GEMINI_API_KEY` | Required for sending a consented analysis or complaint drafting request to Gemini. |
| `GEMINI_MODEL` | Optional model override. Defaults to `gemini-3.5-flash-lite`. |
| `TESSERACT_CMD` | Full path to the installed Tesseract executable if it is outside PATH. |
| `TESSERACT_LANG` | OCR language data installed on your machine, default `eng`. Use `eng+hin` if both data sets are installed. |
| `COMPLAINT_FONT_PATH` | Optional path to a local TrueType font for PDF characters outside the default font. |

### What the dependencies do

Flask and Jinja serve the site. SQLAlchemy and psycopg connect to PostgreSQL, and Flask-Migrate applies Alembic revisions. Flask-Login, Flask-WTF, and Werkzeug handle sessions, CSRF, and password hashing. Scikit-learn and Joblib train and load the classifier. OpenCV and Pillow process images. Requests calls VirusTotal, while idna and tldextract help validate URLs locally. The official Google GenAI SDK and Pydantic handle structured Gemini responses. ReportLab builds complaint PDFs. Install these through `requirements.txt`. Tesseract is a separate local executable.

## Project files

| File | Purpose |
| --- | --- |
| `app/__init__.py` | Creates the app, validates the PostgreSQL settings, initializes extensions, and handles common errors. |
| `app/extensions.py` | Configures SQLAlchemy, database migrations, Flask-Login, and CSRF. |
| `app/models.py` | Defines users, incidents, scans, complaints, assets, asset relationships, and recovery tasks. Each incident belongs to one user and its records inherit that ownership. |
| `app/forms.py` | Validates account inputs, normalizes email, and checks password strength and confirmation. |
| `app/routes.py` | Handles account actions, protected pages, and dashboard queries scoped to the signed-in user. |
| `app/features.py` | Defines the six tool cards and their availability. |
| `app/evidence.py` | Handles authenticated analysis, complaint history, editing and PDF downloads. |
| `app/genai_analysis.py` | Masks evidence, integrates the Google GenAI SDK and validates the generated output. |
| `app/screenshot_ocr.py`, `app/complaint_pdf.py` | Validate OCR inputs, invoke local Tesseract, and render complaint drafts to PDF. |
| `app/templates/` | Holds the shared layout, account and profile pages, dashboard, tool previews, and error pages. |
| `app/static/` | Contains the dark navy and cyan theme and responsive navigation script. |
| `app/damage.py`, `app/damage_pages.py` | Validate inputs, construct and interpret the graph, enforce incident ownership and store private revisions. |
| `migrations/` | Contains the original schema, scam analysis and versioned damage assessments. |
| `requirements.txt` | Lists the Python packages used by the app. |
| `.gitignore` and `.env.example` | Exclude private local files from Git and list the app’s environment settings. |
| `PROJECT_PLAN.md` | Outlines later implementation phases and acceptance checks. |
| `AGENTS.md`, `CONTRIBUTING.md` | Explain the architecture, security constraints, and collaboration workflow. |

## Verify your local setup

After running the migration, create an account with a password of at least 15 characters. Try registering the same email in a different case and confirm that the form rejects it. Sign in and confirm the dashboard greets you by name with empty incident, activity, and recovery sections. Open your profile and a feature page, then sign out. Visiting `/dashboard`, `/profile`, or a feature page while signed out should redirect to the sign-in page.

If the app reports a database error, confirm the service is running, check the app user's password and port, and run `flask --app app db upgrade` using the virtual environment's Python as shown above. The app requires PostgreSQL. Python package installation has been checked with Python 3.14.2 on Windows AMD64.

## Phase 3 scanning

Sign in and open **Phishing Detection** or **URL & QR Detection**. Open **Scan history** to see your latest 30 scans. All processed scans use the existing incident and scan tables. History stores derived findings only. Original messages, URLs, QR payloads and image bytes are excluded. Decoded QR content is rendered as plain text only in the immediate response.

Risk classifications describe the available evidence. **High risk** requires at least two malicious VirusTotal engine reports. A malicious or suspicious report, a local URL warning, a phishing-like model prediction, or multiple message warning signs can yield **Suspicious**. **Low risk** may reflect a favorable report without local warnings or a strong legitimate-like model output without warning signs. **Unknown** means there is insufficient evidence, including unscanned URLs. Low risk is not a safety guarantee.

### Phishing dataset and training

The dataset is [MeAJOR v2.0](https://doi.org/10.5281/zenodo.18471483), by Francisco Cardoso, João Vitorino, Paulo Mendes, Eva Maia and Isabel Praça (2026), from GECAD at ISEP/UTPORTO. It combines TREC-05, TREC-06, TREC-07, Nazario Phishing Corpus and Nigerian Fraud email sources with anonymized text and release labels. Zenodo publishes this version under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

For a fresh clone, create an `instance` folder in the project root and download **meajor_cleaned_preprocessed.csv** (about 191 MB) from the [Zenodo Files section](https://zenodo.org/records/18471483#files), place it in the project **instance** folder, then run:

    .\.venv\Scripts\python.exe -m scripts.train_phishing instance/meajor_cleaned_preprocessed.csv

The trainer verifies the release checksum and uses only subject and body as model input. It holds out an entire source corpus, removes conflicting labels and normalized duplicates, excludes exact normalized cross-split matches from training, and fits TF-IDF vocabulary and Logistic Regression only on training examples. Similar templates can still occur across sources. The report is written to **instance/phishing_metrics.json** and the model to **instance/phishing.joblib**. Open the JSON file to see accuracy, precision, recall, F1 and the confusion matrix, with rows as true labels and columns as predictions, ordered benign then phishing. The corpus is English email. Metrics do not establish performance on SMS, other languages, modern attacks, or real-world traffic. Model confidence is uncalibrated. Only load the locally trained artifact.

### Recorded evaluation

The saved model trained on **88,641** examples and was evaluated on **14,645** held-out TREC-06 emails. Accuracy was **94.70%**, phishing precision **84.65%**, phishing recall **94.95%**, and phishing F1 **89.50%**.

| Actual class | Predicted benign | Predicted phishing |
| --- | ---: | ---: |
| Benign | 10,561 | 600 |
| Phishing | 176 | 3,308 |

### Dataset and model distribution

| Artifact | Size on the reference machine | Team setup |
| --- | ---: | --- |
| MeAJOR CSV | 191,121,228 bytes (about 182.3 MiB) | Download from Zenodo under CC BY 4.0. The file exceeds GitHub's 100 MiB regular Git limit. |
| Trained Joblib model | 1,581,232 bytes (about 1.51 MiB) | Train locally. This repository assigns no separate redistribution license to the serialized artifact. Its vocabulary is learned from the corpus. |
| Evaluation JSON | 576 bytes | Generated by the trainer. This README records the evaluation results. |

All three artifacts stay in the ignored `instance/` folder. Keep the dataset attribution above with any redistributed data, and review the terms for the dataset and trained artifact before distributing either. [GitHub file size limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)

### Optional VirusTotal setup

1. Sign in to [VirusTotal](https://www.virustotal.com/gui/) and open your account's **API key** page.
2. Add `VIRUSTOTAL_API_KEY=your_key_here` to your private **.env** and restart Flask. Keep the key out of chat, Git and screenshots.
3. For a live check, enter a public registrable domain root such as `https://python.org/` and tick the consent checkbox. The app looks for an existing report first and submits the root if VirusTotal returns no report. A submission is asynchronous, so check again later if it is pending.

Both report lookups and submissions require consent. Only eligible public domain roots are sent. URLs containing subdomains, custom ports, credentials, paths beyond the root, query strings or fragments remain local, as do IP addresses and known private suffixes. No URL is opened by the app. For QR uploads, leave consent unchecked if you have not verified that the destination is public. VirusTotal can make queried or submitted indicators visible to its community. [VirusTotal URL API](https://docs.virustotal.com/reference/scan-url)

### Try the features locally

- Paste an ordinary scheduling email, then compare it with a message demanding urgent account verification and a password. These manual examples are separate from training and metric calculation.
- Try `https://example.com/` with consent unchecked, and an invalid value such as `not a URL`. The first should remain Unknown without reputation evidence. The second should show a validation error.
- Upload a PNG or JPEG of a QR code containing `https://example.com/`. Check that the decoded value is plain text and appears in the immediate result only.
- Compare your scan history and dashboard with a separate account. When signed out, scan pages and history should redirect to login.

Run the automated service checks with:

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

These tests use actual image decoding and mocked VirusTotal HTTP calls. A live VirusTotal verification requires the optional key and your explicit consent.


### Verified Phase 3 status

- The trained model ran through the signed-in message form with legitimate and phishing-like examples.
- Local tests covered PNG and JPEG decoding, invalid inputs, upload limits, and missing API keys.
- Live PostgreSQL checks verified authenticated scan history, scan counts, CSRF, data minimization, and isolation using two temporary accounts. The accounts and test records were removed.
- A signed-in live VirusTotal lookup for the existing public `https://python.org/` report returned HTTP 200 and persisted derived findings. New submissions, timeouts and rate limits were checked with mocked HTTP calls.

See [CONTRIBUTING.md](CONTRIBUTING.md) for branches and pull requests.

## Phase 4 evidence and complaint setup

### Get a Gemini API key

1. Sign in to the [Google AI Studio API Keys page](https://aistudio.google.com/api-keys) with your Google account and accept the terms if prompted.
2. Click **Create API key**, select a Google Cloud project (or create one if offered), and copy the new key. If your existing project is absent, open **Dashboard**, then **Projects**, and use **Import projects**. Project access and billing or quota limits depend on your account. [Google API key guide](https://ai.google.dev/gemini-api/docs/api-key)
3. Open your existing local **.env** in VS Code and add or update `GEMINI_API_KEY=your_key_here`. Replace the placeholder locally and leave your PostgreSQL, Flask, and VirusTotal settings as they are. Restart Flask.
4. If Gemini says the model is unavailable, open the [Gemini model catalog](https://ai.google.dev/gemini-api/docs/models), choose a model available to your key that supports structured output, set `GEMINI_MODEL` in **.env**, and restart Flask.

### Install Tesseract on Windows

1. Open the [Tesseract installation guide](https://github.com/tesseract-ocr/tessdoc/blob/main/Installation.md) and follow its **UB Mannheim** link in the Windows section. Download the Windows **64-bit** installer. [UB Mannheim Windows builds](https://github.com/UB-Mannheim/tesseract/wiki)
2. Run the installer and keep **English** language data selected. Also select Hindi data if you need Hindi screenshots. Note the installation directory.
3. In the VS Code PowerShell terminal, verify the executable and its language data. Adjust the path if you installed it elsewhere.

       & 'C:\Program Files\Tesseract-OCR\tesseract.exe' --version
       & 'C:\Program Files\Tesseract-OCR\tesseract.exe' --list-langs

4. Add these lines to **.env** and restart Flask. Change the path if your install directory is different.

       TESSERACT_CMD="C:/Program Files/Tesseract-OCR/tesseract.exe"
       TESSERACT_LANG=eng

   Set `TESSERACT_LANG=eng+hin` only if both `eng` and `hin` appeared in the language list. Pasting conversation text works without Tesseract.

### Run and verify the Phase 4 tools

Install updated requirements, apply the new migration, and start the app from the project folder:

    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m flask --app app db upgrade
    .\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1

- Sign in and open **Scam Conversation Analysis**. Paste a synthetic WhatsApp, SMS, or email conversation, or select up to three PNG/JPEG screenshots (3 MB each) and click **Extract text locally**. Correct the editable OCR text, remove any private details, check consent, then click **Analyze conversation**. Redacted text goes to Gemini. Screenshot bytes and the full transcript are not saved in analysis history. Review the highlighted statements and safety actions.
- To create a complaint, click **Use quotes in complaint** on a prior result or open **Complaint Report** directly. Describe the incident in your own words. Leave the date, financial loss, or evidence blank if unknown. The app submits the redacted fields with consent, uses Gemini to choose the outline, and fills the draft locally from the supplied facts. It never submits the complaint on your behalf.
- Review the draft, edit it, click **Save edits**, and download the saved PDF. Keep original evidence for reporting. The default PDF font is intended for Latin-script drafts. For other scripts, set `COMPLAINT_FONT_PATH` to a trusted local TrueType font that covers the text and verify the exported PDF, including shaping where applicable.
- File a complaint through India's [National Cyber Crime Reporting Portal](https://cybercrime.gov.in/). For cyber financial fraud in India, call **1930**. [Official helpline information](https://cybercrime.gov.in/Webform/Crime_NodalGrivanceList.aspx)

### Verified Phase 4 status

All 16 automated service tests passed. The PostgreSQL migration `0002_scam_analysis` applied successfully and the schema check passed.

Live tests used synthetic evidence. Gemini analyzed a pasted conversation and returned a high-risk assessment with three verified quotes. Tesseract extracted a PNG and JPEG into the editable review field, and live Gemini analysis of the reviewed text produced two verified quotes. A live Gemini complaint outline used the supplied date, loss, and evidence. Complaint edits persisted and ReportLab returned a downloadable PDF. Both analyses and the complaint were scoped to their owner in PostgreSQL. The second account could neither view nor modify the records. Temporary test accounts and data were removed.

Automated service tests use mocked Gemini and Tesseract calls where appropriate. To repeat a live test, follow the local setup above and use only synthetic evidence.

## Phase 5 Cyber Damage Mapping

Run the database upgrade and restart Flask using the setup commands above. Migration `0003_damage_maps` follows `0002_scam_analysis`. No new Python dependencies, Node installation or external graph service are required. Cytoscape.js 3.33.1 and its MIT license are bundled in `app/static/vendor/`. The optional Gemini mode uses the existing server-side key and model.

### Five-minute demo

1. Sign in and open **Cyber Damage Mapping**. Start manually or choose a previous phishing, URL, QR or conversation result from the source menu. You can also select **Map possible damage** in scan history or on a conversation result.
2. Enter “I used a fake email login page.” Choose **Email account**. Answer Yes for credentials, linked services and social login resets. Leave uncertain questions as Unsure. Leave Gemini unchecked and click **Create and save map**.
3. Expect High risk. Follow the arrows from entered credentials to email, linked social media and possible identity misuse. Select nodes with the pointer or dropdown. Try dragging the background, zooming, resetting and opening fullscreen.
4. Under **Update answers**, report an unauthorized transaction and regenerate. Expect Critical risk. Only that payment is reported as damage. Open the earlier High version in **Map history**. Revisions have global IDs, so gaps are normal.
5. To try Gemini with synthetic data, check consent immediately before saving. Look for **Gemini-assisted** or **Local fallback**. Each save requires fresh consent. **Delete this map** removes every version of that map and leaves the source record intact.

### Assessment rules and privacy

Flask accepts up to 2,000 characters. Local redaction and English keyword matching produce a fixed list of topics for categorization and question priority. The original description is discarded. Selecting an earlier result references its type, ID and verdict. A warning adds a precaution. Neither keywords nor scan verdicts establish what happened. Explicit Yes answers create evidence paths. A linked account alone establishes no exposure.

| Overall risk | Evidence and reasoning |
| --- | --- |
| Critical | The user reports an unauthorized transaction. The cause remains unverified. |
| High | Login credentials, an OTP, banking data or identity information were disclosed, or a suspicious application was installed. |
| Moderate | A link was opened without a reported higher-risk action. Linked effects such as possible impersonation also receive this level. |
| Low | All direct exposures were denied. There is no identified exposure in these answers. |
| Unknown | No direct exposure was reported and some direct answers are missing. |

The highest supported level wins. Exposure, asset and consequence nodes retain explanations and evidence. Solid arrows denote reported events. Dashed arrows indicate possible effects, including spread over a reported dependency. The graph validator requires unique nodes, reachable targets, forward edges and a single incident root. Jinja serializes the graph as JSON and the browser displays text using Cytoscape and DOM text nodes.

Gemini receives only categorical context, risk choices, possible paths and unanswered questions. Source IDs, private text, screenshots, raw URLs and quotes are excluded. The SDK uses a per-request Pydantic schema limiting summary choices to existing paths and unanswered questions. The app renders the chosen relationship and explanation from approved sentences. Gemini cannot set risk, create edges or confirm damage. Missing configuration, API errors or invalid output leave the local assessment intact. The summary mode records which method succeeded.

### PostgreSQL and Phase 6 data contract

Each map has a separate `Incident`. Each save appends a `DamageAssessment` in `damage_assessments` with `id`, `incident_id`, `created_at` and one JSONB `snapshot`. Keeping nodes, edges and classifications together preserves historical evidence when responses change. The original source incident is separate. All lookups join incidents and filter by the authenticated user. Deleting the map incident cascades to its revisions.

| Snapshot v1 field | Meaning |
| --- | --- |
| `version`, `category`, `risk`, `state` | Integer 1, incident label, highest qualitative risk and overall evidence state. |
| `context.source` | Null or an owner-checked record with `kind` (phishing, url, qr, conversation), integer `id` and `verdict`. |
| `context.answers`, `context.account`, `context.topics` | Question keys from `QUESTIONS` mapped to yes/no/unknown, account key from `ACCOUNTS` and local topic labels. |
| `graph.nodes[]` | Each has `id`, `kind` (incident, exposure, asset, consequence), `label`, `risk`, `state`, `reason` and a list of evidence strings in `evidence`. |
| `graph.edges[]` | Node IDs in `source` and `target` plus `relation` (reported or possible). |
| `mode`, `summary`, `missing`, `actions` | Display mode, summary, ordered unanswered keys and immediate precautions. |

Future recovery logic should load the owner's latest revision by descending ID for the selected incident, check the schema version and validate `Context` and `Graph` before use. Node IDs are local to a snapshot. Use structured answers and states (Unknown, No identified exposure, Potential, User-reported confirmed damage). Preserve uncertainty and keep the assessment ID with each decision. Precautions are advice only. Phase 5 creates no recovery tasks.

### Verification and limitations

The default suite skips three PostgreSQL integration tests. After migrating a local loopback database, enable them in PowerShell for the full run.

    $env:RUN_DAMAGE_DB = "1"
    .\.venv\Scripts\python.exe -m unittest discover -s tests -v
    Remove-Item Env:RUN_DAMAGE_DB
    .\.venv\Scripts\python.exe -m flask --app app db check

Phase 5 verification passed all 34 tests including 16 existing checks. The database tests create and remove synthetic users and exercise source ownership, CSRF, revisions, storage and deletion. The service tests mock external calls. Separate live checks verified PostgreSQL schema alignment and a Gemini selection linking social media to possible identity misuse. Headless Edge exercised the local workflow at desktop and mobile widths.

The map models one selected source and one login account type per revision. It cannot inspect real accounts, check device permissions, verify reported losses or discover links automatically. Topics can miss context or negation. Confirm actions with the questionnaire. Large maps may need zoom or the evidence selector. AI availability and path selection vary with the model and quota. General precautions follow the [FTC's scam response guidance](https://consumer.ftc.gov/articles/what-do-if-you-were-scammed).
