[CmdletBinding(SupportsShouldProcess=$true)]
param(
    [Parameter(Mandatory=$true)]
    [ValidatePattern('^[0-9]{10,24}$')]
    [string]$PluginId,
    [Parameter(Mandatory=$true)]
    [string]$Destination
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$dest = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination)
if (Test-Path -LiteralPath $dest) { throw 'Destination already exists. Choose a new local folder.' }
$parent = [System.IO.Path]::GetDirectoryName($dest)
if (-not (Test-Path -LiteralPath $parent -PathType Container)) { throw 'Destination parent must exist.' }
$manifest = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'manifest.template.json') | ConvertFrom-Json
$manifest.id = $PluginId
$source = @('main.js', 'ui.html')
foreach ($item in $source) {
    if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot $item) -PathType Leaf)) { throw "Missing $item" }
}
if ($PSCmdlet.ShouldProcess($dest, 'Create a new local Figma development plugin folder')) {
    [System.IO.Directory]::CreateDirectory($dest) | Out-Null
    foreach ($item in $source) {
        [System.IO.File]::Copy((Join-Path $PSScriptRoot $item), (Join-Path $dest $item), $false)
    }
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText((Join-Path $dest 'manifest.json'), ($manifest | ConvertTo-Json -Depth 10), $utf8)
    Write-Output (Join-Path $dest 'manifest.json')
}
