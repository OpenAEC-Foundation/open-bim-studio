# UI compile units: the application in parts of at most 30,000 lines

**Decision question:** How is the application, one compile unit whose import
closure was 133,195 lines (besides the 32,231-line kernel library), split
into compile units whose import closures are each at most 30,000 lines,
joined by C-ABI seams that carry scalars and pointers only; in which order,
and what does each cut need?

**Status:** the ceiling is met. Twenty library units are cut and the
program is the twenty-first compile unit: the eight library units of §5, the
editor and the properties panel in seven (§5a), and, on `agent/ui-units-3`,
the panels, the plan panel, the view panel, the automation and the shell in
five (§5b), after each unit was given its own trimmed view of the units
below it. Every closure is at most 29,857 lines; `ui/shell/main.dl`'s is
25,410. The program's own compile, which no cut of its imports touched, fell
from 170 s to 9.6 s once the frame loop's state stood in one record (§7a).
**Date:** 2026-11-30, updated 2026-12-01, 2026-12-02 (three times) and 2026-12-17 (twice)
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
`build.sh` when a unit's files or their callers change. The editor core, one
import cycle of 16,000 lines, was then split by a script along its call graph
into three files, and the editor and the properties panel became seven more
units of at most 29,649 lines (§5a): the application's closure fell further
to 60,789 lines, its compile from 7:37 to 3:32 and the full test set to
twelve minutes. Then the fixed cost of a unit was cut (§5b): a unit's files
imported the lower units' facades whole, about 10,000 lines of which they
call about 1,300; each unit now compiles only the calls it makes. That took
5,000 to 8,400 lines off every unit above the library units, let
`bim_ui.dl` and `bim_plan_panel.dl` into units unsplit, and brought the
panels, the automation and the shell into five more units and the program
itself to 25,084 lines; a build needs 1.23 GB instead of 2.85 GB and the
full test set eight minutes. The application's compile did not follow: 3:02
of its 3:32 remained, because the 3,900 lines of the frame loop in `main.dl`
took about 2:50 by themselves, whatever they import (§7). That was the
compiler copying its state of the 1,000 variables around the loop for every
attempt at a statement, not the loop's length; with the variables that
outlive a frame as members of one record `main.dl` compiles in 9.6 s and
`build.sh dev` after a change takes 21 to 34 s (§7a).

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
- **The below files** (since §5b). A facade holds every pattern any program
  calls of its file; a unit that imported it compiled them all. So for each
  unit the tool writes `units/<name>/below/<path>`: the definitions of the
  lower file's facade that this unit's files call (matched as the seam is,
  but every match counts, so a below file may hold a pattern too many and
  never one too few), a copied function with what it calls, the lower
  unit's records and the shared source the facade imported. A below file
  imports no facade; what the unit's files call of lower files that none
  of them imports (reached through the facades' own imports before) is in
  below files that `units/<name>/below.dl` imports, and every below file
  imports that one. `below:` in UNIT names a pattern the match misses. A
  full facade and a below file in one program would define a pattern twice
  (an error), so a file that several units compile imports records, never
  facades; the tool refuses otherwise.
- **The program.** `units/app/UNIT` lists the program's own files with
  `program:` instead of `library:`: no library, seam or facade, only
  `units/app/below/`, so `main.dl` too compiles the calls it makes.
  `build.sh dev-test` points the bundled checks' facade imports at the same
  files, writes them again for what the checks call, and puts the stub and
  the files back when it ends.
- **The callers.** `unit_seam.py imports` writes every import of a unit file
  as it must be where it stands: the file itself inside its unit, the
  importing unit's below file in another unit, the facade in a program or
  a test; however it was written before, so a file that moves between
  units is put right by one run. Import lines only.
  `scripts/check-layers.sh` refuses a direct import of a unit's file from
  outside it, a facade import inside a unit and a below import outside its
  unit.
- **The build.** `build.sh` runs `unit_seam.py check` for all units in one
  call (a fingerprint of each unit's headers, classes, callers and the list
  element types of its patterns, read from one search of the tree's call
  sites; on a change it writes the seam again, which the change's author
  commits; the imports and the below files are written in the same call,
  and the pass repeats until it writes nothing),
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

## 5a. The editor units (measured, 2026-12-02, on `a3c9fa1e`)

**The split.** `ui/editor/bim_editor_core.dl` (12,420 lines) stood in an
import cycle with twelve helper files (15,993 lines together, closure
38,094). Its call graph, by the text match of `tools/import_closure.py` at
the level of functions, has no cycle of functions at all: 715 functions and
23 classes, 1,502 call edges, every strongly connected component one
function. So a boundary can lie anywhere along it.
`tools/split_editor_core.py` computes it: each top-level block of the core
and each helper file is a node, nodes are ordered by height (the longest
chain of calls below them), and a file is filled height by height up to a
size given in lines; classes and constants go to the lowest file; a helper
file goes whole to the lowest part that holds what it calls (two groups of
helpers and core functions that call each other, 1,097 and 1,865 lines, move
together). Two parts did not leave room: the upper part needs the lower
part's facade and records (about 2,000 lines) on top of a fixed cost of
20,700 lines, which put both halves within 100 lines of the ceiling
(**estimated** from a seam of about 440 patterns). Three parts fit:

| file | lines | with its helper files |
|---|---|---|
| `bim_editor_base.dl`: records, codes, what calls nothing above | 5,952 | 6,533 (grid head edit, pile tip tool, property field, tag tools) |
| `bim_editor_middle.dl`: what calls only the base | 3,413 | 5,233 (crop sketch, dimension tools, grip arrows, groups, join handles, system grid) |
| `bim_editor_core.dl`: pointer and key handling, the tools | 3,131 | 4,471 (align faces, cursor input, plate handles) |

The move is code motion only (the sorted lines of the three files are the
old file's, plus two file headers), the core imports the lower files so its
importers keep what they had, and the tool reads the three files together
as the core, so running it again after a rebase redoes the split on the code
as it is then (a second run on its own output changes nothing).

**The units**, each cut as in §2, lowest first:

| unit | files | own lines | closure | seam |
|---|---|---|---|---|
| tools: boundary sketch, point input, grid handles, labels, names and pattern, profile catalogues, section caps, view status, navigation arithmetic, demo pavilion | 23 | 5,565 | 26,450 | 144 functions, 42 copied constants |
| editbase: `bim_editor_base.dl` and its helpers | 5 | 6,533 | 28,638 | 249, 103 |
| editmiddle: `bim_editor_middle.dl` and its helpers | 7 | 5,233 | 28,645 | 159, 19 |
| editcore: `bim_editor_core.dl` and its helpers | 4 | 4,471 | 28,107 | 52, 9 |
| edithelp: property set templates, door, window, roof and wall side actions, exterior and section dimensions, placement preview | 8 | 1,697 | 25,560 | 23, 9 |
| properties: the properties panel (rows, choices, groups, property sets, fastener and title block rows) | 7 | 5,390 | 29,649 | 44, 100 |
| editor: `bim_editor.dl`, type layers, section box, image import, grid spacing, the pavilion in the editor, the application's file actions | 7 | 3,820 | 29,366 | 68, 11 |

The graph continues §5's: tools on the library units; editbase ← editmiddle
← editcore ← edithelp ← properties ← editor. The layer baseline fell from 42
to 35 edges. The eight library units' closures are unchanged (model 29,857,
scene 28,938, the others below 25,000).

**Effect (measured).** The compile of `ui/shell/main.dl` at `-O1 -g` alone,
from the file times of one `build.sh dev` after each cut:

| after | application closure | compile of `main.dl` |
|---|---|---|
| before (`a3c9fa1e`) | 88,007 | 7:37 |
| tools, and the split | 83,628 | about 6:15 (the whole command took 6:24) |
| editbase | 78,967 | 5:34 |
| editmiddle, editcore | 70,372 | 4:45 |
| edithelp | 68,906 | 4:38 |
| properties | 64,182 | 3:53 |
| editor | 60,789 | 3:32 |

| run | before (`a3c9fa1e`) | after |
|---|---|---|
| `build.sh dev` from an empty build directory | 10:04, 4.22 GB | 6:03, 2.85 GB |
| of which the kernel and unit libraries | 2:26 (9 libraries) | 2:30 (16 libraries; the seven new ones 0:55) |
| of which the application | 7:37 | 3:32 |
| `build.sh dev` after a source change, libraries built | not measured (the application's 7:37 and the seam checks) | 3:43 |
| the seam checks of all units after a source change | 0:07 a unit, one search each (1:48 for fifteen) | 0:10 for fifteen, one search |
| the thirteen tests named below, three at a time | 4:00, 1.85 GB | 0:34, 0.76 GB |
| closure of `align_faces` (an editor test) | 49,174 | 25,268 |
| closure of `sheet_plan_parity` | 68,088 | 43,893 |
| closure of `api_types` | 60,642 | 35,795 |
| the full test set, three at a time | not measured here (about 70 minutes was noted on the eight library units) | 12:01 (464 tests) |

**Checked:** after every cut the application built without a new diagnostic
and thirteen to twenty-three tests across the editor, the properties, the
panels, the shell and the automation passed (`align_faces`, `column_levels`,
`model_groups`, `opening_frame_side`, `property_field_select`,
`sketch_workplane_height`, `member_tag_elements`, `member_centre_lines`,
`ramp_tool`, `extend_pick_walls`, `sheet_plan_parity`, `api_types`,
`beam_catalogue_choice` and the tests of the files that moved).
The full test set on the final commit: 464 tests, 461 pass;
`properties`, `projection_flush_joints` and `section_projection` fail, with
output that is byte for byte what they give on `a3c9fa1e` before this work
(`properties` expects no `Frame position` rows; the cause of the other two
was not looked for). Three tests bundled into the application itself
(`align_faces`, `sheet_plan_parity`, `api_types`, run by its `--self-test`)
pass; `build.sh dev-test` stops on the warning at `ui/shell/main.dl:461`
that the application's build gives before this work as well, so the bundle
was run by hand.
**Not checked:** the application's window (no cut was looked at on screen;
pointer and key handling now cross three seams), frame times, the Windows
workflow (its unit step still names two units).

Faults the cuts found: files that name a record of a file they do not import
(the crop sketch names the editor record; five property files call the
properties panel that imports them), which a program compiles because
patterns resolve per program but a unit does not, so the probe compile
places them: the split tool takes such helpers with the core, and the
property files went up into the properties unit; a pattern with the literal
word `pointer`, which the facade's C result type `pointer` turned into a
parameter (a warning, and every test a `DIAG`): the facade now writes
`a pointer` there; and a new `UNIT` file that made every other unit write
its seam again (the fingerprint hashed every `UNIT`): it now counts the list
element types of the unit's own patterns only. Fifteen units also made the
check before every build after an edit 1:48 long, a search of the whole tree
per unit: `check` now takes all units and searches once (the patterns it
finds are those of the search per unit for all fourteen generated seams,
compared).

## 5b. A unit's own view of the units below, and five more units (measured, 2026-12-02, on `37610169`)

**The fixed cost, taken apart.** The closure of the editor unit was 29,366
lines: its own files and entry 4,237, the kernel's shared source 7,514, the
records of the units below 4,420, the compiler's library and `lib/json.dl`
2,641, a few shared files, and **the facades of the units below: 10,174
lines, of which the unit's own files call 1,318**. A facade holds every
pattern any program calls of its file (the application, 464 tests, every
other unit), and a facade imports the facades its file imported, so a unit
that called a handful of patterns compiled them all. The properties unit:
9,243 lines of facades, 1,584 called; the tools unit: 5,952 and 539.

**The cut.** Each unit gets its own trimmed copies, the below files of §2,
written by the tool from the facades and from what the unit's files call.
Nothing else changes: the libraries, their symbols and the facades are what
they were, and a unit's files change in their import lines only
(`units/model/facade/bim/bim_model.dl` becomes
`units/editor/below/bim/bim_model.dl`). 694 below files, 27,064 lines
together, stand beside 233 facades of 14,411 lines.

| unit | closure before | after |
|---|---|---|
| model (the lowest: it calls no unit) | 29,857 | 29,857 |
| gpu | 19,315 | 17,522 |
| scene | 28,938 | 26,832 |
| views | 24,566 | 19,704 |
| files | 24,475 | 19,502 |
| ifc | 24,922 | 20,326 |
| ifcwrite | 21,335 | 17,227 |
| drawing (by hand, not trimmed) | 21,633 | 21,633 |
| tools | 26,450 | 21,330 |
| editbase | 28,638 | 23,811 |
| editmiddle | 28,645 | 22,792 |
| editcore | 28,107 | 21,511 |
| edithelp | 25,560 | 17,146 |
| properties | 29,649 | 22,629 |
| editor | 29,366 | 21,130 |

All fourteen trimmed libraries compiled at the first attempt, and the full
test set passed on that commit (464 of 464, 11:13). A unit above the editor
now carries about 17,000 lines that are not its own (25,200 before), so it
holds 10,000 to 12,000 of its own: **`bim_ui.dl` (4,587 lines) and
`bim_plan_panel.dl` (6,339) fit a unit as they are, and neither was
split.** `tools/split_editor_core.py --core FILE` is still there for the
day one of them outgrows its unit.

**The units**, each cut as in §2, lowest first:

| unit | files | own lines | closure | seam |
|---|---|---|---|---|
| panels: `bim_ui.dl` with its layout, the type labels and menu, the workspace tabs, the rules, project, model explorer, analytic detail and CAD export windows, the screens round the application's files | 11 | 7,721 | 25,588 | 113 functions, 107 copied constants |
| plan: `bim_plan_panel.dl`, the plan projection and recording, the grid controls, the modify options | 5 | 7,593 | 26,698 | 126, 1 |
| viewpanel: `bim_view_panel.dl`, the modify preview, the mesh loading, the section's GPU drawing | 4 | 4,021 | 21,928 | 86, 17 |
| automation: the type manager, the scripting API and its sentences, the search, the command line | 6 | 6,217 | 23,558 | 71, 24 |
| shell: `bim_app_parts.dl`, the view projection, the sheet renderer and workspace, the sheet cache, the plan zoom, the application icon | 7 | 3,183 | 21,458 | 72, 10 |
| the program (`units/app/UNIT`, not a library): `main.dl`, the window styles, the veil, the self-test entry | 5 | 4,806 | 25,084 | none |

The graph continues §5a's: editor ← panels ← plan ← viewpanel; panels ←
automation; shell on all of them; the program on top. The layer baseline
fell from 35 to 30 edges.

**Effect (measured).**

| after | application closure |
|---|---|
| before (`37610169`) | 60,789 |
| panels | 55,080 |
| plan | 48,240 |
| viewpanel | 44,821 |
| automation | 39,212 |
| shell | 36,556 |
| the program's own below files, the file screens into panels | 25,084 |

| run | before (`37610169`) | after |
|---|---|---|
| `build.sh dev` from an empty build directory | 6:13, 2.85 GB | 6:01, 1.23 GB |
| of which the kernel and the unit libraries | about 2:30 (16 libraries; §5a, not timed apart here) | 2:59 (21 libraries, the seam check 0:12 of it) |
| of which the application | about 3:32 (the build after a change less the seam check) | 3:02 |
| `build.sh dev` after a change in `main.dl` | 3:44, 2.85 GB | 3:15, 1.23 GB |
| the seam check of all units after a source change | 0:10 | 0:12 |
| the application at `-O0`, compile alone | not measured | 2:52, 0.56 GB |
| a program of `main.dl`'s 51 imports and one `print`, `-O0` | not measured | 0:02 |
| the first 798 lines of `main.dl` (everything before the frame loop), `-O0` | not measured | 0:03 |
| the full test set, three at a time | 12:01 (464 tests) | 8:05 (464 tests; 11:13 after the trimming alone) |

The peak memory of a build fell by more than half, and the twenty-one
libraries take half a minute more than the sixteen did. The
application's compile fell by a seventh only, and the three rows at `-O0`
say why: its imports cost two seconds, its 800 lines of set-up three, and
the 3,900 lines of the frame loop, one body of top-level statements, the
rest. Closure size was the cost while the closure was 60,000 lines; it is
not any more (§7).

**Checked:** after every cut the application built without a diagnostic and
the fifteen tests passed (`align_faces`, `column_levels`, `model_groups`,
`opening_frame_side`, `property_field_select`, `sketch_workplane_height`,
`member_tag_elements`, `member_centre_lines`, `ramp_tool`,
`extend_pick_walls`, `sheet_plan_parity`, `api_types`,
`beam_catalogue_choice`, `properties`, `section_projection`) with the 15 to
35 tests whose imports the cut changed; the full test set after the trimming
and on the final commit (464 of 464 pass both times); `build.sh dev-test align_faces
sheet_plan_parity api_types` builds the application with the three checks
in it and they pass (it stopped on a warning at `ui/shell/main.dl:461`
before, which is written unambiguously now); `scripts/check-layers.sh`; the
tools' own tests. **Not checked:** the application's window (no cut was
looked at on screen; the frame now crosses five more seams, and the veil
behind the Settings window and the unsaved-changes dialog is drawn by the
program just before the dialog instead of by the dialog), frame times, the
Windows workflow (its unit step reads the unit list from `build.sh` now and
checks the seams in one call; not run), `build.sh app` at `-O2`, the
installer.

Faults the cuts found:

- **Upward calls.** `ui/editor/bim_modify_options.dl` names the plan
  panel's screen layout record and `ui/shell/bim_view_projection.dl` calls
  `draw bim levels in section of`, which `bim_app_parts.dl` defines: a
  program compiles both because patterns resolve per program, a unit does
  not. The first went into the plan unit, the second into the shell unit.
- **A call to the compiler's graphics runtime.** The veil behind a dialog
  (`bim_ui_files.dl`) called `dynlex_graphics_draw_rectangle` by name. The
  compiler links that runtime only into a program that names it, so a
  library holding the call left every test that reached the library without
  the symbol. The function moved to `ui/shell/bim_window_veil.dl`, which
  only the program compiles, and the program draws the veil just before the
  dialog (the first thing the dialog drew). It is also the only call to that
  runtime in the tree, and it passes the frame's window where the runtime
  expects its own graphics state (the tree draws through
  `viewer/vulkan`): whether the veil has ever shown was not looked at, and
  the call was moved as it is.
- **The hand-written drawing facades** imported two generated facades for
  their types; inside a unit that would define patterns twice beside the
  below files. They import the records now; `drawing_seam` imports the two
  facades it had reached through them.
- **A call read as another pattern.** `append bim fill of rings …` matched
  `append bim fill of ring {ring} …` (a word that begins a longer word), so
  the seam missed the pattern called; `also:` names it in `units/plan/UNIT`.
- **A seam found too early.** When a file joined an existing unit, the seam
  was searched while its callers still imported the file itself, and the
  check then stored a fingerprint for a seam that missed what a test called.
  The check now compares the seam with the callers after pointing them at
  the facade and searches again when they call more, and repeats its pass
  over all units until it writes nothing.
- **The check became slow**, 63 s, because writing the below files compiled
  a regular expression per pattern per call (716,000 times); with the
  matchers kept it takes 12 s.

## 5c. Headroom for the model and the panels (measured, 2026-12-17, on `9433472c`)

**The problem.** The ceiling held, but with no room: the model unit's
closure was 29,951 lines and the panels unit's 29,997, so any feature that
touched either broke it. Each gave up a cohesive group of whole files to a
new unit; no file changed except in its import lines (written by
`unit_seam.py imports`).

- **connections**, directly above model: the model code that builds
  element geometry with the kernel and that no model file imports
  (`elements/connection`'s connection, component, detail and geometry files,
  `structural/steel`'s steel connections, base plates, plate meshes and
  swept perforations, `elements/linear/bim_profiles.dl`,
  `elements/object/bim_component.dl` and `mep/common/bim_network.dl`;
  14 files, 3,636 lines, 98 seam patterns). It takes the kernel imports of
  those files with it. The records they use stay in the model unit, so every
  unit above calls them downward. `the connection of … using …`, which only
  the moved files called before, is now on the model's seam and needed its
  `list:` element type.
- **windows**, directly above panels: the Drawing Rules window with its
  filters, the CAD export, the IFCX panel, the screens round the
  application's files and the keyboard shortcuts page (5 files, 4,294
  lines, 106 seam patterns). No file left in panels imports them; they call
  the widgets of `bim_ui.dl` through `units/windows/below/`.

