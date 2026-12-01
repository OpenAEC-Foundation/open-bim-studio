# Build times

Wall time and peak memory of the builds that matter, measured with
`/usr/bin/time -v` on the same machine before and after each restructuring
stage (design §11). Extrapolations are never written here; only runs.

Machine for every row below: AMD Ryzen 7 9700X (8 cores, 16 threads), 29 GB
RAM, Ubuntu 26.04.1, clang-20. Compiler: the fork at `c2d32bea` with the six
patches of `patches/`, SHA-256 `1b233f8c2439847d56c180618f79699042c69ec214c80ab72887ccc5e3cf5eeb`.
Trees: `main` at `f647f38` (before), `restructure/one-tree` at `75ba24b`
(after; the later commits on the branch touch no compiled source); the
later rows name their `main` commit; the seam rows the branch of #28, measured one test at a time with the seven-patch compiler (#27). Peak RSS
is the largest process of the run. One compiler at a time, except the two
`build.sh test` (all) rows, whose parallelism is stated; those two are not
comparable with each other or with a sequential run. Full results and the
test-by-test comparison are in issue 11.

| target | stage | wall time | peak RSS | compiler | machine | date |
|---|---|---|---|---|---|---|
| `build.sh app` (`-O2`) | before stage 1 | 12:06.87 | 3.94 GB | `c2d32bea` + patches | Ryzen 7 9700X, 29 GB | 2026-10-27 |
| `build.sh dev` (`-O0 -g`) | before stage 1 | 10:59.23 | 3.33 GB | same | same | 2026-10-27 |
| `build.sh test ifc_read` | before stage 1 | 1:17.05 | 1.49 GB | same | same | 2026-10-27 |
| `build.sh test editor` | before stage 1 | 4:20.30 | 2.52 GB | same | same | 2026-10-27 |
| `build.sh test sketch` | before stage 1 | 4:21.15 | 2.53 GB | same | same | 2026-10-27 |
| `build.sh test api` | before stage 1 | 6:58.07 | 2.99 GB | same | same | 2026-10-27 |
| `build.sh test` (all 224, four streams with separate `BIM_BUILD_DIR`) | before stage 1 | 2:41:31 | 3.20 GB per stream | same | same | 2026-10-28 |
| `build.sh app` (`-O2`) | after stage 1 | 11:57.97 | 3.95 GB | same | same | 2026-10-28 |
| `build.sh dev` (`-O0`, `BIM_DEBUG=0`) | after stage 1 | 10:55.18 | 3.28 GB | same | same | 2026-10-27 |
| `build.sh dev-test sheet_cache import_metadata_cache` | after stage 1 | 11:00.61 | 3.34 GB | same | same | 2026-10-27 |
| `build.sh test ifc_read` | after stage 1 | 1:16.61 | 1.50 GB | same | same | 2026-10-28 |
| `build.sh test editor` | after stage 1 | 4:27.16 | 2.53 GB | same | same | 2026-10-27 |
| `build.sh test sketch` | after stage 1 | 4:19.26 | 2.52 GB | same | same | 2026-10-28 |
| `build.sh test api` | after stage 1 | 6:58.41 | 2.99 GB | same | same | 2026-10-28 |
| `build.sh test` (all 224, `BIM_JOBS=8`) | after stage 1 | 1:24:06 | 3.20 GB per process | same | same | 2026-10-27 |
| `kernel/tests/verify.py --optimization O0` (214 fixtures) | after stage 1 | 7:50.25 | 1.05 GB | same | same | 2026-10-27 |
| `build.sh dev` (`-O0`, `BIM_DEBUG=0`) | after the module move (`0c04769`) | 11:30.88 | 3.34 GB | same | same | 2026-10-28 |
| `build.sh test editor` | after the module move | 4:42.14 | 2.61 GB | same | same | 2026-10-28 |
| `build.sh test` (all 235, `BIM_JOBS=8`) | after the module move | 1:34:49 | 3.28 GB per process | same | same | 2026-10-28 |
| `kernel/tests/verify.py --optimization O0` (212 fixtures) | after the module move | 7:50.25 | 1.05 GB | same | same | 2026-10-28 |
| `build.sh test` (all 236, `BIM_JOBS=8`) | after C2 records, scene by id, scene point (`563b0ae`) | 1:31:31 | 3.28 GB per process | same | same | 2026-10-28 |
| `build.sh app` (`-O2`) | after C2 records, scene by id, scene point (`d1ae7d9`) | 12:41.20 | 3.95 GB | same | same | 2026-10-28 |
| `build.sh test evaluate` (one planar test against the generated files) | before C2 (`0c04769`) / after (`4c5509c`) | 82.58 / 76.52 | 1.37 / 1.36 GB | same | same | 2026-10-28 |
| `build.sh kernel` (`kernel/api/exposed.dl`, `--emit-object --no-main -O2`, seam step 2) | after the module move (`c5fdfc8`) | 7.37 s | 0.58 GB | same | same | 2026-10-28 |
| `build.sh kernel` (the library of seam step 4: twelve exposed functions, `kernel/brep` and `kernel/acis` behind the C ABI) | seam step 5 branch (`b18d44e`, #28) | 13.55 s | 0.76 GB | `c2d32bea` + 7 patches | same | 2026-10-29 |
| `build.sh test` (all 242, six seam tests included, `BIM_JOBS=8`) | seam step 5 branch | 33:35 | 2.47 GB per process | same | same | 2026-10-29 |
| `build.sh app` (`-O2`, the application as the second unit) | seam step 5 branch | 7:30.28 | 3.38 GB | same | same | 2026-10-29 |
| `build.sh test evaluate` | seam step 5 branch | 26.87 s | 0.76 GB | same | same | 2026-10-29 |
| `build.sh test plate_layers` | seam step 5 branch | 108.76 s | 1.33 GB | same | same | 2026-10-29 |
| `build.sh test connections_geometry` | seam step 5 branch | 19.02 s | 0.76 GB | same | same | 2026-10-29 |
| `build.sh test drawing` / `section_caps` / `steel_hall` | seam step 5 branch | 27.51 / 31.79 / 20.79 s | 0.76 GB | same | same | 2026-10-29 |
| `build.sh test component_solids` / `modify_preview` | seam step 5 branch | 65.6 / 252.45 s | 1.54 GB | same | same | 2026-10-29 |
| `build.sh test` (all 242, `BIM_JOBS=8`) | after the seam on `main` (`b152310`) | 33:35.07 | 2.47 GB per process | same | same | 2026-10-29 |
| `build.sh app` (`-O2`, alone) | after the seam on `main` (`b152310`) | 7:28.50 | 3.38 GB | same | same | 2026-10-29 |
| `build.sh dev` (`-O0 -g`) | `main` at `c7ca6cb` | 18:34.52 | 4.20 GB | same | same | 2026-11-12 |
| `build.sh dev` (`-O1 -g`, fresh checkout, kernel library included) | `main` at `c7ca6cb` | 24:46.10 | 5.90 GB | same | same | 2026-11-12 |

## Library units (2026-11-30 and 2026-12-01)

Measured for `docs/superpowers/specs/2026-11-30-ui-compile-units-design.md`
on the same machine, compiler `dynlex-7` (`.dynlex-root.local`), one
compiler at a time. "Before" is a clean export of `b4638f7` with `097a37e`
applied (the `main.dl` compile fix); its test rows include a rebuild of the
kernel library of about 16 s, which `build.sh` caused on every command
until `ca34414`. "After" is `agent/ui-units` at `70ba34a6` (eight library
units).

| target | closure before / after | before | after |
|---|---|---|---|
| `build.sh dev` (`-O1 -g`) | 133,195 / 86,369 | 22:32.24, 6.69 GB | 7:51.89, 4.14 GB |
| `build.sh test arc_wall_editor` | 63,819 / 36,324 | 3:07.29, 1.96 GB | 1:02.74, 0.87 GB |
| `build.sh test snapping_modes` | 63,854 / 36,359 | 2:58.29, 1.26 GB | 0:59.84, 0.52 GB |
| `build.sh test cad_export_house` | 78,820 / 47,641 | 4:45.25, 1.82 GB | 1:13.80, 0.66 GB |
| `build.sh test sheet_plan_parity` | 104,100 / 66,474 | 12:31.99, 2.68 GB | 2:07.22, 1.11 GB |
| `build.sh kernel` (kernel library alone) | 32,231 | 0:15.82, 0.84 GB | — |
| probe test importing `bim_editor_core.dl`, one `print` | 63,789 | 2:58.01, 1.18 GB | — |

Intermediate rows: after the drawing unit alone (`65d6a34`) `build.sh dev`
took 21:32.91 (6.56 GB) and `sheet_plan_parity` 12:16.46; after the model
unit (`905eced`) `build.sh dev` took 13:59.96 (5.62 GB), `arc_wall_editor`
0:53.98, `snapping_modes` 0:49.58, `cad_export_house` 1:33.52 and
`sheet_plan_parity` 5:38.95. A unit library compiles at `-O2` in 15 to 25
s (`build.sh units` with the drawing and the model library: 0:35).

## The development build's optimisation level

`build.sh dev` compiles at `-O1` since 14 November 2026 (`BIM_DEV_OPT_LEVEL`,
default 1; 0 gives the former unoptimised build). Measured on 12 November 2026
on `main` at `c7ca6cb`, the two builds of the table above, headless under Xvfb
with a software Vulkan driver, three runs each:

| measurement | `-O0 -g` | `-O1 -g` |
|---|---|---|
| start and load a steel frame of 98 members and 166 connections | 4.8 s | 0.87 s |
| start with `--generate 300` | 27.5 s | 1.2 s |
| add one wall to that generated model | 23 s | 0.72 s |
| add one wall to the steel frame, or undo it | 0.06 s | 0.04 s |

The `-O1` build time is of a fresh worktree and so includes the kernel library;
the `-O0` build followed it in the same worktree. Not measured: `dev-test` at
`-O1`, and an `-O1` build without `-g`.

Earlier observations, recorded in `findings.md` rather than measured for this
table: the application 40 to 51 minutes at `-O2`; `tests/ifc_read.dl` 13 to 18
minutes at `-O0`; one editor test peaking at 9.6 GB (dynlex issue 13, before the
fix of 2026-10-16). Those came from a slower machine; the rows above are the
baseline for every later stage on this one.
