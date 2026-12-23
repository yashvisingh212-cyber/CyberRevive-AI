# Contributing to CyberRevive AI

## First-time setup

Accept the invitation to the private **CyberRevive-AI** repository. Clone it and follow README.md to configure your own PostgreSQL database, local .env, virtual environment, and model. Everyone should use their own credentials and training artifacts. For Phase 4 work, install the updated dependencies, run `flask --app app db upgrade` from the virtual environment, and follow the README to set up a local Gemini key and Windows Tesseract.

## Make a change

1. Create or claim a GitHub issue and describe the change. Coordinate schema and shared template edits with teammates who are working in the same area.
2. Start from an up-to-date main branch:

       git switch main
       git pull --ff-only
       git switch -c fix/qr-upload-validation

   Use a short branch name that describes your change. Use feature/ for new work or docs/ for documentation.
3. Make and test the smallest complete change. For database schema changes, create a new migration and test it locally. Keep the dark navy and cyan interface and existing security behavior.
4. Review what Git will commit. Stage the exact files you intend to change:

       git status --short
       git diff
       git add app/qr_scan.py tests/test_scan_services.py
       git diff --cached --stat
       git commit -m "Validate QR image dimensions before decoding"

   The paths and message are examples. After staging, use git diff --cached locally to check for accidentally included secrets or data before committing.

## Open a pull request

1. Push your feature branch with `git push -u origin fix/qr-upload-validation`.
2. On GitHub, open **Pull requests → New pull request**, select **main** as the base and your branch as the compare branch.
3. Describe the change, why it was made, and what you verified. Identify mocked tests and any live integrations separately. Use synthetic data in screenshots and examples.
4. Request review from a teammate. Address the review on the same branch, then merge through GitHub once review and checks are complete. Pull the latest main before starting another change.

## Keep the repository safe

- Commit source, tests, migrations, templates, and documentation. The repository excludes local settings, keys, database backups, uploads, scan reports, datasets, and serialized models.
- If a credential reaches GitHub, revoke or rotate it and notify the repository owner. Deleting it in a later commit leaves earlier Git history intact.
- Before opening a PR, run the service test command in the README. Also verify the relevant workflow against a local PostgreSQL database when your change affects persistence. Live VirusTotal checks require a local key and consent for a public URL.
- Phase 4 is complete. For changes to its workflows, verify local OCR, Gemini consent and redaction, private histories, and PDF export with synthetic inputs. Keep Phase 6 pending. See PROJECT_PLAN.md for scope.

## Phase 5 review

Apply migration `0003_damage_maps` and run the full README test command with `RUN_DAMAGE_DB=1` on a local PostgreSQL instance. The baseline is 34 passing tests, including three database tests. Run `flask --app app db check`. Exercise source selection, owner isolation, revision history and deletion. Verify that the original scan survives deletion.

Keep the Cytoscape.js license with the local distribution. Test node selection, zoom, pan, reset, fullscreen and narrow layouts. Use the README demo for an optional live Gemini check with synthetic inputs and explicit consent. Report fallback and live results separately. Preserve the strict path and question schema and avoid storing free text. Document changes to the versioned JSONB contract before a future recovery consumer uses them.