| unit | closure before | after |
|---|---|---|
| model | 29,951 | 25,373 |
| connections (new) | — | 14,022 |
| panels | 29,997 | 24,227 |
| windows (new) | — | 21,968 |
| `ui/shell/main.dl` | 27,082 | 27,101 |

| run (empty `build/units`, kernel built) | before | after |
|---|---|---|
| `build.sh dev` | 3:45 (225 s CPU), 1.18 GB | 3:55 (228 s CPU), 1.16 GB |
| full test set, three at a time | not run | 16:03 (555 of 555 pass), 0.94 GB |

Two more libraries cost no measurable build time: each compiles a smaller
closure, and the program's own compile is unchanged.

**A fault the cut found.** A unit whose seam did not change kept its
facades and records as written, and they import the facades of the units
that held its files' imports at the time: after the move, nine units'
facades (scene, views, tools, editbase, editmiddle, editcore, properties,
plan, shell) still imported
`units/model/facade/…` files that no longer exist, so the tests reaching them failed to
compile while the application (which imports below files only) built.
`unit_seam.py check` now writes every unit's facades and records again
after its passes (no probe compile; about a second for all units) and
reports a unit whose files changed.

The other units' closures moved by at most 650 lines (their below files
were written again); the largest is now scene at 29,049.

