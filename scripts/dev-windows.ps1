# SPDX-License-Identifier: MPL-2.0
# The development loop on native Windows: the toolchain from
# .dynlex-windows.local.ps1 (ignored by git; see scripts/dev-windows.example.ps1),
# the compiler from .dynlex-root.local, then one of:
#
#   scripts/dev-windows.ps1 -Tests evaluate,wall_base      compile, run and compare named tests
#   scripts/dev-windows.ps1 -Kernel                         the kernel library and its seam tests
#   scripts/dev-windows.ps1 -App                            the whole application into build\windows-app
#   scripts/dev-windows.ps1 -Dev                            the development build: compile the application at -O1 into
#                                                           build\windows-dev and start it from the repository root
#                                                           (no checks, no package; add -AppArguments --example if needed)
#
# Tests are found by name in the modules' tests\ directories and under
# kernel\api\tests; the kernel library is built first and linked as "obskernel".
param(
    [string] $Tests = "",
    [switch] $Kernel,
    [switch] $App,
    [switch] $Dev,
    [string[]] $AppArguments = @(),
    [string] $DevOptimization = "O1",
    [string] $Optimization = "O0"
)
# 'Continue', not 'Stop': a compiler diagnostic on stderr must not end the run;
# the setup checks below throw explicitly.
$ErrorActionPreference = 'Continue'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $repo
$local = Join-Path $repo '.dynlex-windows.local.ps1'
if (-not (Test-Path $local)) { throw "Missing .dynlex-windows.local.ps1; copy scripts/dev-windows.example.ps1 to it and fill in the paths." }
. $local
if (-not $env:DYNLEX_WINDOWS_TOOLCHAIN_ROOT) { throw '.dynlex-windows.local.ps1 must set DYNLEX_WINDOWS_TOOLCHAIN_ROOT.' }
$rootFile = Join-Path $repo '.dynlex-root.local'
if (-not (Test-Path $rootFile)) { throw 'Missing .dynlex-root.local: the compiler checkout, one line.' }
$compilerTree = (Get-Content $rootFile -TotalCount 1).Trim()
$compiler = Join-Path $compilerTree 'build\dynlex.exe'
if (-not (Test-Path $compiler)) { throw "Missing compiler: $compiler" }
$toolBin = Join-Path $env:DYNLEX_WINDOWS_TOOLCHAIN_ROOT 'bin'
$dependencyLib = Join-Path $env:DYNLEX_WINDOWS_DEPENDENCY_ROOT 'lib'
$env:PATH = "$toolBin;" + (Join-Path $env:DYNLEX_WINDOWS_DEPENDENCY_ROOT 'bin') + ";$env:PATH"
$out = Join-Path $repo 'build\windows-dev'
New-Item -ItemType Directory -Force $out, (Join-Path $out 'kernel'), 'generated', 'build\shaders' | Out-Null

# The generated files and the shaders, as build.sh generate writes them.
[IO.File]::WriteAllText((Join-Path $repo 'generated\platform.dl'), "import ui/shell/window_style_windows.dl`n")
if (-not (Test-Path 'generated\self_test.dl')) {
    [IO.File]::WriteAllText((Join-Path $repo 'generated\self_test.dl'), "# Written by scripts/dev-windows.ps1: the self-test entry of ui/shell/main.dl.`nfunction run bim app checks:`n    execute:`n        ignore 0`n")
}
& python -B tools\write_version.py --root $repo --out (Join-Path $repo 'generated\version.dl')
& python -B tools\compose_modules.py --root $repo --out (Join-Path $repo 'generated') | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Composing the modules failed.' }
& python -B tools\kernel_client.py --exposed kernel/api/exposed.dl --out kernel/api/client.dl | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Writing the kernel client failed.' }
Copy-Item viewer\shaders\*.spv build\shaders -Force

