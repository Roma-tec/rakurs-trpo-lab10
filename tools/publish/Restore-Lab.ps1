[CmdletBinding()]
param(
  [string]$Bundle = '',
  [Parameter(Mandatory=$true)][string]$Destination
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
foreach ($name in @('GIT_DIR','GIT_WORK_TREE','GIT_COMMON_DIR','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_TEMPLATE_DIR','GIT_TRACE','GIT_TRACE_PACKET','GIT_TRACE_PACK_ACCESS','GIT_TRACE_CURL','GIT_TRACE_CURL_NO_DATA','GIT_TRACE2','GIT_TRACE2_EVENT','GIT_TRACE2_PERF','GIT_CURL_VERBOSE')) {
  if ([Environment]::GetEnvironmentVariable($name, 'Process')) { throw "Start a fresh PowerShell session with standard Git settings; $name is set." }
}
if (-not (Get-Command git -CommandType Application -ErrorAction SilentlyContinue)) {
  throw 'Install Git for Windows from git-scm.com, then reopen PowerShell.'
}
if (-not $Bundle) { $Bundle = Join-Path (Join-Path $PSScriptRoot '../..') 'Rakurs-Lab10.bundle' }
$bundlePath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Bundle)
$destPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination)
if (-not (Test-Path -LiteralPath $bundlePath -PathType Leaf)) { throw "Bundle not found: $bundlePath. Set -Bundle explicitly." }
if (Test-Path -LiteralPath $destPath) { throw "Destination already exists, even if empty: $destPath" }
if (-not (Test-Path -LiteralPath (Split-Path -Parent $destPath) -PathType Container)) {
  throw 'The parent folder must already exist.'
}
$list = @(git bundle list-heads $bundlePath refs/heads/main)
if ($LASTEXITCODE -ne 0 -or $list.Count -ne 1) { throw 'The bundle is invalid or lacks a unique main branch.' }
$headMatch = [regex]::Match([string]$list[0], '^([a-f0-9]{40}|[a-f0-9]{64}) refs/heads/main$')
if (-not $headMatch.Success) { throw 'Could not verify the main object ID of the bundle.' }
$expected = $headMatch.Groups[1].Value
# Reserve a directory without -Force; never adopt a pre-existing directory.
$null = New-Item -Path $destPath -ItemType Directory -ErrorAction Stop
git -c core.hooksPath=/dev/null clone --template= --branch main --single-branch -- $bundlePath $destPath
if ($LASTEXITCODE -ne 0) { throw 'Clone failed. Inspect the newly created folder; this script never deletes anything.' }
$actual = git -C $destPath rev-parse --verify HEAD
if ($LASTEXITCODE -ne 0 -or $actual -ne $expected) { throw 'Restored main does not match the bundle.' }
git -C $destPath fsck --strict
if ($LASTEXITCODE -ne 0) { throw 'Git integrity verification failed.' }
git -C $destPath remote remove origin
if ($LASTEXITCODE -ne 0) { throw 'Failed to remove the bundle-only origin.' }
Write-Host "Restored main ($actual) to $destPath"
git -C $destPath log --oneline -12
if ($LASTEXITCODE -ne 0) { throw 'Could not list the restored history.' }