## 5d. Headroom for the scene (measured, 2026-12-17, on `1b625259`)

**The problem.** By `1b625259` the scene unit's closure had grown to
29,413 lines. Its files form one import cycle round the dispatchers
(`generated/compose.dl` imports every module's `scene.dl`, which imports
`viewer/bim_scene.dl`, which imports the evaluation, which imports
`generated/compose.dl`), so the files that no scene file imports, the cut
of §5c, are only about 1,450 lines: not enough. The view definitions are
the other way round: the scene imports them, and they import nothing of
the scene, only the model.

- **viewdefs**, directly below scene (after model, connections and gpu):
  `views/common`'s view record and its rules, the category tree, the view
  filters, crops, callouts and hidden elements, and
  `views/drawings/bim_drawing_standard.dl` (7 files, 3,892 lines, 229 seam
  patterns). No file changed except in its import lines (written by
  `unit_seam.py imports`). The scene calls them through
  `units/scene/below/views/`; the scene's own seam fell from 443 to 214
  patterns, its entry from 1,921 to 1,092 lines.

| unit | closure before | after |
|---|---|---|
| scene | 29,413 | 24,701 |
| viewdefs (new) | — | 16,572 |
| `ui/shell/main.dl` | 27,353 | 27,368 |

The other units' closures moved by at most 15 lines. The largest unit
closures now are plan (28,445), model (27,351) and shell (26,673).

