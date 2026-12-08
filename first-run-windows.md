# Running Open BIM Studio for the first time (Windows)

Open BIM Studio is a native desktop app written in DynLex. There is no `npm install`
and no server: you build the DynLex compiler once, then use it to build and start the app.

## What you need

| Item | Notes |
|---|---|
| Windows 10/11 with `winget` | Comes with "App Installer" |
| Git for Windows | Provides Git Bash at `C:\Program Files\Git\bin\bash.exe` |
| PowerShell 7 (`pwsh`) | Windows PowerShell 5.1 fails with an `OSArchitecture` error |
| Disk space and time | The compiler build also builds LLVM: expect hours and tens of GB |
| RAM | Several GB per compile; run one build at a time |
| GPU with Vulkan drivers | Needed to open the app window |

## 1. Install PowerShell 7

In any PowerShell window:

```powershell
winget install --id Microsoft.PowerShell --source winget
```

Close the window and start **PowerShell 7** from the Start menu (or run `pwsh`).
Use this window for every step below.

If scripts are blocked, run once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## 2. Clone the two repositories

```powershell
cd C:\Users\<you>\source\repos
git clone https://github.com/OpenAEC-Foundation/open-bim-studio.git
git clone -b codex/cadkernel-port https://github.com/OpenAEC-Foundation/dynlex.git
```

The app only builds with the `codex/cadkernel-port` branch of `dynlex`.
`dynlex-cadkernel` is a different repository (test fixtures) and has no compiler.

## 3. Install the DynLex build dependencies

```powershell
cd C:\Users\<you>\source\repos\dynlex
.\scripts\install.ps1
```

This installs Visual Studio C++ Build Tools, LLVM/Clang, CMake and the libraries
(GLFW, Vulkan, FreeType, nlohmann_json), and downloads the toolchain into `dynlex\.cache`.

The settings it creates only exist in **this** PowerShell window. If you close it,
run `.\scripts\install.ps1` again before step 5 (it is fast the second time).

## 4. Apply Open BIM Studio's compiler patches

The app needs six patches on top of `codex/cadkernel-port` (its Windows CI applies the same ones).
Without them the kernel build fails with `FATAL: compiler bug: cached class instantiation request refers to a missing instantiation`.
In Git Bash:

```sh
cd /c/Users/<you>/source/repos/dynlex
for n in dynlex-compiler-local dynlex-pattern-reference-index dynlex-pattern-precedence-families dynlex-shader-extensions dynlex-windows-library-names dynlex-windows-compiler-stack; do git apply -p1 --whitespace=nowarn ../open-bim-studio/patches/$n.patch; done
```

## 5. Build the DynLex compiler

In the same window:

```powershell
& "C:\Program Files\Git\bin\bash.exe" ./scripts/build.sh
```

`bash` is not on PowerShell's PATH, so call Git Bash by its full path.
This step takes hours. It is done when `dynlex\build\dynlex.exe` exists.

## 6. Point Open BIM Studio at the compiler

**a. Compiler path.** In Git Bash (not PowerShell, whose `echo` writes UTF-16):

```sh
cd /c/Users/<you>/source/repos/open-bim-studio
printf '%s\n' "C:/Users/<you>/source/repos/dynlex" > .dynlex-root.local
cp scripts/dev-windows.example.ps1 .dynlex-windows.local.ps1
```

**b. Toolchain paths.** Edit `.dynlex-windows.local.ps1`:

```powershell
$fork = 'C:/Users/<you>/source/repos/dynlex'
$env:DYNLEX_WINDOWS_TOOLCHAIN_ROOT = "$fork\.cache\llvm-mingw\20260616-ucrt-x86_64"
$env:DYNLEX_WINDOWS_TOOLCHAIN_TARGET = 'x86_64-w64-mingw32'
$env:DYNLEX_WINDOWS_TOOLCHAIN_LLVM_VERSION = '22'
$env:DYNLEX_WINDOWS_DEPENDENCY_ROOT = "$fork\.cache\vcpkg-installed\<hash>\x64-windows-static-crt"
```

- `<hash>` is the folder name inside `dynlex\.cache\vcpkg-installed\`.
- Check the `llvm-mingw\...` folder name matches the one in `dynlex\.cache\llvm-mingw\`.

Use the `C:/...` form in `.dynlex-root.local`: `dev-windows.ps1` turns `/c/...` into `\c\...` and cannot find the compiler. Both files are ignored by Git.

## 7. Build and start the app

In PowerShell 7:

```powershell
cd C:\Users\<you>\source\repos\open-bim-studio
.\scripts\dev-windows.ps1 -App
```

The app is built into `build\windows-app`. Start the `.exe` in that folder or use the command `.\build\windows-app\open-bim-studio.exe` after the build is complete (make sure you have the right route to the open bim studio folder the route should look like this `C:\Users\<you>\source\repos\open-bim-studio`).

## Troubleshooting

| Error | Cause and fix |
|---|---|
| `npm install` fails | Not a Node project; skip it |
| `.\scripts\install.ps1` is not recognized | Wrong folder (e.g. `dynlex-cadkernel`); `cd` into `dynlex` |
| `The property 'OSArchitecture' cannot be found` | Running Windows PowerShell 5.1; use PowerShell 7 (step 1) |
| `bash` is not recognized | Use `& "C:\Program Files\Git\bin\bash.exe" ...` |
| `Run scripts/install.ps1 before building DynLex on Windows` | New window; rerun `install.ps1` in it, then build |
| `DynLex checkout must be a nonempty absolute path` | `.dynlex-root.local` is empty, relative or UTF-16; recreate it as in step 6a |
| `Missing compiler: \c\Users\...\dynlex.exe` | `.dynlex-root.local` uses `/c/...`; write `C:/Users/<you>/source/repos/dynlex` instead |
| `Missing compiler: C:\...\dynlex.exe` | Step 5 has not finished or failed |
| `FATAL: compiler bug: cached class instantiation request ...` | Compiler built without the patches; do step 4, then rebuild (step 5) |
| `winget failed to install package 'Kitware.CMake'` | Run `install.ps1` yourself in an interactive PowerShell 7 window |
| `cd : Cannot find path ...\:\Users\...` | Typo: the path must start with `C:\` |
