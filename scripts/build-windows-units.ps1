# SPDX-License-Identifier: MPL-2.0
# Build the native library units for Windows tests and packages.
param(
    [Parameter(Mandatory = $true)] [string] $CompilerTree,
    [Parameter(Mandatory = $true)] [string] $Output,
    [Parameter(Mandatory = $true)] [string] $LibraryDirectory,
    [Parameter(Mandatory = $true)] [string] $KernelObject,
    [Parameter(Mandatory = $true)] [string] $PlatformObject
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path $CompilerTree).Path
$compiler = (Resolve-Path (Join-Path $root 'build/dynlex.exe')).Path
$kernel = (Resolve-Path $KernelObject).Path
$platform = (Resolve-Path $PlatformObject).Path
$tools = Join-Path $env:DYNLEX_WINDOWS_TOOLCHAIN_ROOT 'bin'
New-Item -ItemType Directory -Force $Output, $LibraryDirectory | Out-Null
$outPath = (Resolve-Path $Output).Path
$libraryPath = (Resolve-Path $LibraryDirectory).Path
$savedRoot = $env:DYNLEX_ROOT
$savedCompiler = $env:BIM_DYNLEX_COMPILER
$env:DYNLEX_ROOT = $root
$env:BIM_DYNLEX_COMPILER = $compiler

Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    $entry = Select-String -Path build.sh -Pattern '^library_units="([^"]*)"'
    if (-not $entry) { throw 'build.sh names no library units.' }
    $units = $entry.Matches[0].Groups[1].Value -split ' '
    $seamUnits = @($units | Where-Object { Test-Path "units/$_/UNIT" })
    & python -B tools/unit_seam.py check @seamUnits
    if ($LASTEXITCODE -ne 0) { throw 'The units could not be generated.' }
    foreach ($unit in $units) {
        $object = Join-Path $outPath "obs$unit.o"
        & $compiler "units/$unit/exposed.dl" --emit-object --no-main -O2 -o $object
        if ($LASTEXITCODE -ne 0) { throw "The $unit library failed to compile." }
        # COFF keeps the COMDAT data global. Name duplicated callbacks by
        # unit, which also updates the references to them in this object.
        $symbols = & (Join-Path $tools 'llvm-nm.exe') --format=posix --defined-only --extern-only $object
        if ($LASTEXITCODE -ne 0) { throw "Could not read the $unit library's symbols." }
        $renames = $symbols | ForEach-Object {
            $symbol = $_ -split '\s+'
            if ($symbol[1] -eq 'T' -and -not $symbol[0].Contains("obs$unit")) {
                "$($symbol[0]) __obs_${unit}_$($symbol[0])"
            }
        }
        if ($renames) {
            $renameFile = Join-Path $outPath "obs$unit.renames"
            $renames | Set-Content -Encoding ascii $renameFile
            & (Join-Path $tools 'llvm-objcopy.exe') "--redefine-syms=$renameFile" $object
            if ($LASTEXITCODE -ne 0) { throw "Could not isolate the $unit library's callbacks." }
        }
    }
    # These units can call each other and the kernel. A common archive lets
    # the linker find their members together under each unit's library name.
    $objects = @($units | ForEach-Object { Join-Path $outPath "obs$_.o" }) + @($kernel, $platform)
    $archive = Join-Path $outPath 'libobs-units-objects.a'
    if (Test-Path $archive) { Remove-Item $archive }
    & (Join-Path $tools 'llvm-ar.exe') rcs $archive @objects
    if ($LASTEXITCODE -ne 0) { throw 'Could not archive the library units.' }
    foreach ($unit in $units) {
        Copy-Item -Force $archive (Join-Path $libraryPath "libobs$unit.a")
    }
} finally {
    Pop-Location
    $env:DYNLEX_ROOT = $savedRoot
    $env:BIM_DYNLEX_COMPILER = $savedCompiler
}