| run (empty `build/units`, kernel built) | before | after |
|---|---|---|
| `build.sh dev` | 3:45 (217 s CPU), 1.19 GB | 3:47 (219 s CPU), 1.19 GB |

**A fault the cut found.** A file that moves to a unit earlier in the order
than the unit that held it keeps its old facade until that unit is written
again, later in the same pass. The old facade defines each of the file's
patterns a second time, so the new unit's seam search found no caller at
all (0 patterns) and the scene, refreshed next, did not compile.
`unit_seam.py check` now removes, before its passes, the facades of files
a unit no longer holds. (When a file moves up, as in §5c, the old unit
comes first and its own refresh removed them in time.)

## 5e. Headroom for the plan, the model and the shell (measured, 2026-12-18, on `fdb0e396`)

**The problem.** By `fdb0e396` three units were close to the ceiling again:
plan 28,928 lines, model 28,774 and shell 28,281. A unit's closure has a
fixed part that does not shrink with its files (the kernel's shared source
and the library, about 10,200 lines, and the records of the units below,
about 5,500), so a unit holds about 8,000 lines of its own files, below
files and entry before it passes 24,000. Each of the three gave up a group to
a new unit; the files that moved changed in their import lines only (written
by `unit_seam.py imports`).

- **assemblies**, directly above model (below connections): the model code
  that derives an element's parts from its record and that no model file
  imports or calls: stairs, ramps and spiral flights
  (`architectural/stairs/bim_stair.dl`, `bim_ramp.dl`, `bim_stair_spiral.dl`,
  `bim_stair_types.dl`, `bim_system_cuts.dl`), the building system types and
  window constructions (`pattern/common/bim_system_types.dl`,
  `bim_window_construction.dl`), windows placed in openings
  (`architectural/openings/bim_window_actions.dl`, `bim_window_placement.dl`,
  `bim_opening_detail.dl`), precast corbels and bearing joints
  (`elements/linear/bim_corbels.dl`, `bim_precast_joints.dl`) and the
  reinforcement that hangs on them (`structural/rebar/bim_reinforcement_owner.dl`,
  `bim_reinforcement_voids.dl`, `bim_strands.dl`): 15 files, 5,494 lines,
  169 seam patterns. The group is the closure of `bim_stair.dl` upward
  within the model (a file that imports or calls a moved file moves too:
  `bim_strands.dl` calls the curtain-wall parts of `bim_stair.dl`), plus the
  precast group, which only the reinforcement owner calls. The model's seam
  fell from 790 to 631 patterns.
