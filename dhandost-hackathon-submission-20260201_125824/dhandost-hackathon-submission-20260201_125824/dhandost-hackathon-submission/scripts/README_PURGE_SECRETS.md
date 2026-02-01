Purge Secrets (README)

Overview
--------
This folder contains a helper script `purge-secrets.ps1` to scan the git history for secrets, create a backup branch, and run `git-filter-repo` to remove or replace those secrets across history.

Quick checklist
---------------
1. Install prerequisites:
   - git (https://git-scm.com)
   - git-filter-repo (https://github.com/newren/git-filter-repo) — install via `pip install git-filter-repo`

2. From the repository root run:
   powershell -ExecutionPolicy Bypass -File .\scripts\purge-secrets.ps1

3. Follow prompts to enter secrets to search for. The script will show matching commits and create a backup branch named `backup-before-purge-<timestamp>`.

4. After the rewrite, run tests and verify everything works.

5. If satisfied, force-push cleaned history to `origin` (script can do this for you). You must inform collaborators — rewriting history is disruptive.

Remediation
-----------
- Revoke and rotate any exposed keys immediately (Perplexity, Finnhub, Cognito client secret, etc.).
- If secrets were also shared elsewhere (e.g., logs, external services), rotate and check access logs.

Advanced
--------
- Alternatives: BFG Repo Cleaner (https://rtyley.github.io/bfg-repo-cleaner/)
- To remove specific files completely (e.g., accidentally committed .env files), follow the same git-filter-repo or BFG approach.

If you'd like, I can:
- Prepare the exact replace mapping for the known secrets and run the rewrite locally for you (requires you to run the script or grant me remote access/CI credentials). 
- Offer step-by-step assistance while you run the script interactively.

Warnings
--------
- Rewriting history requires a force-push and will require all collaborators to re-clone or rebase. Communicate before doing the push.
