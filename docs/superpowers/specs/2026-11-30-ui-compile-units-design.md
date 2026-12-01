# UI compile units: the application in parts of at most 30,000 lines

**Decision question:** How is the application, one compile unit whose import
closure was 133,195 lines (besides the 32,231-line kernel library), split
into compile units whose import closures are each at most 30,000 lines,
joined by C-ABI seams that carry scalars and pointers only; in which order,
and what does each cut need?

**Status:** in progress. Eight units are cut and merged on `agent/ui-units`
(§5); the UI (editor, panels, properties, shell) is not (§7), and the next
step needs a decision (§8).
**Date:** 2026-11-30, updated 2026-12-01
**Builds on:** ADR-0008 (`docs/architecture/decisions/0008-compile-units-with-c-abi-seams.md`),
`docs/superpowers/specs/2026-10-27-restructuring-design.md` §5, §6 and §11,
`docs/notes/build-times.md`, `docs/notes/layering.md`.

Numbers are **measured** (a run or a count on this tree) unless marked
**estimated**. Closures are counted by `tools/import_closure.py`, which
resolves imports as the compiler does and counts every line of every file in
a closure. Times are wall times of one compiler at a time on the machine of
`docs/notes/build-times.md`.

## 1. Summary

The compiler's cost follows the size of a program's import closure: a probe
that only imports the editor core (63,789 lines) compiles in 2:58, a test
that drives the editor through the same closure in 3:07. So the
maintainer's ceiling is the right measure. Eight library units are cut,
each at most 29,364 lines; the application's closure fell from 133,195 to
86,369 lines and `build.sh dev` from 22:32 to 7:52; editor tests compile in
a third of their former time. The seams are generated
(`tools/unit_seam.py`): about 1,200 exposed functions, written again by
`build.sh` when a unit's files or their callers change. What is left is the
UI, about 61,000 lines, and the editor core in it is one import cycle of
15,000 lines whose closure (36,294) cannot fall under 30,000 without
splitting `ui/editor/bim_editor_core.dl` (§7, §8).

## 2. What a unit is here

A unit is a list of files, `units/<name>/UNIT`, compiled only in its
library `libobs<name>`. `tools/unit_seam.py` writes the rest from it:

- **The seam.** The patterns of the unit's files that other files call
  (found by matching each public pattern's words against every caller;
  `also:` adds what the search misses). Each becomes an exposed function
  `the obs<name> x<hash> p1 {…} p2 {…}`: scalars by value, every record,
  string and list as a plain pointer, a managed result allocated by the
  library and taken over by the caller (`units/seam.dl`). Result types come
  from the compiler: the patterns are called in a probe program, each
  through a probe function of its own, and `--dump-purity` reports each
  probe's argument type (three probe compiles: results, the items of list
  results, the items of lists of lists). The element type of a list
  parameter, which the compiler does not report, is written in UNIT
  (`list:`); `unit_seam.py lists` proposes it from the callers.
- **The records.** The unit's classes, copied into `units/<name>/records.dl`,
  so a caller compiles the same layouts without the unit's code. Because
  they are copies, **units must form an acyclic graph**: in a cycle a unit's
  library would see its own classes twice.
- **The facades.** One per unit file, at `units/<name>/facade/<path>`: the
  file's patterns as the callers wrote them, each calling the library's C
  symbol; constants (`replacement:`) and small generic functions (`copy:`)
  are copied. A facade imports what its file imported, so callers keep the
  definitions they reached before.
- **The callers.** `unit_seam.py imports` changes every import of a unit file
  outside the unit into an import of its facade: import lines only.
  `scripts/check-layers.sh` refuses a direct import of a unit's file from
  outside it.