- **frame**, directly below shell: the parts of the frame that are functions
  (`ui/shell/bim_app_parts.dl`), the element drawings
  (`bim_element_drawing.dl`), the view projection (`bim_view_projection.dl`)
  and the reinforcement view (`structural/rebar/bim_reinforcement_view.dl`):
  4 files, 4,869 lines, 83 seam patterns. They form one import cycle that
  calls nothing else of the shell; the shell keeps the section and elevation
  editing (`bim_section_edit.dl`, `bim_section_move.dl`,
  `bim_view_dimensions.dl`, `bim_elevation_screen.dl`), the sheet renderer,
  the sheet workspace and title block editing, the plan zoom and the icon,
  and calls the frame through `units/shell/below/`.
- **plandraw**, directly below plan: what the plan draws of the model. The
  plan unit was one file of 7,352 lines (`bim_plan_panel.dl`) and five small
  ones, so no group of whole files was enough; the panel's top-level blocks
  (functions and records, each with the comment lines above it) were moved
  unchanged into three new files, chosen along the call graph so that no
  moved block calls a block that stays: `bim_plan_strokes.dl` (631 lines:
  the screen layout and camera records, the plan transform, strokes, fills,
  hatches, the section-mark helpers, mesh welding and feature edges),
  `bim_plan_elements.dl` (2,899: section marks, slabs, floor voids, shafts,
  spaces and room labels, north arrow and level marks, linear elements and
  their reinforcement, annotations, centre lines, pile tips, area measures,
  building systems and stairs) and `bim_plan_dimensions.dl` (786:
  dimensions, tags, folded components, plan lines of cut meshes, sketches and
  text notes). With them went `bim_plan_projection.dl` and
  `bim_filter_strokes.dl` whole: 5 files, 5,356 lines, 92 seam patterns. No
  line of a moved block changed; a local helper always moved with all its
  callers (that put the section marks with the room labels, which keep clear
  of them). The panel (3,183 lines) keeps the window's layout, schedules, cut
  faces and openings, grids, the visibility panel, the selection, the join
  icons and the previews drawn over the plan; the recording, the grid
  controls and the modify options stay with it.

