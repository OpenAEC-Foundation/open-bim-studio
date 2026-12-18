# SPDX-License-Identifier: MPL-2.0
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
Set-Location $repo
$app = Join-Path $repo 'build\desktop-native-win32\package\bin\open-bim-studio.exe'
if ($PSVersionTable.PSVersion.Major -lt 7) { throw 'Use PowerShell 7: pwsh -File .\studio.ps1 build' }
foreach ($tool in 'git','python','pwsh') {
    if (-not (Get-Command $tool -CommandType Application -ErrorAction SilentlyContinue)) {
        throw "Install $tool first. See README.md."
    }
}
$pin = '8df7b7292433046ad2126b4aabd5751ab9ce5204'
$short = $pin.Substring(0,8)
$cache = Join-Path $repo 'build'
$tree = Join-Path $cache "dynlex-$short"
$sibling = Join-Path (Split-Path $repo) 'dynlex'
$installed = Join-Path $cache "dynlex-windows-x64-$short\bin\dynlex.exe"
$bash = Join-Path (Split-Path (Split-Path (Get-Command git.exe).Source)) 'bin\bash.exe'

# Reuse a matching checkout. Never switch or update a user's other branch.
if (Test-Path "$sibling\.git") {
    $revision = git -C $sibling rev-parse HEAD
    if ($LASTEXITCODE -eq 0 -and $revision -eq $pin) { $tree = $sibling }
}
$compiler = Join-Path $tree 'build\dynlex.exe'
if (Test-Path $installed) { $compiler = $installed }
$deps = $tree
if ($compiler -eq $installed -and (Test-Path "$sibling\.cache\vcpkg\2026.04.27\vcpkg.exe")) {
    $deps = $sibling
}
$tools = "$deps\.cache\llvm-mingw\20260616-ucrt-x86_64"
$libs = "$deps\.cache\vcpkg-installed\56bb2411609227288b70117ead2c47585ba07713\x64-windows-static-crt"
if ((Test-Path $compiler) -and (Test-Path "$tools\bin\cc.exe") -and
    (Test-Path "$libs\bin\glfw3.dll") -and (Test-Path "$deps\.cache\vcpkg\2026.04.27\vcpkg.exe")) {
    $env:DYNLEX_WINDOWS_TOOLCHAIN_ROOT = $tools
    $env:DYNLEX_WINDOWS_DEPENDENCY_ROOT = $libs
} else {
    if (-not (Test-Path $bash)) { throw 'Install Git for Windows with Git Bash.' }
    if (-not (Test-Path $tree)) {
        git clone --no-checkout https://github.com/OpenAEC-Foundation/dynlex.git $tree
        if ($LASTEXITCODE) { throw 'DynLex download failed.' }
        git -C $tree checkout --detach $pin
        if ($LASTEXITCODE) { throw 'DynLex checkout failed.' }
    }
    if ((git -C $tree rev-parse HEAD) -ne $pin) { throw "Expected DynLex $short in $tree" }
    Push-Location $tree
    try {
        git -c 'url.https://github.com/.insteadOf=git@github.com:' submodule update --init --recursive
        if ($LASTEXITCODE) { throw 'DynLex submodules failed.' }
        Write-Host 'Preparing Windows build tools...'
        & .\scripts\install.ps1
        if (-not $env:DYNLEX_WINDOWS_DEPENDENCY_ROOT -or -not $env:DYNLEX_WINDOWS_TOOLCHAIN_ROOT) {
            throw 'DynLex setup failed.'
        }
        $deps = $tree
        if (-not (Test-Path $compiler)) {
            Write-Host 'Building DynLex. The first build can take a long time.'
            & $bash ./scripts/build.sh --release
            if ($LASTEXITCODE) { throw 'DynLex build failed.' }
        }
    } finally { Pop-Location }
}
$env:OBS_DEPENDENCY_TREE = $deps
$env:PATH = "$env:DYNLEX_WINDOWS_TOOLCHAIN_ROOT\bin;$env:DYNLEX_WINDOWS_DEPENDENCY_ROOT\bin;$env:PATH"
if (Test-Path "$env:ProgramFiles\LLVM\bin\llvm-nm.exe") {
    $env:PATH = "$env:ProgramFiles\LLVM\bin;$env:PATH"
}
foreach ($tool in 'llvm-nm','llvm-objcopy') {
    if (-not (Get-Command $tool -CommandType Application -ErrorAction SilentlyContinue)) {
        throw "Missing $tool. Install LLVM with winget install --id LLVM.LLVM and reopen PowerShell."
    }
}
Write-Host "Building Open BIM Studio with $compiler"
& python -B "$repo\tools\portable_build.py" $compiler
if ($LASTEXITCODE -or -not (Test-Path $app)) { throw 'Studio build failed.' }
& "$PSScriptRoot\publish-desktop.ps1" -Package (Join-Path $repo 'build\desktop-native-win32\package')