# The platform shim and the kernel library, linked as obs_platform and obskernel.
$shim = Join-Path $out 'libobs_platform.a'
if (-not (Test-Path $shim) -or (Get-Item 'platform\obs_platform.c').LastWriteTime -gt (Get-Item $shim).LastWriteTime) {
    & "$toolBin\clang-$env:DYNLEX_WINDOWS_TOOLCHAIN_LLVM_VERSION.exe" --target=$env:DYNLEX_WINDOWS_TOOLCHAIN_TARGET -std=c11 -O2 -c platform\obs_platform.c -o (Join-Path $out 'obs_platform.o')
    if ($LASTEXITCODE -ne 0) { throw 'The platform shim does not compile.' }
    & "$toolBin\llvm-ar.exe" rcs $shim (Join-Path $out 'obs_platform.o')
}
$archive = Join-Path $out 'kernel\libobskernel.a'
$kernelNewer = Get-ChildItem kernel -Recurse -Filter '*.dl' | Where-Object { -not (Test-Path $archive) -or $_.LastWriteTime -gt (Get-Item $archive).LastWriteTime } | Select-Object -First 1
if ($Kernel -or $kernelNewer) {
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $diag = & $compiler kernel/api/exposed.dl --emit-object --no-main "-$Optimization" -o (Join-Path $out 'kernel\obskernel.o') 2>&1
    if ($LASTEXITCODE -ne 0 -or ($diag | Out-String).Trim().Length -gt 0) { $diag | Write-Output; throw 'The kernel library does not compile.' }
    & "$toolBin\llvm-ar.exe" rcs $archive (Join-Path $out 'kernel\obskernel.o')
    Write-Output ("kernel library: " + [int]$sw.Elapsed.TotalSeconds + " s")
}
# The library units (units/*/exposed.dl), linked as obsmodel, obsscene and so on,
# as build.sh's build_unit_libraries does. Rebuilt only when their sources change.
& (Join-Path $PSScriptRoot 'build-units-windows.ps1') -Compiler $compiler -ToolBin $toolBin `
    -KernelObject (Join-Path $out 'kernel\obskernel.o') -ShimObject (Join-Path $out 'obs_platform.o') -Output (Join-Path $out 'units')
if ($LASTEXITCODE -ne 0) { throw 'The library units do not build.' }

$env:LIBRARY_PATH = "$out\units;$out\kernel;$out;$dependencyLib"
$env:LIB = $env:LIBRARY_PATH

function Find-Test([string] $name) {
    $found = Get-ChildItem -Path $repo -Recurse -Filter "$name.dl" -File -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -match '[\\/]tests[\\/]' -and $_.FullName -notmatch '[\\/](tools|build|generated)[\\/]' -and $_.FullName -notmatch '[\\/]kernel[\\/](tests|reference)[\\/]' } |
        Select-Object -First 1
    if (-not $found) { throw "No */tests/$name.dl in the repository." }
    $found
}

$names = @()
if ($Tests) { $names += ($Tests -split '[ ,]+') }
if ($Kernel) { $names += 'link', 'mesh_round_trip', 'body_round_trip', 'construction_round_trip', 'wireframe_round_trip' }
$failed = @()
foreach ($name in $names) {
    $source = Find-Test $name
    $program = Join-Path $out "$name.exe"
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $diag = & $compiler $source.FullName "-$Optimization" -o $program 2>&1
    $seconds = [int]$sw.Elapsed.TotalSeconds
    if ($LASTEXITCODE -ne 0 -or ($diag | Out-String).Trim().Length -gt 0) {
        Write-Output "$name DIAG (${seconds}s)"; ($diag | Out-String).Trim() -split "`n" | Select-Object -First 8 | ForEach-Object { Write-Output "  $_" }
        $failed += $name; continue
    }
    $actual = ((& $program | Out-String) -replace "`r`n", "`n").TrimEnd()
    $code = $LASTEXITCODE
    $expectedFile = $source.FullName -replace '\.dl$', '.expected.txt'
    $expected = ((Get-Content -Raw $expectedFile) -replace "`r`n", "`n").TrimEnd()
    if ($code -ne 0 -or $actual -ne $expected) {
        Write-Output "$name FAIL (exit $code, compile ${seconds}s)"; Write-Output '--- actual'; Write-Output $actual; Write-Output '--- expected'; Write-Output $expected
        $failed += $name
    } else {
        Write-Output "$name PASS (compile ${seconds}s)"
    }
}

if ($Dev) {
    # The application, compiled like build.sh dev (-O1) and started from the
    # repository root, where it finds build/shaders, ui/shell/fonts and exchange/import.
    $devApp = Join-Path $out 'open-bim-studio-dev.exe'
    if (Get-Process -Name 'open-bim-studio-dev' -ErrorAction SilentlyContinue) { throw 'Close the running open-bim-studio-dev first: Windows cannot replace a program that is running.' }
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $diag = & $compiler ui/shell/main.dl "-$DevOptimization" -o $devApp 2>&1
    $compileCode = $LASTEXITCODE
    $diag | Set-Content (Join-Path $out 'app.diag')
    # Warnings do not fail the build; only the exit code does.
    if ($diag) { $diag | ForEach-Object { Write-Output $_ } }
    if ($compileCode -ne 0) { throw 'The application does not compile.' }
    Write-Output ("application: " + [int]$sw.Elapsed.TotalSeconds + " s")
    # The compiler copies the DLLs it links beside the program; if it did not, take the ones of an earlier -App build.
    if (-not (Test-Path (Join-Path $out 'glfw3.dll')) -and (Test-Path (Join-Path $repo 'build\windows-app\glfw3.dll'))) {
        Copy-Item (Join-Path $repo 'build\windows-app\*.dll') $out -Force
    }
    # HarfBuzz is added by the text shaper script.
    if (-not (Test-Path (Join-Path $out 'harfbuzz.dll'))) {
        & (Join-Path $PSScriptRoot 'install-text-shaper-windows.ps1') -CompilerTree $compilerTree -Output $out
        if ($LASTEXITCODE -ne 0) { Write-Warning 'The text shaper DLLs could not be installed; Lao text may not shape.' }
    }
    Write-Output "starting $devApp from $repo"
    & $devApp @AppArguments
    Write-Output ("the application ended with exit code " + $LASTEXITCODE)
}
if ($App) {
    & (Join-Path $PSScriptRoot 'build-windows-app.ps1') -CompilerTree $compilerTree -Repo $repo -Output (Join-Path $repo 'build\windows-app')
}
if ($failed.Count -gt 0) { throw ("Failed: " + ($failed -join ', ')) }