| unit | closure before | after |
|---|---|---|
| model | 28,774 | 22,480 |
| assemblies (new) | — | 15,773 |
| plan | 28,928 | 22,888 |
| plandraw (new) | — | 23,803 |
| shell | 28,281 | 22,009 |
| frame (new) | — | 23,725 |
| `ui/shell/main.dl` | 27,760 | 27,854 |

The other units' closures moved by at most 145 lines (gpu and viewdefs fell
by 145 with the model's smaller records, viewpanel rose by 58). The five largest unit
closures now are editbase (26,738), automation (26,097), properties
(25,515), scene (25,096) and editcore (24,806); the program is 27,854.

| run (empty `build/units`, kernel built) | before | after |
|---|---|---|
| `build.sh dev` | 3:55 (227 s CPU), 1.21 GB | 3:55 (226 s CPU), 1.21 GB |
| full test set, three at a time | not run | 12:29 (616 of 616 pass), 0.96 GB |

Three more libraries cost no measurable build time: what the three units
compiled before is now compiled in six smaller closures.

**What the cut needed.** Moving functions out of a file that stays in its
unit leaves them in that file's facade until the unit is written again; the
facade then defines each moved pattern a second time and the new unit's seam
search finds no caller for it (the fault of §5d, for functions instead of
files). The stale facade (`units/plan/facade/ui/panels/bim_plan_panel.dl`)
was removed by hand before `unit_seam.py check`. Thirteen patterns that only
their own unit called before (ten of the plan panel, three of the frame), now on a seam, take a list parameter: their element
types are `list:` lines in `units/plandraw/UNIT` and `units/frame/UNIT`
(found with `unit_seam.py lists`, the rest read from the code).

**Not done.** `ui/shell/main.dl`, the program, is 27,854 lines; it is not a
library and its closure is what it calls of every unit, so none of these
cuts shrinks it. Its frame loop is top-level code, not functions, so moving
handler groups out of it is not a pure move (§7a); it stays under the
ceiling and was not touched. (Done since: §5f.)

## 5f. The program's frame loop as a unit, and the phased views' memory (measured, 2026-12-18, on `4e07804d`)

**The memory.** The peak of `bash build.sh dev` from an empty unit
directory was 1.22 GB for weeks and 1.42 GB at `4e07804d`, the merge of
the phased views (`agent/phasing-2`). Each compiler call timed alone
(`/usr/bin/time` round every call of a copy of `build.sh`) put all of the
rise in one call, the program's (`dynlex ui/shell/main.dl -O1 -g`): 24.4 s
and 1,222,148 KB at `a5788959`, 28.8 s and 1,422,900 KB at `4e07804d`. No
library unit's peak passes 0.85 GB (the kernel library's); the frame unit
rose from 0.62 to 0.72 GB. The cause: six calls of the frame loop drew a
view through `the bim editor seen in view numbered … of (studio's editor)`
(and `… in model view of`), an editor record returned by value into the
program. Each call site takes the record out of the seam's block (`the
unit result at`, `units/seam.dl`: a copy, then the block destroyed) and
releases the temporary after the call, every list of its model and
evaluation; that this is what the compile pays for is read from the
generated code, not measured apart. The fix is measured. The frame and shell units now carry the five
patterns the program calls instead (`the bim phased scene meshes of`,
`record bim phased plan of`, `refresh bim phased section projection in`,
`draw bim phased section of`, `draw bim phased elevation of`): they take
`studio's editor` as the program passed it before and make the view's
editor inside the library. The program's compile: 24.7 s and 1,225,668
KB; the screens of plans, section, elevations, 3D view and a sheet are
the same pixel for pixel.

