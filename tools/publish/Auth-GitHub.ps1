[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not (Get-Command gh -CommandType Application -ErrorAction SilentlyContinue)) {
  throw 'Install GitHub CLI from cli.github.com, then reopen PowerShell.'
}
foreach ($name in @('GH_TOKEN','GITHUB_TOKEN','GH_ENTERPRISE_TOKEN','GITHUB_ENTERPRISE_TOKEN')) {
  if ([Environment]::GetEnvironmentVariable($name, 'Process')) { throw 'Remove GitHub token environment variables from this session before continuing. Do not copy tokens into chat.' }
}
if ($env:GH_DEBUG -or $env:GH_CONFIG_DIR -or ($env:GH_HOST -and $env:GH_HOST -ne 'github.com')) {
  throw 'Use an ordinary GitHub CLI configuration and github.com for this workflow.'
}
gh auth login --hostname github.com --git-protocol https --web
if ($LASTEXITCODE -ne 0) { throw 'GitHub authentication did not complete.' }
$account = gh api --hostname github.com user --jq '.login'
if ($LASTEXITCODE -ne 0 -or -not $account) { throw 'Unable to verify the authenticated account.' }
Write-Host "Active GitHub account: $account"
Write-Host 'No repository was created. GitHub CLI normally stores authorization in the OS credential store. If it warns that it fell back to plain text, stop and log out with gh auth logout --hostname github.com before continuing.'
