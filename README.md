**English** · [Nederlands](README.nl.md)

<div align="center">

# Open BIM Studio

**Native BIM modelling, parametric components and model-based drawings, built on its own CAD kernel in DynLex.**

[![Release](https://img.shields.io/github/v/release/majd652/open-bim-studio?include_prereleases&label=preview&color=D97706)](https://github.com/majd652/open-bim-studio/releases)
[![Windows release](https://github.com/majd652/open-bim-studio/actions/workflows/windows-release.yml/badge.svg)](https://github.com/majd652/open-bim-studio/actions/workflows/windows-release.yml)
[![License: MPL-2.0](https://img.shields.io/badge/license-MPL--2.0-blue)](#license)

### [Download the app](#download) · [PowerShell](#windows-in-powershell) · [GitHub Actions](#build-manually-on-github)

![The example building in the 3D view: two storeys of layered walls with windows on piles, the grid, and a small plan inset](docs/images/readme/hero.png)

</div>

Open BIM Studio is an [OpenAEC Foundation](https://github.com/OpenAEC-Foundation) application for creating and editing building models. You model walls, floors, roofs, columns, beams, piles, reinforcement and steel connections, inspect them in 2D and 3D, and develop plans, elevations, schedules and sheets from the same model.

Open BIM Studio runs on Windows and Linux with Vulkan and GLFW. The application and its CAD kernel are written in [DynLex](docs/notes/dynlex-guide.md).

> **Development preview.** `main` is the shared development baseline, not a production release. Features and file formats are still evolving. A successful compiler build does not establish that the app, the installer or every modelling workflow has been tested.

<!-- downloads -->
[Windows x64 (.zip)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-Windows-x64.zip) · [Linux x64 (.tar.gz)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-Linux-x64.tar.gz) · [macOS Intel (.tar.gz)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-macOS-Intel.tar.gz)
<!-- /downloads -->

## Windows in PowerShell

Open PowerShell in the `open-bim-studio` folder. Close the app before rebuilding.

| Task | Command |
|---|---|
| Build and open | `.\studio.ps1 build` |
| Open again | `.\studio.ps1` |
| Build the .exe only | `.\studio.ps1 build -NoStart` |
| Open the example building | `.\studio.ps1 -Example` |

You can also double-click **`build\windows-app\open-bim-studio.exe`**. Keep the DLLs, shaders and fonts beside it. To use the app on another PC, extract the entire `build\desktop-native-win32\Open-BIM-Studio.zip` there and open `bin\open-bim-studio.exe`.

**First build on a new PC** — Install Git for Windows, Python 3.12 and PowerShell 7. The command fetches DynLex if needed and starts build tool installation using WinGet. This may require administrator approval and take a long time. To try the app without building, use the [Windows download](#download).

## Build manually on GitHub

1. Sign in and open [Desktop previews](https://github.com/majd652/open-bim-studio/actions/workflows/desktop-previews.yml). Starting a build requires write access.
2. Click **Run workflow**, choose `main` and select **Windows**, **Linux**, **macOS** (Intel) or **All**. Click **Run workflow** again.
3. Open the successful run. Under **Artifacts**, download the package for your system and extract it.
4. On Windows, also extract the inner `Open-BIM-Studio.zip`. Open `bin\open-bim-studio.exe` and keep the other files alongside it.

For an MSI and portable ZIP, choose [Windows app](https://github.com/majd652/open-bim-studio/actions/workflows/windows-app.yml) and click **Run workflow**. Pushes do not start builds. To download an existing build, use the links below.

The first macOS build populates the DynLex cache. Subsequent builds with the same compiler and build environment can skip **Compile DynLex** after validation. The workflow still installs libraries and builds Studio.

### Release a new Windows build

1. In **Desktop previews → Run workflow**, select `main` and **Windows**. Check **Prepare a draft prerelease** before starting. Leave it unchecked for a test build.
2. After a successful build, open the draft under [Releases](https://github.com/majd652/open-bim-studio/releases). Extract the Windows ZIP and test `bin\open-bim-studio.exe`.
3. Verify the version and click **Publish release**. [Refresh README downloads](https://github.com/majd652/open-bim-studio/actions/workflows/release-links.yml) then updates both READMEs on `main`. Each platform keeps its most recently published package and matching checksum. After editing release assets, run that workflow manually to refresh the links without starting a build.

## Download

Choose your system. No GitHub account is needed. These are unsigned previews. Test with a copy of your project.

<!-- downloads -->
[Windows x64 (.zip)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-Windows-x64.zip) · [Linux x64 (.tar.gz)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-Linux-x64.tar.gz) · [macOS Intel (.tar.gz)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-macOS-Intel.tar.gz)
<!-- /downloads -->

<!-- checksums -->
[SHA256 Windows](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/SHA256SUMS.txt) · [SHA256 Linux](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/SHA256SUMS.txt) · [SHA256 macOS](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/SHA256SUMS.txt) · [Releases](https://github.com/majd652/open-bim-studio/releases)
<!-- /checksums -->

### Windows 10/11 x64

1. Download the **Windows x64** ZIP above. In File Explorer, right-click it and select **Extract All**.
2. Open the extracted folder and then `bin`.
3. Double-click **`open-bim-studio.exe`**. Keep the DLLs and resource folders together. A Vulkan driver is required.

### Linux x86-64 · Ubuntu 24.04

Download the Linux archive above. Open a terminal in your download folder. Use X11 or XWayland with Vulkan. The first two commands install runtime packages if needed on Ubuntu.

~~~sh
sudo apt update
sudo apt install libglfw3 libvulkan1 libfreetype6 libpng16-16t64 libharfbuzz0b zlib1g libx11-6
mkdir Studio
tar -xzf Open-BIM-Studio-Linux-x64.tar.gz -C Studio
cd Studio
./bin/open-bim-studio --example
~~~

For a normal start, run `./bin/open-bim-studio`. If a library is missing, check `ldd -r ./bin/open-bim-studio`.

### macOS Intel

Experimental Intel build, unsigned and not notarized. Download the macOS archive and open Terminal in the download folder. The first command installs the required Homebrew libraries.

~~~sh
brew install glfw freetype libpng vulkan-loader molten-vk
mkdir Studio
tar -xzf Open-BIM-Studio-macOS-Intel.tar.gz -C Studio
cd Studio
./bin/open-bim-studio --example
~~~

### First check

In the example, switch between the floor plan and 3D, draw a wall, save a new file and reopen it. Replace `--example` with a quoted path to an `.ifcxb` file to open it directly. Use `--self-test` for a startup check without testing the graphics window.

See the [acceptance report in Dutch](docs/notes/acceptatie-desktop-2026-12-17.md).

### Download from a GitHub Actions job

These extra steps apply only to GitHub Actions. The public downloads above require no account.

1. **Sign in to GitHub.** Read access is enough to download an existing build.
2. If you see individual steps, as in [this Linux job](https://github.com/majd652/open-bim-studio/actions/runs/50253629504/job/154994724315), click **Summary** above the job list on the left. You can also [open this run’s summary](https://github.com/majd652/open-bim-studio/actions/runs/50253629504) directly.
3. Scroll down to **Artifacts**. Click the package name or its download icon. For this Linux job, choose **Open-BIM-Studio-ubuntu-24.04-X64**. For Windows, choose **Open-BIM-Studio-windows-2025-X64**.
4. Extract the downloaded ZIP. On Linux, look inside for `Open-BIM-Studio.tar.gz` and use that filename in the Linux steps above. On Windows, also extract `Open-BIM-Studio.zip` and double-click `bin\open-bim-studio.exe`.

Missing download? Check that you are signed in and the job succeeded. If the artifact expired, open a newer successful run under [Desktop previews](https://github.com/majd652/open-bim-studio/actions/workflows/desktop-previews.yml).

## Why use it?

- **Free and open.** MPL-2.0 source. No licence fees, no account, no lock-in.
- **Open formats.** Projects are saved as IFCX; IFC goes in and out.
- **One model, all outputs.** Plans, sections, elevations, 3D, schedules and sheets are derived from the model, not drawn beside it.
- **Parametric where it counts.** Wall and building-system types, hosted windows, stairs, reinforcement cages and steel joints keep their parameters and can be edited later.
- **Structural detail in the same model.** Reinforcement with position labels and bending schedules, and steel connections with plates, bolts and welds.
- **Scriptable.** A local API and an MCP adapter let other programs and AI assistants drive the editor.

## Screenshots

| | |
|---|---|
| ![Structural plan of the example building with grids and hatched layered walls](docs/images/readme/plan.png) **Plan with grids and layered walls** | ![North elevation of the example building with storey levels and grid heads](docs/images/readme/elevation.png) **Elevation derived from the model** |
| ![Steel hall in 3D: columns, rafters, purlins and bracing](docs/images/readme/steel-3d.png) **Steel hall with parametric connections** | ![Plan of cages, wall and floor reinforcement with position labels](docs/images/readme/reinforcement.png) **Reinforcement with position labels** |
| ![Quantity schedule listing walls, windows, doors, floors, piles and spaces](docs/images/readme/schedule.png) **Quantity schedule** | |

The images are made by `python3 tools/build_readme_images.py` from the models in this repository.

## Modelling

| Area | Current implementation |
|---|---|
| Building model | Levels, grids, layered walls, floors, roofs, ceilings, openings, beams, columns, piles and persistent Spaces |
| Parametric systems | Building-system types with frames and panels, hosted window systems, stairs, railings and component libraries |
| Direct editing | Selection, grips, numerical properties, snapping, transforms, boundary editing with Tab, Push/Pull and face splitting |
| Reinforcement | Parametric bars, cages, stirrups, area reinforcement and meshes; position labels, schedules and NL/international notation |
| Connections | Parametric steel joints, member cuts, plates, bolts, welds and reusable connection types |
| Views and drawings | Plans, sections, 3D views, section boxes, dimensions, tags, drawing standards, sheets and PDF/SVG output |

These are implemented areas, not a claim that every combination is complete or validated.

- **Reinforcement.** Bars are shown as depth-tested centre lines by default to keep 3D fast; the Graphics menu shows their diameters. See [reinforcement scope](docs/notes/reinforcement-scope.md) and the [reinforcement library](docs/notes/reinforcement-library.md).
- **Steel connections.** Recipes for end plates, fin plates, cleats, splices, gussets and base plates, and named types you can reuse. See the [steel connection guide](docs/notes/connections.md) and the [editable steel hall](tests/models/steel-connection-hall.bim).

## Interoperability

| Format | Open | Save / export |
|--------|------|---------------|
| **IFCX binary** (`.ifcxb`) | Yes | Yes, the editor's project format |
| **IFCX** (`.ifcx`, JSON) | Yes | Yes |
| **IFC** (`.ifc`) | Yes | Yes |
| **BIM text** (`.bim`) | Yes | Yes, used by fixtures and development tools |
| **DXF** (`.dxf`) | As reference geometry | Yes, R2000: the active plan (2D) and the model (3D, with ACIS solids) |
| **DWG** (`.dwg`) | As reference lines, through LibreDWG when it is installed | Yes, R2000, written natively: the same 2D plan and 3D model |
| **PDF / SVG** | Drawing-import helpers | Yes, drawings and sheets |

Supported IFC elements become editable native objects; other imported geometry stays read-only. DXF entity coverage is incomplete. The application cannot yet rebuild every source drawing or imported object as parametric geometry, so keep your source files when testing round trips. IFC/IFCX support is evolving and is not a certification claim.

## MCP

The editor serves a local automation API through a folder (`--api FOLDER`, or **Collaborate > Automation > API / MCP**). A stdio MCP adapter and an optional loopback HTTP adapter sit on top of it. An assistant can read the model, create walls, floors, grids and building systems, edit properties and types, press ribbon commands, undo and redo, and take screenshots. Every model change is one undo step in the editor you are looking at, and the API and adapters run only on your own computer. See [automation/README.md](automation/README.md).

## Testing and reliability

- **456 headless application tests.** Each is a DynLex program in a module's `tests/` folder with a checked-in expected output (`*.expected.txt`); `build.sh test` compiles, runs and compares them.
- **218 kernel test programs** in `kernel/tests/`. The last authoritative run passed 173 of 212 fixtures; the 39 failures predate the module split and are listed in [`kernel/tests/KNOWN-FAILURES.md`](kernel/tests/KNOWN-FAILURES.md).
- **44 Python tests** for the MCP and HTTP adapters in `automation/mcp/test_mcp.py`.

Count sources: files matching `*/tests/*.expected.txt` outside `kernel/`, `*.dl` files under `kernel/tests/`, and `def test_` in `test_mcp.py`. The [consolidation report](docs/CONSOLIDATIE.md) records the tested baseline and known failures; it is not a general green build badge.

## Current limitations

- **Not a production release.** File formats can still change between previews.
- **Windows** — Use the portable ZIP for testing.
- **The Linux app needs X11.** It runs under XWayland, not as a native Wayland client.
- **Plate openings have no finished GUI workflow.** The geometry is integrated.
- **Large models are slow.** Large-model performance and full GUI regression coverage are active work.
- **Imports are not fully parametric.** Unsupported IFC elements stay read-only, and DXF entity coverage is incomplete.
- **Full builds are heavy.** A full compilation can approach or exceed 10 GB of RAM.

Found something? [Open an issue](https://github.com/OpenAEC-Foundation/open-bim-studio/issues).

## Under the hood

The application is written in DynLex, a programming language of English-like sentences that compiles to native code. It has its own CAD kernel (`kernel/`) for planar, NURBS and B-rep geometry, a semantic BIM model with transactions and undo (`bim/`), and a Vulkan renderer (`viewer/`). The code is split into modules in six layers, from kernel to UI; each module declares itself in a `MODULE` manifest, and `scripts/check-layers.sh` guards the import direction. A small C shim (`platform/`) bridges the operating system.

## Contributing

- **Try it on a real project** and report bugs or missing features as an [issue](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/new). Include the app commit or version, OS, GPU and driver when relevant, steps to reproduce, what you expected and what happened, and a small generic sample model.
- **Write code.** Read [CONTRIBUTING.md](CONTRIBUTING.md), the [two-computer agreement](docs/TWEE-COMPUTERS.md) and the [task board](docs/WERKBORD.md). Start a short task branch from `main`, keep product code in DynLex, include tests and remaining limitations in the PR, and coordinate changes to shared model, editor, renderer and file-format code. Compiler work belongs in the DynLex repository.

Keep private project drawings, customer models, credentials and local toolchain paths out of this public repository. Repository content and commit messages are in English.

## Quick start (developers)

Git downloads the source code only. In an existing clean checkout of this fork, update with the following commands. For a ready-to-run app, use [Download](#download).

~~~sh
git switch main
git pull --ff-only origin main
~~~

On Windows, follow the [PowerShell steps](#windows-in-powershell).

### Linux · Ubuntu 24.04

For a fresh build, start in an empty parent directory with Git and Python 3.12. Clone the two repositories side by side. The pinned compiler already contains the nested flex fix. Do not apply the old compiler patches. Allow extra time and disk space for LLVM.

~~~sh
git clone https://github.com/majd652/open-bim-studio.git
git clone https://github.com/OpenAEC-Foundation/dynlex.git
cd dynlex
git checkout --detach 8df7b7292433046ad2126b4aabd5751ab9ce5204
git -c "url.https://github.com/.insteadOf=git@github.com:" submodule update --init --recursive
~~~

Start in `dynlex` with Clang, Ninja and GNU binutils available.

~~~sh
./scripts/install.sh
sudo apt-get install libglfw3-dev libharfbuzz-dev libfreetype-dev libvulkan-dev libpng-dev libx11-dev zlib1g-dev
./scripts/build.sh --release
cd ../open-bim-studio
python3 -B tools/portable_build.py ../dynlex/build/dynlex
./build/desktop-native-linux/package/bin/open-bim-studio --example
~~~

Run the build tool tests from the Studio repository with `python -B -m unittest discover -s tools/tests` (Linux uses `python3`). Keep one compiler active per machine if memory is limited.

### Tests

Start with a small headless bundle rather than the whole suite:

```sh
bash ./build.sh bundle ui_layout text_glyphs plan_pan
```

Use at most **three tests per bundle**: tests that import the full editor or view stack are expensive even without a window. A bundle compiles once, runs its checks and compares them with the expected output; investigate any compiler diagnostic or runtime failure. A release additionally needs a full app build and interactive and installation checks on its target platform.

The README images are made with `python3 tools/build_readme_images.py` (Xvfb, Mesa's software Vulkan and Pillow; no GPU needed), and `--check` verifies them.

### Code organisation

```text
kernel/        CAD kernel: core/, planar/, nurbs/, space/, brep/, acis/, fast/, tests/, reference/, docs/
bim/           The BIM core: document, element identity, psets, settings, index, undo
viewer/        Vulkan layer, shaders, scene, instances, section caps, clash, canvas
exchange/      ifcx (the native binary format), dxf_dwg, step, import (drawings, images, caches)
ifc/           IFC schema, STEP reading and writing, psets, promote
views/         common, drawings, sheets, schedules, export (SVG, PDF)
materials/     Section materials, hatches, library
localisation/  Country content as data (registry, nl); empty until stage 4
automation/    The request/response API and the MCP and HTTP adapters
ui/            editor (the tool framework), properties, panels, shell (main.dl, fonts, icons)
elements/      linear, connection, planar, object: the shape classes
pattern/       common, grids (Building System)
structural/    rebar, steel, results
architectural/ openings, stairs, spaces
mep/           common (networks)
platform/      obs_platform.c, the per-OS C shim
generated/     The model record and dispatchers composed from the MODULE manifests
tests/         Example and review models (tests/models/)
tools/         Module composer, test bundler, probes, icon maker, README images, GPU example
installer/     Linux installer and Windows package scripts and licences
patches/       Compiler patches until they are upstream
lib/           Overrides of the compiler checkout's library (lib/README.md)
scripts/       The Windows build script and the layer check
build.sh       Local build, run, test and installer entry point
docs/          Architecture, decisions, research, notes, coordination and status
```

`bim/bim_model.dl` holds semantic objects and transactions; `elements/planar/bim_evaluate.dl` derives geometry; the drawing and scene modules produce 2D and 3D representations. The `bim_editor*.dl` files in the element, discipline and `ui/properties/` modules implement editing operations, and `ui/panels/bim_ui*.dl` and `ui/shell/main.dl` connect them to the native interface. `docs/OWNERS.md` names the owner per module, the [module guide](docs/notes/module-guide.md) gives more context, and the [module-split design](docs/superpowers/specs/2026-10-28-module-split-design.md) explains the layout.

The repository began as a research programme. Its [vision](docs/vision/vision.md), [architecture](docs/architecture/overview.md), [ADRs](docs/architecture/decisions/) and [research](docs/research/README.md) remain available; older plans may predate the current implementation.

## License

The application source is MPL-2.0 ([LICENSE](LICENSE)); every source file carries an MPL-2.0 notice. Dependencies and bundled assets have their own terms; the DynLex runtime uses LGPL-3.0. When you redistribute builds, consult each component's source notices, the [installer licence bundle](installer/licenses/README.txt), and the font and icon notices.

## Trademarks

This README names products and technologies of others, such as Windows, macOS, Linux and Vulkan. Open BIM Studio is an independent project and is not affiliated with, endorsed by or sponsored by their owners.
