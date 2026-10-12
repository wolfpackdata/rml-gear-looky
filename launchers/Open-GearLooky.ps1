# Build RML Gear Looky, then open dist\index.html in the default browser.
# Usage: .\launchers\Open-GearLooky.ps1 [-Clean] [-Out <dir>]
param(
    [switch]$Clean,
    [string]$Out
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    $buildArgs = @('-m', 'gearlooky', 'build')
    if ($Clean) { $buildArgs += '--clean' }
    if ($Out) { $buildArgs += @('--out', $Out) }
    & python @buildArgs
    if ($LASTEXITCODE -ne 0) { throw "Build failed (exit $LASTEXITCODE) - see the errors above." }

    $dist = if ($Out) { $Out } elseif ($env:GEARLOOKY_OUT) { $env:GEARLOOKY_OUT } else { 'dist' }
    if (-not [System.IO.Path]::IsPathRooted($dist)) { $dist = Join-Path $root $dist }
    Start-Process (Join-Path $dist 'index.html')
}
finally {
    Pop-Location
}