**The closure.** The program's closure was 28,031 lines and grew with
every command, because all of its frame handling is top-level code in
`main.dl` (5,533 lines, a loop of 4,345). Splitting units leaves it
untouched (§5e); only lines that leave `main.dl` and the calls only they
made (a below stub of about five lines each) take it down. A new library
unit, **studio**, stands directly above shell and below the program. It
holds the frame state record (`a bim shell state record`, moved unchanged
to `ui/shell/bim_shell_state.dl`, with `a bim frame span record` for the
profile's figures) and the loop's handler groups as functions that take
the state by pointer, each moved in its own commit, in seventeen files
`ui/shell/bim_frame_*.dl`:

| group (file) | lines moved | program's closure after |
|---|---|---|
| start (`4e07804d`) | — | 28,031 |
| a click in the chrome: ribbon, rail, headings, browser and Model Explorer rows (`chrome`) | 204 | 27,658 |
| file screens and file commands: new, open, recent, save, save as (`files`) | 154 | 27,468 |
| the API's and the command line's requests of the window (`requests`) | 120 | 27,322 |
| the command keys: exports, tiling, dialogs, the editor's keys (`keys`) | 315 | 26,810 |
| the view keys: section box, isolated storey, previous zoom, imports, Drawing Rules, sheet board (`view_keys`) | 233 | 26,505 |
| the keys gathered as command codes (`gather`) | 90 | 26,372 |
| the dialogs' keys: IFC tab, type manager, settings, grid popup, command line, context menu (`dialog_keys`) | 194 | 26,101 |
| the 3D view drawn (`model_view`) | 254 | 25,657 |
| the chrome drawn (`chrome_draw`) | 226 | 25,249 |
| the lower panes drawn: section, schedule, sheet, board (`panes`) | 99 | 25,060 |
| the pointer in the section pane (`section_pointer`) | 116 | 24,841 |
| a press in the 3D view while a tool draws (`view_press`) | 121 | 24,704 |
| a right click's menus (`context`) | 81 | 24,616 |
| the 3D view's cube, keypad, flights, level extents, box faces (`view_pointer`) | 127 | 24,418 |
| the gizmo, Align and the grips (`gizmo`) | 120 | 24,174 |
| the left button released (`release`) | 91 | 23,969 |
| the pointer over the 3D view while a tool draws (`view_hover`) | 89 | 23,803 |

`main.dl` is now 2,611 lines (a loop of 1,734); the studio unit's
closure is 24,706 lines.

**How a group moves.** A group is a run of the loop's first-level
statements, or the body of one `if` whose condition stays in the loop. Its
lines move unchanged and only their indentation changes; the function's
parameters carry the names the lines use. A script listed for each group
the loop variables it reads that are set before it and those it sets that
the loop reads after it; the second list decides the shape:

- nothing read after: a plain action (most groups);
- one value read after: the function returns it, and a variable the group
  also reads goes in under another name and is copied to its old name on
  the first line (`panelClicked`, `typeManagerOwnsFrame`, `gridAddApply`,
  the 3D view's flags key), so that no parameter is assigned to;
- the profile's figures: `a bim frame span record` (when a part began, how
  long it took) or, for the 3D view's two, `a bim frame times record`.

The frame's key lists go by pointer (`list:` lines in `units/studio/UNIT`
give their element type), so `clear`, `append` and `free` act on the
loop's own list, as they did. No group reads a field it passed as an
argument after a call changed it: the state goes in as one pointer, and
every other argument is a loop variable. A pattern word never names a
parameter, and never `it`.

**What stays in `main.dl`.** The start (`the bim shell state at start`,
760 lines) calls the self-test entry (`generated/self_test.dl`, which
`build.sh dev-test` rewrites), the version (`generated/version.dl`, new
with every commit) and the window style of the platform
(`generated/platform.dl`, before the loading screens, so that a dark
title bar does not flash light): all three are the program's own files
(`units/app/UNIT`), so the start stays. So do the start screen, File menu
and dialogs drawn over everything (they draw the veil,
`ui/shell/bim_window_veil.dl`, the program's one call into the compiler's
graphics runtime), the frame's layout, the meshing and uploads, the plan
pane, the navigation drags and the wheel, and the end of the frame. Each
is a group the same way when the program needs room again.

**What the cut needed.** The grid popup's unit
(`bim grid spacing popup unit`, a constant copied into the studio's below
file) names another constant, `bim millimetre unit`, that the below
writer does not follow: `units/studio/UNIT` lists it as a `below:`
pattern.

| run | before (`4e07804d`) | after |
|---|---|---|
| `build.sh dev` from an empty build directory: the compiler calls, summed, and the peak | 247.9 s, 1,422,900 KB (238.2 s, 1,222,148 KB at `a5788959`) | 236.2 s, 871,660 KB |
| the program's compile (`-O1 -g`) | 28.8 s, 1,422,900 KB | 11.8 s, 871,660 KB |
| the studio unit's compile (`-O2`) | — | 5.3 s, 543,572 KB |
| closure of `ui/shell/main.dl` | 28,031 | 23,803 |

The other units' closures did not change, except frame (24,278 to
24,324) and shell (22,241 to 22,264) by the phased views' patterns. The
program's compile is now the shortest of the large ones and no longer
the build's peak: the kernel library's (0.84 GB) and the program's
(0.87 GB) are.

The figures are of one run each on the same machine; other builds there
waited on the compiler lock, whose wait is not in the compiler calls' sum.
`build.sh dev` from an empty build directory took 238.96 s and peaked at
869,164 KB on the result (258.9 s and 1,222,148 KB at `a5788959`, 269.1 s
and 1,422,900 KB at `4e07804d`); the full test set, three at a time,
passed (635 of 635, 13:04, 0.92 GB).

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

## 7. What remains

Every compile unit is under the ceiling (**measured**): the twenty
libraries at most 29,857 lines, the program 25,084, the kernel library
32,231 (§6, not touched here).

