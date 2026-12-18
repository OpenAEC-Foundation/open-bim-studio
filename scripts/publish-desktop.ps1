# SPDX-License-Identifier: MPL-2.0
param([Parameter(Mandatory)][string]$Package)
$ErrorActionPreference = 'Stop'
$out = Join-Path (Split-Path $PSScriptRoot) 'build\windows-app'
$exe = Join-Path $out 'open-bim-studio.exe'
foreach ($resource in 'bin\open-bim-studio.exe','fonts\osifont.ttf','shaders\screen_vertex.spv',
                      'icons\ui-icons.txt','localisation\messages\nl.json','import','licenses') {
    if (-not (Test-Path -LiteralPath (Join-Path $Package $resource))) { throw "Missing $resource" }
}
if (Get-Process -Name open-bim-studio -ErrorAction SilentlyContinue | Where-Object Path -eq $exe) {
    throw 'Close Open BIM Studio before rebuilding.'
}
New-Item -ItemType Directory -Force -Path $out | Out-Null
foreach ($folder in 'fonts','shaders','icons','localisation','import','licenses') {
    Copy-Item -LiteralPath (Join-Path $Package $folder) -Destination $out -Recurse -Force
}
Copy-Item -Path "$Package\bin\*.dll" -Destination $out -Force
if (Test-Path "$Package\LICENSE") { Copy-Item "$Package\LICENSE" $out -Force }
Copy-Item -LiteralPath "$Package\bin\open-bim-studio.exe" -Destination $exe -Force
& $exe --self-test
if ($LASTEXITCODE) { throw "Startup check failed ($LASTEXITCODE)." }
Write-Host "Ready: $exe"
