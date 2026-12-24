# Windows release candidate workflow

`windows-release.yml` prepares a native x64 Windows compiler, builds the app
from the selected checkout, runs three headless checks, then produces a ZIP
and MSI. It uploads artifacts only; it does not publish a release.

Release candidates use **YYYY.W.N**, selected once by
`tools/release_version.py` from the checkout's tags. Both application workflows
fetch complete tag history and choose the next unused sequence within the
current UTC ISO week. Existing tags and releases are kept; the v0.1 source
asset remains only the compiler bootstrap input.

The application, ZIP, MSI filename and proposed tag share the full version,
for example `2026.44.0` and `v2026.44.0`. MSI's internal ProductVersion uses
`26.44.0` (year minus 2000), preserving ordering across years. Its major and
minor fields are limited to 255 and its update field to 65535
([Microsoft ProductVersion documentation](https://learn.microsoft.com/en-us/windows/win32/msi/productversion)).
Unsupported values fail before compilation or packaging. Explicit legacy
versions remain accepted for reproducing historical packages. Packaging
scripts require Python, already required by the Windows build.

The version helper never creates a tag or publishes a release. Repeated
candidate builds can share a proposed version until its release is tagged;
the build's recorded source commit distinguishes those candidates. A release
must use the proposed tag or provide its explicitly chosen version. The Linux
installer already consumes that version through `BIM_VERSION`.

## Verify signatures before distribution

Run `tools/verify_package_signatures.py` on each signed download, and repeat
on the downloaded files after publication. A nonzero exit means the package
must be withheld. The tool checks only the files supplied to it. It cannot
sign files, publish them or enforce a check on a manual GitHub upload.
Keep the checksums in sync with the final signed bytes.

On Windows use PowerShell 7 and set `OPENAEC_WINDOWS_PUBLISHER` to the full
certificate subject approved by the organisation. Get that value independently
of the files under review. Supply the actual paths for this version.

```powershell
python tools/verify_package_signatures.py --windows-publisher "$env:OPENAEC_WINDOWS_PUBLISHER" Setup.exe Studio.msi Studio-portable.zip
```

The check requires a valid embedded Authenticode signature, an exact publisher
match and a timestamp on the installers and the Studio executable in the ZIP.
The portable ZIP check covers the app executable only. Inspect the remaining
payload and the signed checksum manifest separately.

On Linux use GnuPG and put each detached signature beside its package with
`.asc` appended. The [OpenAEC public key](https://github.com/OpenAEC-Foundation/open-bim-studio/releases/download/v0.1.1/openaec-signing-public-key.asc)
is checked against the primary fingerprint recorded in
[#39](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/39).

```sh
python3 tools/verify_package_signatures.py --linux-key openaec-signing-public-key.asc Studio-linux-x64.tar.gz Studio-linux-arm64.tar.gz
```

Verification uses a disposable keyring and does not fetch keys. A replacement
release key requires independent confirmation and a reviewed pin update.

## Run prerequisites

1. Use the consolidated `main` source, which includes the Windows port and current Linux UI.
   The default `required_ancestor` is `fb36c86`; the workflow refuses a source
   ref without that commit. This prevents shipping the old app bundled in the
   compiler-source snapshot. Resolve port changes in loading, file dialogs,
   runtime paths, theme setup and the platform C shim, not just installer files.
2. Include these CI files and the updated packaging script in that merged ref.
3. Copy `ci/windows-release.yml` to `.github/workflows/windows-release.yml`
   on a branch permitted to host workflows. Repository credentials need
   permission to write workflows. `source_ref` identifies the merged commit.
   Pushes trigger only on `main`; without dispatch
   inputs the source is `github.sha` and the required ancestor is `fb36c86`.
4. The v0.1 release asset `Open-BIM-Studio-0.1-source.tar.gz` must be accessible
   to the workflow token. Its SHA-256 must equal
   `086aa0704607372473f0604a6f9bdd7143589cea9b18f3d3a65e1705b3efbf5a`
   before extraction. It supplies compiler/CAD sources and fallback fonts;
   the selected checkout replaces the application and library overlay before
   app compilation. Compiler patches are applied only after `git apply --check`;
   an exact reverse-check accepts patches already in the snapshot. A missing
   asset, hash mismatch or patch that passes neither check fails the job.
5. Dispatch on GitHub's native Windows runner. The initial LLVM build has a
   six-hour ceiling; its duration and memory requirement have not been measured.

The old compiler-only workflow is manual-only; main uses the application workflow. The release candidate
workflow caches dependency toolchains, stages the compiler, builds the platform
bridge using the same llvm-mingw target, and requires WiX packaging to succeed.
It records the actual application commit and package SHA-256 hashes. Diagnostic
files are uploaded after an app/test failure. The package remains unsigned.

WiX 3.14.1 is fetched from its [official fixed release](https://github.com/wixtoolset/wix3/releases/tag/wix3141rtm).
The existing authoring uses the [Heat/Candle/Light tools](https://docs.firegiant.com/wix3/overview/alltools/).
No WSL launcher, Linux executable or placeholder executable is packaged.

## Verification performed and still required

Performed locally: YAML parsing, patch whitespace checks, official GitHub API
confirmation of `actions/checkout@v7`, `actions/cache@v6` and
`actions/upload-artifact@v7` tags, read-only review of
compiler installation environment and native packaging paths. `install.ps1`
writes target/root/dependency root/architecture/LLVM version to `GITHUB_ENV`;
a separate workflow step verifies persistence and the x64 target before the
compiler build. No local compiler
or app build was started. PowerShell was unavailable for syntax/runtime checks.

Still required before public release:

- Run this workflow on the consolidated commit.
- Confirm the three headless checks and application compile emit no diagnostics.
- Inspect dependency DLLs and try ZIP startup on a clean Windows machine with a
  Vulkan driver (CI headless checks cannot prove interactive rendering).
- Install the MSI, use its Start menu entry, open/save/reopen a model, verify
  file dialogs, fonts, shaders, selection and the recent UI. Test uninstall and
  upgrade. A successful compiler-only artifact is not an application release.
- Keep the Linux artifact separate and identify its source commit independently;
  this Windows workflow does not build Linux.

The new workflow is configuration awaiting Windows execution, not evidence of a
successful Windows build. The plate-opening core is integrated; its GUI remains incomplete.

The first native run stopped before dependency installation because Windows
checkout converted patch files to CRLF, while the verified tarball contains LF
sources. `.gitattributes` now keeps the compiler patches at LF. Reproduced
locally without compiling: the exact verified snapshot passes the LF local
patch reverse-check, and the shader/library patches pass forward-checks; a
CRLF copy of the local patch fails its reverse-check.

The second native run completed dependency installation, then exposed that the
slim llvm-mingw tree contains `clang-22.exe` (version from the persisted LLVM
metadata), not `clang.exe`. Preflight and bridge compilation now use that
versioned executable. Dependency and LLVM caches are restored separately and
saved immediately after successful installation/compiler build respectively;
a later application or MSI failure does not discard completed toolchains.
The staged compiler artifact is also uploaded before the application build.

The third native run (42992c6) built and staged the compiler and passed the
three headless checks; the application compile then failed without a
diagnostic. Reproduced locally on Windows 11 with that run's compiler
artifact and the app at 52093c5: the compiler ended with
STATUS_STACK_OVERFLOW (0xC00000FD) after about five minutes. Its PE header
reserves the Windows default of 1 MiB of stack. In a copy with 512 MiB
reserved, compilation reached the link, which failed on `-l:libz.so.1`
(the zlib calls of the binary IfcX file). `dynlex-windows-compiler-stack.patch`
now sets that reserve when the compiler is linked; the library-name patch
maps zlib to the vcpkg package's `z`, whose import library
`build-windows-app.ps1` puts on the link path. With both changes made by hand
locally, the `-O2` application compile took 596 s without diagnostics and the
program opened the example building. Measured peak working set of the
compiler on the overflowing run: 5.0 GB. No CI run has confirmed these
changes yet.

## The v0.1 source snapshot

The snapshot `Open-BIM-Studio-0.1-source.tar.gz` of release v0.1 carries its own
`BUILD-SNAPSHOT.txt`: application sources at this repository's commit
`2942813`, compiler sources at a local DynLex fork commit `02fbe6a` that is on
no pushed branch (its `src/cpp` matches the pushed `42a88886` of 2026-09-24
outside the files the seven patches touch, verified on 2026-10-27 by a directory
digest), plus a staged `lib/` of 140 kernel files from a local worktree that
differs from both the port and this repository's `kernel/`. Since the
restructuring of 2026-10-27 the workflows build only the compiler from the
snapshot and take the kernel and the application from this repository; stage 3
of the restructuring replaces the snapshot by a pinned commit of the fork's
`master`.
