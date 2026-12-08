# Contributing to CyberRevive AI

## First-time setup

Accept the invitation to the private **CyberRevive-AI** repository. Clone it and follow README.md to configure your own PostgreSQL database, local .env, virtual environment, and model. Everyone should use their own credentials and training artifacts.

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
- Keep Phase 4 and later features pending until the team agrees to start them. See PROJECT_PLAN.md for scope.