- **The build.** `build.sh` runs `unit_seam.py check` for each unit (a
  fingerprint of the unit's headers, classes, callers and every UNIT; on a
  change it writes the seam again, which the change's author commits),
  compiles each `exposed.dl` with `--emit-object --no-main -O2`, keeps only
  the unit's own symbols global, archives all unit objects with the kernel
  and the platform shim, and writes each `libobs<name>.a` as a linker script
  that groups that archive with the native libraries the units call, as
  needed.

The drawing unit (`units/drawing`, §5) predates the generator: its eight
exposed functions and three facades are written by hand.

## 3. The map before (measured, `b4638f7`)

| program | lines |
|---|---|
| `ui/shell/main.dl` | 133,195 |
| `kernel/api/exposed.dl` (kernel library) | 32,231 |
| `ui/editor/bim_editor_core.dl` | 63,789 |
| tests `arc_wall_editor`, `snapping_modes` | 63,819, 63,854 |
| tests `four_families`, `api_types`, `sheet_plan_parity` | 83,854, 91,110, 104,100 |
| `generated/model.dl` (model record alone) | 12,742 |

Forty files had closures above 64,000 lines: the tree was one tangle,
because twelve files of the model and services modules (1,674 lines)
imported the editor, panels or properties. From the UI into the rest went
1,234 distinct patterns at 8,077 call sites. A cut from the top (properties,
panels) would have made a library as large as the application; only cuts
from the bottom of the graph pay.

## 4. Compile cost (measured)

| run | closure | wall time | peak RSS |
|---|---|---|---|
| `build.sh kernel` (kernel library, `-O2`) | 32,231 | 0:15.8 | 0.84 GB |
| probe importing `bim_editor_core.dl`, one `print` | 63,789 | 2:58.0 | 1.18 GB |
| test `arc_wall_editor` (same closure) | 63,819 | 3:07.3 | 1.96 GB |

The probe costs nearly as much as the test: closure size, not the code a
program reaches, decides. 32,231 lines take 16 s, 63,789 about 160 s: a
factor of ten for twice the lines, R-18's exponent of about 3.

## 5. The units (measured, `70ba34a6`)

| unit | files | own lines | closure | seam |
|---|---|---|---|---|
| model: model record, bim, elements, architectural, structural, mep and pattern model code | 62 | 17,444 | 29,364 | 547 functions, 194 copied constants |
| gpu: Vulkan context, glyph atlas, canvas, lettering | 13 | 5,800 | 19,216 | 152, 28 |
| scene: evaluation, scene, view definitions, modules' scene code, dispatchers | 32 | 11,198 | 28,802 | 270, 98 |
| views: drawings, projections, hatching, clashes, schedules, sheets | 11 | 5,250 | 24,463 | 115, 15 |
| files: `.bim` file, STEP, readings, imports, IFCX binary and reader | 9 | 5,424 | 24,328 | 60, 8 |
| ifc: IFC reading, promotion, property sets | 6 | 6,222 | 24,818 | 37 |
| ifcwrite: IFC and IFCX writing | 2 | 2,970 | 21,205 | 12 |
| drawing (by hand): DXF, DWG, PDF, SVG, DXF reader | 8 | 4,353 | 21,529 | 8 |

The graph: model ← gpu ← scene ← views; files ← ifc ← ifcwrite; drawing on
top of those. The layer baseline of `scripts/check-layers.sh` fell from 103
to 42 edges, most of them the editor framework's imports that became facade
imports.

**Effect (measured):**

| target | before | after |
|---|---|---|
| application closure | 133,195 | 86,369 |
| `build.sh dev` (`-O1 -g`) | 22:32, 6.69 GB | 7:52, 4.14 GB |
| test `arc_wall_editor` | 3:07, 1.96 GB | 1:03, 0.87 GB |
| test `snapping_modes` | 2:58, 1.26 GB | 1:00, 0.52 GB |
| test `cad_export_house` | 4:45, 1.82 GB | 1:14, 0.66 GB |
| test `sheet_plan_parity` | 12:32, 2.68 GB | 2:07, 1.11 GB |
| `build.sh units` (all unit libraries, `-O2`, from scratch) | — | about 1:30 |

The "before" rows were measured on a clean export of `b4638f7` with
`097a37e` (the main.dl compile fix) applied; the test rows before include a
kernel library rebuild of about 16 s that `build.sh` caused on every command
until this branch (it rewrote `kernel/api/client.dl` each time).

**Checked:** the four tests above; 114 tests across all modules on the
final commit (three, then four more per module part, the formats' and
drawing tests, `four_families`, `api_types`, `grid_ifc_roundtrip`), all
PASS, in 46 minutes (105 of them took 169 minutes after the model cut alone);
`drawing_seam` gives byte-identical DXF, DWG and SVG to the source tests;
the application builds and `--self-test` runs. **Not checked:** the full
test set (about nine hours before, not run), the application's window (the
two GLFW callbacks of `viewer/vulkan/graphics.dl` became local functions so
no library carries them; scroll wheel and typing need a look), the Windows
workflow (its unit step is written, not run), frame times on a large model.

