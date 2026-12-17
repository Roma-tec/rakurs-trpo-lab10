[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$Repo,
  [Parameter(Mandatory=$true)][string]$LocalRepo,
  [switch]$Apply
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($Repo -notmatch '^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?/[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99}$' -or
    $Repo.EndsWith('.git', [StringComparison]::OrdinalIgnoreCase)) {
  throw 'Use a GitHub owner/repository slug, not a URL, key, or token.'
}
$owner = $Repo.Split('/')[0]
$branch = 'main'
$url = "https://github.com/${Repo}.git"
if (-not (Get-Command git -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Git for Windows is required.' }
foreach ($name in @('GIT_DIR','GIT_WORK_TREE','GIT_COMMON_DIR','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_TEMPLATE_DIR','GIT_TRACE','GIT_TRACE_PACKET','GIT_TRACE_PACK_ACCESS','GIT_TRACE_CURL','GIT_TRACE_CURL_NO_DATA','GIT_TRACE2','GIT_TRACE2_EVENT','GIT_TRACE2_PERF','GIT_CURL_VERBOSE','GH_DEBUG')) {
  if ([Environment]::GetEnvironmentVariable($name, 'Process')) { throw "Start a fresh PowerShell session with standard Git settings; $name is set." }
}
$localPath = (Resolve-Path -LiteralPath $LocalRepo).ProviderPath
if (-not (Test-Path -LiteralPath (Join-Path $localPath '.git') -PathType Container)) { throw 'Choose the root of the restored Git folder.' }
$current = git -C $localPath symbolic-ref --quiet --short HEAD
if ($LASTEXITCODE -ne 0 -or $current -ne $branch) { throw 'The restored repository must be checked out on main.' }
$dirty = @(git -C $localPath status --porcelain --untracked-files=all)
if ($LASTEXITCODE -ne 0 -or $dirty.Count -gt 0) { throw 'The working tree is not clean. Inspect your changes before publishing.' }
$tip = git -C $localPath rev-parse --verify "refs/heads/$branch"
if ($LASTEXITCODE -ne 0 -or -not $tip) { throw 'Cannot find the main commit.' }
# Reject custom destination rewrites and HTTP authorization headers in the effective Git config.
# Store matches without printing them because headers may be credentials.
$unsafe = @(git -C $localPath config --get-regexp '^(url\..*\.(insteadof|pushinsteadof)|http(\..*)?\.extraheader)$')
$cfgResult = $LASTEXITCODE
if ($cfgResult -ne 1) { throw 'Git URL rewrites, HTTP extra headers, or an invalid Git config were found. Use an ordinary Git configuration for this upload.' }
Write-Host "Destination: github.com/$Repo | visibility: PRIVATE | branch: $branch"
Write-Host "Source: $localPath | tip: $tip"
Write-Host 'Mode: create a NEW empty repository only; no force-push, no existing repository.'
Write-Host 'Privacy: inspect the PDF and report for your personal information before uploading. Private is not the same as anonymous.'
if (-not $Apply) { Write-Host 'Dry run: no GitHub request or upload was made. Add -Apply only after inspecting the files.'; return }
if (-not (Get-Command gh -CommandType Application -ErrorAction SilentlyContinue)) { throw 'GitHub CLI is required; run Auth-GitHub.ps1 after installing it.' }
foreach ($name in @('GH_TOKEN','GITHUB_TOKEN','GH_ENTERPRISE_TOKEN','GITHUB_ENTERPRISE_TOKEN')) {
  if ([Environment]::GetEnvironmentVariable($name, 'Process')) { throw 'Remove GitHub token environment variables. Only GitHub CLI browser authentication is supported here.' }
}
if ($env:GH_CONFIG_DIR -or ($env:GH_HOST -and $env:GH_HOST -ne 'github.com')) { throw 'Use the standard GitHub CLI configuration for github.com.' }
$account = gh api --hostname github.com user --jq '.login'
if ($LASTEXITCODE -ne 0 -or -not $account -or $account -ine $owner) { throw 'The repo owner must be the active personal GitHub account. Run Auth-GitHub.ps1 and check the account.' }
if ((Read-Host "Type CREATE PRIVATE $Repo to create the repository and push main") -cne "CREATE PRIVATE $Repo") {
  Write-Host 'Cancelled. No changes were made.'
  return
}
# gh creates an entirely new repository; if the name exists this command must fail.
# Do not auto-retry or reuse that repository.
$previousHost = $env:GH_HOST
$env:GH_HOST = 'github.com'
try {
  gh repo create $Repo --private
  $createResult = $LASTEXITCODE
} finally {
  $env:GH_HOST = $previousHost
}
if ($createResult -ne 0) { throw 'GitHub did not create the new repository; nothing was pushed. Do not reuse an occupied name.' }
$metadata = (gh api --hostname github.com "repos/$Repo") -join "`n"
if ($LASTEXITCODE -ne 0) { throw 'A repository may have been created, but its privacy could not be verified. No push was attempted.' }
$repoData = ConvertFrom-Json -InputObject $metadata
if ($repoData.visibility -ne 'private' -or $repoData.private -ne $true -or $repoData.full_name -ine $Repo -or $repoData.owner.login -ine $owner) {
  throw 'Repository privacy/identity verification failed; nothing was pushed.'
}
$previousPrompt = $env:GIT_TERMINAL_PROMPT
$env:GIT_TERMINAL_PROMPT = '0'
try {
  $gitArgs = @('-C',$localPath,'-c','credential.helper=','-c','credential.helper=!gh auth git-credential','-c','core.hooksPath=/dev/null')
  $allRefs = @(& git @gitArgs ls-remote --refs $url)
  if ($LASTEXITCODE -ne 0 -or $allRefs.Count -ne 0) { throw 'The remote is not empty or could not be verified. Nothing was pushed.' }
  $newTip = git -C $localPath rev-parse --verify "refs/heads/$branch"
  if ($LASTEXITCODE -ne 0 -or $newTip -ne $tip) { throw 'Local main changed during confirmation. No push attempted.' }
  # Non-forced regular push; pin the source to the reviewed commit.
  & git @gitArgs push --porcelain $url "${tip}:refs/heads/$branch"
  if ($LASTEXITCODE -ne 0) { throw 'Push did not complete. Inspect the private remote; do not retry with --force.' }
  $remote = @(& git @gitArgs ls-remote --heads $url "refs/heads/$branch")
  if ($LASTEXITCODE -ne 0 -or $remote.Count -ne 1 -or ($remote[0] -split '\s+')[0] -ne $tip) {
    throw 'Push returned success, but remote main could not be verified.'
  }
} finally {
  $env:GIT_TERMINAL_PROMPT = $previousPrompt
}
Write-Host "Verified: https://github.com/$Repo/tree/$branch has the complete restored history up to $tip."
