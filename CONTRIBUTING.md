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
- Phase 4 is complete. For changes to its workflows, verify local OCR, Gemini consent and redaction, private histories, and PDF export with synthetic inputs. See PROJECT_PLAN.md for scope.

## Phase 5 review

Migration `0003_damage_maps` introduced versioned maps. Use the current migration head for all testing because map pages now query recovery versions. The 34 Phase 5 baseline tests are included in the full suite. Exercise source selection, owner isolation, revision history and deletion. Verify that map deletion removes its plan while the original scan survives.

Keep the Cytoscape.js license with the local distribution. Test node selection, zoom, pan, reset, fullscreen and narrow layouts. Use the README demo for an optional live Gemini check with synthetic inputs and explicit consent. Report fallback and live results separately. Preserve the strict path and question schema and avoid storing free text. Coordinate changes to the JSONB contract with the recovery validator.

## Phase 6 review

Follow README.md to install dependencies and run `flask --app app db upgrade` through `0004_adaptive_recovery`. Run `flask --app app db check` and the full suite with `RUN_DAMAGE_DB=1` on loopback PostgreSQL. The combined baseline is 65 tests, including 31 recovery tests. Use synthetic accounts and clean them up.

Review changes to the 21-action library against current official guidance. Test urgent reporting without prerequisites, blocked credentials, alternative instructions, stale and unauthorized submissions, completion, exclusions and map revisions. Verify that earlier versions remain read-only. Repeat the README demo at desktop and mobile widths. Keep Gemini limited to approved options and report the outcome of any consented live test separately. Never use real incidents in examples or imply that progress verifies external outcomes.

## Final integration checklist

- Record the test count and any skips. Verify the migration head and check that Alembic finds no schema differences.
- Check registration through logout, the trained model, QR decoding, local OCR, editable PDFs, map history and checklist updates. Use synthetic text and temporary accounts. The example.org root intentionally stays local. For an authorized VirusTotal check, use the public root described in README.md.
- Check staged paths, ignored files and credential matches without printing secrets. Keep logs, screenshots and local setup files out of the PR.
- Confirm the PR targets main and leave merging and deployment to a separate decision.