**The frame loop of `main.dl`** (as it stood; §7a has what was found and
done). `ui/shell/main.dl` was 4,694 lines of
top-level statements and no function: 800 lines of set-up and one
`loop while window remains open` of 3,900 lines with 494 statements at its
first level, 330 variables set before it and 640 names set in all. It compiles in 2:52 at `-O0`
(**measured**), of which its imports are 0:02 and the set-up 0:03: the
compiler's cost grows much faster than the size of one body, as it does
with the size of a closure. This, not the closure, is now what
`build.sh dev` waits for after any change (3:15, of which the application
3:02). The remedy is the one already applied to the 1,300 lines that became
`bim_app_parts.dl`: the stages of the frame as functions in the shell unit
(or a unit above it), with the frame's state in records they take by
pointer. It is not code motion: the loop's variables have to become record
members first. **Estimated**, from the cost of `bim_app_parts.dl`'s 2,158
lines in the shell unit (the whole library compiles in 0:06): the same
3,900 lines as functions of 100 to 300 lines would compile in well under a
minute. Not started.

## 7a. The frame loop, measured and remedied (2026-12-02, on `4adc2d76`)

§7 took the loop's length for the cause and functions for the remedy. The
measurement (`docs/notes/top-level-variables-compile-cost.md`, every figure
**measured**) says otherwise:

- All of the compile is type inference, and most of it the copying,
  comparing and freeing of one structure: the inference's entry for every
  variable in scope (what it may point at). A statement is inferred in
  trials, each of which copies all entries on its first write, and every
  `if` merges its branches into a new set. Around the loop's last
  statements stood 1,000 variables with 31,000 entries between them.
- The cost is not spread evenly: the loop's first 360 first-level
  statements (3,104 lines) compile in 30 s, the last 80 (270 lines, the
  calls that draw the interface, ten to twenty arguments each) take 129 s.
  One of those calls alone after the set-up costs nothing measurable. A
  statement costs its attempts times the state at that point.
- So the remedy is fewer variables, not shorter bodies. The 304 variables
  of the set-up that the loop or the lines after it use became the members
  of `a bim shell state record`; the set-up became the function that
  returns it (`the bim shell state at start`, its lines unchanged); the
  loop reads and writes `studio's NAME`. The loop is still one top-level
  body of 3,900 lines, with its 676 temporaries as variables; the entries
  fell to 2,148.

| | before | after |
|---|---|---|
| `dynlex ui/shell/main.dl -O0` | 169.9 s, 0.56 GB | 9.6 s, 0.56 GB |
| `build.sh dev` (`-O1 -g`) after a change of `main.dl` | 3:15 | 21 to 34 s (two runs), 1.10 GB |
| `build.sh dev` from an empty build directory | 6:03 (362.6 s, 1.23 GB) | 3:19 (199.2 s, 1.10 GB) |
| closure of `ui/shell/main.dl` | 25,084 | 25,410 |

`tools/frame_state.py` wrote the change from the program in its earlier
form and writes it again for a branch that still has that form: member
types from the compiler (a probe function per variable, as the seam's),
a word such as `editor` told apart as variable or pattern word by the
patterns of the closure, every use in brackets so that no expression gains
an operand. One line of the program was changed by hand first: the import
named on the command line is started by the loop's first frame, because
its thread holds the address of the job record, which now stands in the
state record and not in a variable of the set-up.

The stages of the frame as functions of the shell unit are still possible
and no longer needed for the build; they would take the loop out of every
build of the program (**estimated** some seconds of the 9.6) and would
need the loop's temporaries that cross a stage in a record too.

**The model unit**, 29,857 lines, is the nearest to the ceiling and the one
unit the trimming could not help (it calls no unit). Its next feature needs
a file moved out or the unit split in two (the model record and bim below,
the disciplines' model code above).

**The records.** A unit above the editor still compiles 4,400 to 5,500
lines of the lower units' record classes whole (`units/gpu/records.dl`
alone 1,139) and, through them, the kernel's shared source (7,514, §6).
Trimming them as the facades were would need the classes a unit names and
the classes those name; **estimated** 2,000 to 3,000 lines a unit, not
measured. No unit needs it today.

**The veil** (§5b): the one call to the compiler's graphics runtime, which
keeps a file with the program. Drawing it through `viewer/vulkan` like the
rest of the interface would let it return to `bim_ui_files.dl`; that
changes what is on screen and needs a look at the window.

**The drawing unit** is still written by hand (§2) and not trimmed; at
21,633 lines it has no need.

## 8. Verdict

**Done:** twenty library units of at most 29,857 lines each and a program
of 25,084 (the application's closure was 133,195 lines at the start, 60,789
before this round); the generator that writes and keeps their seams, and
now each unit's own view of the units below it, which took 5,000 to 8,400
lines off every unit above the library units and is why the panels fit
unsplit; a build that needs 1.23 GB where it needed 2.85 GB (6.69 GB at the
start); a full test set of 8:05 (12:01 before this round).

**Decided and done (2026-12-02):** the split of `bim_editor_core.dl`
(§5a); to go on to the ceiling for every unit (§5b). The split of
`bim_ui.dl` and `bim_plan_panel.dl` that §8 recommended before was not
needed and not done.

**Build time, gained after all (§7a):** the units alone left `build.sh dev`
at 6:01 from an empty build directory and 3:15 after a change, the
application's own 3:02 being the frame loop of `main.dl`. With the loop's
state in one record the program compiles in 9.6 s at `-O0`, and
`build.sh dev` takes 21 to 34 s after a change of `main.dl` and 3:19 from
an empty build directory, nearly all of that the twenty libraries.

**Recommendation:** nothing further for the build after an edit. The
kernel library (§6) is the last unit above 30,000 lines; the frame's stages
as functions (§7a) are a matter of reading the program, not of build time.
