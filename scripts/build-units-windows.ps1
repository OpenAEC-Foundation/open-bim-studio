# SPDX-License-Identifier: MPL-2.0
# Builds the library units (units/NAME/exposed.dl) on native Windows, the way
# build.sh's build_unit_libraries does on Linux. Each unit is compiled to an
# object whose only global symbols are its own obsNAME functions; all unit
# objects, the kernel object and the platform shim go into one archive, which
# is installed as libobsNAME.a for every unit, so a program that names
# "obsmodel", "obsscene" and so on finds them through LIBRARY_PATH.
#
#   scripts/build-units-windows.ps1 -Compiler <dynlex.exe> -ToolBin <llvm-mingw bin>
#       -KernelObject <obskernel.o> -ShimObject <obs_platform.o> -Output <folder>
#
# Called by scripts/dev-windows.ps1 and scripts/build-windows-app.ps1; it exits
# with 1 when a step fails, and callers check $LASTEXITCODE. Put <folder> on
# LIBRARY_PATH afterwards. A unit is recompiled only when the digest of its
# import closure, the compiler or the flags changed.
#
# Trimming a unit's global symbols needs llvm-nm and llvm-objcopy. The slim
# llvm-mingw tree keeps only clang, llvm-ar and lld, so they are looked for in
# ToolBin, in the folder named by DYNLEX_LLVM_BIN, on PATH, and in the compiler
# checkout's own LLVM build (.cache\llvm-toolchain). Without them the units
# keep all their global symbols; a symbol that two units define can then fail
# at link.
param(
    [Parameter(Mandatory = $true)] [string] $Compiler,
    [Parameter(Mandatory = $true)] [string] $ToolBin,
    [Parameter(Mandatory = $true)] [string] $KernelObject,
    [Parameter(Mandatory = $true)] [string] $ShimObject,
    [Parameter(Mandatory = $true)] [string] $Output
)
$ErrorActionPreference = 'Continue'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path

function Find-LlvmTool([string] $name) {
    $candidates = @((Join-Path $ToolBin $name))
    if ($env:DYNLEX_LLVM_BIN) { $candidates += (Join-Path $env:DYNLEX_LLVM_BIN $name) }
    foreach ($candidate in $candidates) { if (Test-Path $candidate) { return $candidate } }
    $onPath = Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($onPath) { return $onPath.Source }
    $tree = Split-Path (Split-Path $Compiler -Parent) -Parent
    $cache = Join-Path $tree '.cache\llvm-toolchain'
    if (Test-Path $cache) {
        $hit = Get-ChildItem $cache -Recurse -Filter $name -File -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($hit) { return $hit.FullName }
    }
    return $null
}

