<#
PowerShell helper to scan and purge secrets from git history using git-filter-repo.

USAGE:
  1. Open an elevated PowerShell terminal and cd to the repo root (where .git is).
  2. Run: .\scripts\purge-secrets.ps1
  3. Follow prompts to enter secrets to remove. The script will show matches and create a backup branch.
  4. Confirm to run git-filter-repo which rewrites history locally.
  5. Optionally force-push the cleaned history to origin (WARNING: this rewrites remote history).

IMPORTANT:
 - This script does NOT send secrets anywhere. It prompts you to enter secrets interactively and creates a temporary replace file that is deleted after use.
 - You must rotate/revoke the exposed keys after cleaning history.
 - Ensure you have a pushable remote and have informed collaborators before force-pushing.

Prerequisites:
 - git available on PATH
 - git-filter-repo installed (https://github.com/newren/git-filter-repo). Install via pip: pip install git-filter-repo
 - You should run this from the repository root (where .git exists)

#>

function ExitWith($msg) {
    Write-Host "ERROR: $msg" -ForegroundColor Red
    exit 1
}

# Check git
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    ExitWith 'git is not found on PATH. Install git before running this script.'
}

# Check we are in a git repository
if (-not (Test-Path ".git")) {
    ExitWith 'No .git directory found. Run this script from the repository root.'
}

# Check for git-filter-repo
$filterRepoAvailable = $false
try {
    git filter-repo --version > $null 2>&1
    $filterRepoAvailable = $LASTEXITCODE -eq 0
} catch {
    $filterRepoAvailable = $false
}
if (-not $filterRepoAvailable) {
    Write-Host "WARNING: git-filter-repo does not appear to be installed or not available on PATH." -ForegroundColor Yellow
    Write-Host "Install it via: pip install git-filter-repo" -ForegroundColor Yellow
    $proceedInstall = Read-Host "Continue anyway (you can still scan for matches)? [y/N]"
    if ($proceedInstall -ne 'y' -and $proceedInstall -ne 'Y') { ExitWith 'Aborting. Install git-filter-repo and re-run.' }
}

# Prompt for secrets (interactive - secrets are not saved to repo files)
Write-Host "Enter the exact secret strings to search for and remove. Leave blank to finish." -ForegroundColor Cyan
$secrets = @()
while ($true) {
    $s = Read-Host "Secret to remove (blank to finish)"
    if ([string]::IsNullOrWhiteSpace($s)) { break }
    $secrets += $s
}

if ($secrets.Count -eq 0) {
    Write-Host "No secrets entered. Exiting." -ForegroundColor Yellow
    exit 0
}

# Show matches for each secret (dry-run scan)
Write-Host "\nScanning git history for matches (this may take a few moments)..." -ForegroundColor Cyan
$matchesFound = @{}
foreach ($secret in $secrets) {
    Write-Host "\nSearching for: $secret" -ForegroundColor Gray
    $logMatches = git log --all -S "$secret" --pretty=format:'%h %ad %an %s' --date=iso
    if ($logMatches) {
        $matchesFound[$secret] = $logMatches -split "`n"
        Write-Host "Found ${($matchesFound[$secret].Count)} matching commits:" -ForegroundColor Yellow
        $matchesFound[$secret] | ForEach-Object { Write-Host "  $_" }
    } else {
        # fallback: search blobs
        $blobMatches = git rev-list --all | % { git grep -n --line-number -F "$secret" $_ } 2>$null
        if ($blobMatches) {
            $matchesFound[$secret] = $blobMatches -split "`n"
            Write-Host "Found ${($matchesFound[$secret].Count)} matching blobs/refs." -ForegroundColor Yellow
            $matchesFound[$secret] | ForEach-Object { Write-Host "  $_" }
        } else {
            Write-Host "No matches found in history for this secret." -ForegroundColor Green
        }
    }
}

if ($matchesFound.Count -eq 0) {
    Write-Host "\nNo matches found for any provided secrets. Nothing to purge." -ForegroundColor Green
    exit 0
}

# Confirm to proceed with rewrite
Write-Host "\nWARNING: Rewriting history is destructive. A backup branch will be created." -ForegroundColor Yellow
$confirm = Read-Host "Proceed to rewrite history to remove these secrets? This will create a backup branch and modify all commits [y/N]"
if ($confirm -ne 'y' -and $confirm -ne 'Y') { ExitWith 'Aborting as requested.' }

# Create backup branch
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupBranch = "backup-before-purge-$timestamp"
git branch $backupBranch
Write-Host "Created backup branch: $backupBranch" -ForegroundColor Green

# Generate ephemeral replace-text file for git-filter-repo
$tempFile = Join-Path $env:TEMP ("git-filter-repo-replace-$timestamp.txt")
Write-Host "Creating temporary replace file: $tempFile" -ForegroundColor Gray
Set-Content -Path $tempFile -Value "# Format: exact_old_text==>replacement_text`n# Lines beginning with '#' are comments and ignored by git-filter-repo`n"
foreach ($secret in $secrets) {
    $safeReplacement = "[REDACTED_SECRET]"
    Add-Content -Path $tempFile -Value "$secret==>$safeReplacement"
}

Write-Host "Running git-filter-repo (this may take a while)." -ForegroundColor Cyan
if (-not $filterRepoAvailable) {
    Write-Host "git-filter-repo not detected; attempting to continue may fail." -ForegroundColor Yellow
}

# Execute git-filter-repo
try {
    git filter-repo --replace-text $tempFile 2>&1 | Write-Host
    $success = $true
} catch {
    $success = $false
    Write-Host "git-filter-repo encountered an error." -ForegroundColor Red
}

# Cleanup temporary file
if (Test-Path $tempFile) { Remove-Item -Force $tempFile }

if ($success) {
    Write-Host "\nHistory rewrite complete. Performing garbage collection and cleaning up." -ForegroundColor Green
    git reflog expire --expire=now --all
    git gc --prune=now --aggressive

    Write-Host "\nLocal history has been cleaned. Next steps:" -ForegroundColor Cyan
    Write-Host "  1) Verify the repository locally and run your test suite." -ForegroundColor Gray
    Write-Host "  2) Rotate/revoke the exposed keys immediately (Perplexity, Finnhub, client secrets)." -ForegroundColor Yellow
    Write-Host "  3) If you are ready to update the remote, you must force-push the cleaned history to the remote. This will require collaborators to rebase or re-clone." -ForegroundColor Yellow

    $pushConfirm = Read-Host "Force-push cleaned history to origin (dangerous)? [y/N]"
    if ($pushConfirm -eq 'y' -or $pushConfirm -eq 'Y') {
        Write-Host "Force-pushing branches and tags to origin..." -ForegroundColor Yellow
        git push origin --force --all
        git push origin --force --tags
        Write-Host "Force-push complete. Tell collaborators to re-clone or rebase." -ForegroundColor Green
    } else {
        Write-Host "Skipping push. When ready, run: git push origin --force --all && git push origin --force --tags" -ForegroundColor Gray
    }

} else {
    Write-Host "Rewrite failed; repository was not changed. The backup branch remains." -ForegroundColor Red
}

Write-Host "\nDone. Remember to rotate any compromised keys right away." -ForegroundColor Cyan