Faults the checks found, fixed in the tool: a hand-written list element
type that was wrong (a 2D contour read as 3D points: a test caught it, not
the compiler, which is why `lists` now proposes types from the callers); a
pattern whose words are punctuation, a call nested in a call of a pattern
with the same first words, and a pattern of one word, all missed by the
call search; library-internal GLFW and platform calls that a calling program
does not link (the linker script and the shim in the archive).

## 6. The kernel

The kernel library's closure is 32,231 lines: `kernel/brep` 19,093
(`brep_mesh.dl` alone 5,332), `kernel/planar` 4,575, `kernel/core` 3,289,
`kernel/nurbs` 3,054. Two libraries over the shared core would bring each
under 30,000: tessellation (`brep_mesh`, `brep_topology`) and modelling
(sweeps, booleans, press-pull, split, loft); bodies already cross as opaque
handles. **Estimated** two to three days, mostly finding the calls between
the two halves. The kernel's shared source (core, fast, planar, nurbs:
7,514 lines in the application's closure) is part of every unit's closure
and is the largest fixed cost of a unit (§7).

## 7. What remains: the UI

The application's closure is 86,369 lines: ui/editor 21,771, ui/panels
18,191, ui/shell 10,044, ui/properties 8,487, automation 2,648, facades and
records 10,816, kernel shared source 7,514, the libraries 2,682, a few
smaller files. Every unit pays a fixed cost of about 15,000 to 18,000 lines
(kernel shared source, the compiler's and this tree's libraries, the records
and the facades it calls), so a UI unit holds at most about 12,000 to 15,000
lines of its own (**estimated** from the closures above).

Among the remaining files there are only three import cycles: the editor
core (`bim_editor_core.dl` with eight helpers that import it back: 9 files,
14,969 lines), the properties pair (3,400) and the API pair (2,648); the
rest is a DAG. Planned units, each cut as in §2:

| unit | contents | own lines | closure (estimated) |
|---|---|---|---|
| editor tools | the helpers below the core (boundary and crop sketch, point input, grid handles and labels, modify geometry) | 2,300 | ≈ 17,000 |
| editor core | the cycle of 9 files | 14,969 | 36,294 measured as it is; ≈ 33,500 with the tools cut |
| editor | `bim_editor.dl` and the other editor files above the core | ≈ 4,500 | ≈ 22,000 |
| panels (two units) | plan panel, recording and projection; ui, view panel and the rest | ≈ 9,000 each | ≈ 27,000 each |
| properties | ui/properties | 8,487 | ≈ 26,000 |
| shell and automation | ui/shell, automation, `main.dl` | ≈ 12,700 | ≈ 30,000 |

Effort (**estimated** from the cuts done, about two hours each with tests
and the application build): about two days for the six UI units, provided
the editor core fits.

## 8. Verdict

**Done:** eight units at most 29,364 lines each, the generator that writes
and keeps their seams, and a build that is three times faster.

**Needs a decision:** the editor core does not fit. Its cycle is 14,969
lines, and its closure is 36,294 even before its callers' facades; facades
cut per caller would save about 2,500 lines and the tools unit another
1,800, still above 30,000. The only way under the ceiling is to split
`ui/editor/bim_editor_core.dl` (12,392 lines) along its call graph into a
lower part (the editor record, its construction and the model-facing
operations) and an upper part (pointer and key handling, tools), with the
records-only part of the file moved first. That moves thousands of lines in
the file other branches change every day.

**Recommendation:** split `bim_editor_core.dl` once, mechanically, under a
short freeze of that file (one hour), with the boundary computed from the
call graph and the move done by a script so it can be redone on a rebased
branch; then cut the six UI units of §7. Meanwhile, the alternative that
needs no freeze: cut the editor core at about 33,500 lines as an exception
to the ceiling and the other UI units around it, which already takes the
editor out of every UI test's closure.