$failed = $false
Push-Location $repo
try {
    foreach ($file in $Compiler, $KernelObject, $ShimObject) {
        if (-not (Test-Path $file)) { throw "Missing: $file (build the kernel library and the platform shim first)." }
    }
    New-Item -ItemType Directory -Force $Output | Out-Null
    $Output = (Resolve-Path $Output).Path

    # The unit names come from build.sh, so a new unit needs no change here.
    $found = Select-String -Path build.sh -Pattern '^library_units="([^"]+)"' | Select-Object -First 1
    if (-not $found) { throw 'build.sh names no library_units.' }
    $units = @($found.Matches[0].Groups[1].Value -split '\s+' | Where-Object { $_ })

    $info = Get-Item $Compiler
    $compilerKey = "compiler:$($info.Length):$($info.LastWriteTimeUtc.Ticks)"
    $toolsLooked = $false
    $nm = $null
    $objcopy = $null

    foreach ($unit in $units) {
        if (Test-Path "units/$unit/UNIT") {
            # A generated seam is written again when the unit's files or their callers changed.
            & python -B tools\unit_seam.py check $unit
            if ($LASTEXITCODE -ne 0) { throw "The $unit seam cannot be written." }
        } else {
            & python -B tools\kernel_client.py --library "obs$unit" --import lib/std.dl --exposed "units/$unit/exposed.dl" --out "units/$unit/client.dl" | Out-Null
            if ($LASTEXITCODE -ne 0) { throw "Writing the $unit client failed." }
        }

        $digest = (& python -B tools\import_closure.py digest "units/$unit/exposed.dl" --extra $compilerKey 'flags:-O2' 'globals:obs-only' | Out-String).Trim()
        if ($LASTEXITCODE -ne 0 -or -not $digest) { throw "Could not digest the $unit unit." }

        $object = Join-Path $Output "obs$unit.o"
        $digestFile = Join-Path $Output "obs$unit.digest"
        $symbols = Join-Path $Output "obs$unit.symbols"
        $previous = if (Test-Path $digestFile) { (Get-Content -Raw $digestFile).Trim() } else { '' }
        if ((Test-Path $object) -and $previous -eq $digest) { continue }

        if (-not $toolsLooked) {
            $toolsLooked = $true
            $nm = Find-LlvmTool 'llvm-nm.exe'
            $objcopy = Find-LlvmTool 'llvm-objcopy.exe'
            if ($nm -and $objcopy) {
                Write-Output "symbol tools: $nm, $objcopy"
            } else {
                Write-Warning 'llvm-nm.exe and llvm-objcopy.exe not found: the units keep all their global symbols. Set DYNLEX_LLVM_BIN to a folder holding them if linking reports a symbol defined twice.'
            }
        }

        $sw = [Diagnostics.Stopwatch]::StartNew()
        $diag = & $Compiler "units/$unit/exposed.dl" --emit-object --no-main -O2 -o $object 2>&1
        if ($LASTEXITCODE -ne 0 -or ($diag | Out-String).Trim().Length -gt 0) {
            ($diag | Out-String).Trim() -split "`n" | Select-Object -First 20 | ForEach-Object { Write-Output $_ }
            throw "The $unit library does not compile."
        }
        if ($nm -and $objcopy) {
            # Only the unit's own exposed functions stay global: an exposed function of
            # shared source (the GLFW callbacks, say) would otherwise be defined twice at link.
            $names = @(& $nm --defined-only -g $object | ForEach-Object { ($_ -split ' ')[-1] } | Where-Object { $_ -match "obs$unit" })
            [IO.File]::WriteAllLines($symbols, [string[]]$names)
            & $objcopy "--keep-global-symbols=$symbols" $object
            if ($LASTEXITCODE -ne 0) { throw "Could not localise the $unit library's symbols." }
        }
        Set-Content -Path $digestFile -Value $digest -Encoding ASCII
        Write-Output ("$unit library: " + [int]$sw.Elapsed.TotalSeconds + " s")
    }

    # The native libraries the units call (Vulkan, GLFW, FreeType, zlib, PNG). The
    # compiler links only the libraries a program names, and a test that never
    # names Vulkan would not link obsgpu.o. build.sh puts them in an AS_NEEDED
    # linker group on Linux; here their import libraries are merged into the
    # units archive, whose members the linker takes only when a symbol needs them.
    $natives = @()
    foreach ($unit in $units) {
        $closure = @(& python -B tools\import_closure.py files "units/$unit/exposed.dl" | Where-Object { $_ -and -not $_.StartsWith('<') })
        if ($closure.Count -gt 0) {
            $natives += @(Select-String -Path $closure -Pattern '@intrinsic\("(?:variadic )?call", "([^"]+)"' -AllMatches -ErrorAction SilentlyContinue |
                ForEach-Object { $_.Matches } | ForEach-Object { $_.Groups[1].Value })
        }
    }
    $natives = @($natives | Where-Object { $_ -notmatch '^(libc|obs.*|dwmapi|user32|dynlex_graphics)$' } | Sort-Object -Unique)
    $nativeDirs = @()
    if ($env:DYNLEX_WINDOWS_DEPENDENCY_ROOT) { $nativeDirs += (Join-Path $env:DYNLEX_WINDOWS_DEPENDENCY_ROOT 'lib') }
    if ($env:DYNLEX_WINDOWS_TOOLCHAIN_ROOT) {
        $nativeDirs += (Join-Path $env:DYNLEX_WINDOWS_TOOLCHAIN_ROOT "$($env:DYNLEX_WINDOWS_TOOLCHAIN_TARGET)\lib")
        $nativeDirs += (Join-Path $env:DYNLEX_WINDOWS_TOOLCHAIN_ROOT 'lib')
    }
    $nativeDirs = @($nativeDirs | Where-Object { Test-Path $_ })
    $nativeFiles = @()
    foreach ($name in $natives) {
        # The names the compiler gives the linker on Windows (nativeLibraries.cpp).
        $lib = switch ($name) { 'glfw' { 'glfw3dll' } 'vulkan' { 'vulkan-1' } ':libz.so.1' { 'z' } ':libpng16.so.16' { 'libpng16' } default { $name } }
        if ($lib.StartsWith(':')) { Write-Warning "Native library '$name' has no Windows name here; skipped."; continue }
        $hit = $null
        foreach ($dir in $nativeDirs) {
            foreach ($file in "lib$lib.dll.a", "lib$lib.a", "$lib.lib", "lib$lib.lib") {
                $candidate = Join-Path $dir $file
                if (Test-Path $candidate) { $hit = $candidate; break }
            }
            if ($hit) { break }
        }
        if ($hit) { $nativeFiles += $hit } else { Write-Warning "No library file for native library '$name' (looked for $lib in: $($nativeDirs -join '; '))." }
    }
    $nativeFiles = @($nativeFiles | Select-Object -Unique)
    Write-Output ("native libraries merged: " + (($nativeFiles | ForEach-Object { Split-Path $_ -Leaf }) -join ', '))

    # Units call each other both ways, the kernel library and the platform shim,
    # so all of them go into one archive that every libobsNAME.a copies. An
    # llvm-ar MRI script builds it, so the native libraries can be merged in.
    $archive = Join-Path $Output 'libobs-units-objects.a'
    Remove-Item -Force $archive -ErrorAction SilentlyContinue
    $objects = @($units | ForEach-Object { Join-Path $Output "obs$_.o" }) + $KernelObject + $ShimObject
    $mri = @("CREATE $archive") + @($objects | ForEach-Object { "ADDMOD $_" }) + @($nativeFiles | ForEach-Object { "ADDLIB $_" }) + @('SAVE', 'END')
    $mriFile = Join-Path $Output 'units-archive.mri'
    [IO.File]::WriteAllText($mriFile, (($mri -join "`n") + "`n"), [Text.Encoding]::ASCII)
    $process = Start-Process -FilePath "$ToolBin\llvm-ar.exe" -ArgumentList '-M' -RedirectStandardInput $mriFile `
        -RedirectStandardOutput "$mriFile.out" -RedirectStandardError "$mriFile.err" -NoNewWindow -Wait -PassThru
    if ($process.ExitCode -ne 0 -or -not (Test-Path $archive)) {
        Get-Content "$mriFile.err", "$mriFile.out" -ErrorAction SilentlyContinue | Select-Object -First 20 | ForEach-Object { Write-Output $_ }
        throw 'Could not archive the library units.'
    }
    foreach ($unit in $units) { Copy-Item -Force $archive (Join-Path $Output "libobs$unit.a") }
    Write-Output ("library units ready: " + ($units -join ', '))
} catch {
    Write-Host ("ERROR: " + $_.Exception.Message) -ForegroundColor Red
    $failed = $true
} finally {
    Pop-Location
}
if ($failed) { exit 1 }
exit 0
