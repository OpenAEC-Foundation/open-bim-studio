# SPDX-License-Identifier: MPL-2.0
[CmdletBinding()]
param(
    [ValidateSet('start','build')]
    [string]$Action = 'start',
    [switch]$NoStart,
    [switch]$Example
)
$ErrorActionPreference = 'Stop'
$package = Join-Path $PSScriptRoot 'build\windows-app'
$app = Join-Path $package 'open-bim-studio.exe'

if ($Action -eq 'build') {
    if (-not (Get-Command pwsh -ErrorAction SilentlyContinue)) { throw 'Install PowerShell 7 first.' }
    & pwsh -NoProfile -File "$PSScriptRoot\scripts\build-desktop.ps1"
    if ($LASTEXITCODE) { throw 'Build failed. See the error above.' }
}
if (-not (Test-Path $app)) { throw 'Build first: .\studio.ps1 build' }
if (-not $NoStart) {
    $options = @{ FilePath = $app; WorkingDirectory = $package }
    if ($Example) { $options.ArgumentList = '--example' }
    Start-Process @options
}
