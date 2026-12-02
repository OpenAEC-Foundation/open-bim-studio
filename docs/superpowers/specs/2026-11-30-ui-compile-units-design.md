# UI compile units: the application in parts of at most 30,000 lines

**Decision question:** How is the application, one compile unit whose import
closure was 133,195 lines (besides the 32,231-line kernel library), split
into compile units whose import closures are each at most 30,000 lines,
joined by C-ABI seams that carry scalars and pointers only; in which order,
and what does each cut need?

**Status:** in progress. Fifteen units are cut: the eight library units of
§5 and, on `agent/ui-units-2`, the editor and the properties panel in seven
(§5a), after `ui/editor/bim_editor_core.dl` was split along its call graph.
The panels, the shell and the automation are not cut: two panel files do not
fit a unit as files (§7), which needs the next decision (§8).
**Date:** 2026-11-30, updated 2026-12-01 and 2026-12-02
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
twelve minutes. What is left is the
panels, the shell and the automation, about 32,000 lines: `bim_ui.dl` and
`bim_plan_panel.dl` are each too large for a unit as one file (§7, §8).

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
- **The build.** `build.sh` runs `unit_seam.py check` for all units in one
  call (a fingerprint of each unit's headers, classes, callers and the list
  element types of its patterns, read from one search of the tree's call
  sites; on a change it writes the seam again, which the change's author
  commits),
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

## 7. What remains: the panels, the shell, the automation

The application's closure is 60,789 lines (**measured**): ui/panels 17,842,
facades and records 16,336, ui/shell 8,661, kernel shared source 7,514,
ui/properties 2,911 (the type manager), automation 2,648, the libraries
2,682, a few smaller files.

The fixed cost of a unit is larger than §7 first estimated (15,000 to
18,000): **measured** 20,700 lines for a unit on the library units (kernel
shared source 7,514, facades and records about 10,300, libraries 2,700),
23,700 for one on the editor core and 25,200 for one on the editor unit. A
unit above the editor therefore holds at most about 4,500 lines of its own,
its `exposed.dl` included (5.6 to 6.1 lines per exposed function,
**measured** on the three largest seams).

What that means for the units planned here (closures **measured** with
`import_closure.py unit` on the tree with the editor cut; a unit's
`exposed.dl` comes on top):

| planned unit | contents | own lines | closure |
|---|---|---|---|
| panels, lower | `bim_ui.dl` with `bim_ui_layout.dl` | 4,682 | 29,891 measured, and about 410 lines of `exposed.dl` for its 70 called functions (**estimated** from the measured seam): about 30,300 |
| panels, plan | `bim_plan_panel.dl` | 6,339 | 36,555 measured with `bim_ui.dl` in it; about 32,500 with `bim_ui.dl` cut (**estimated**) |
| panels, view | `bim_view_panel.dl` | 3,255 | 40,005 measured: it imports the plan panel |
| type manager, automation | `bim_type_manager.dl`, `bim_api.dl`, `bim_sentences.dl` | 5,475 | 32,963 and 35,637 measured: both import `bim_ui.dl` |
| shell | `bim_app_parts.dl` and the rest of ui/shell | 3,970 | 43,663 measured: it imports the view panel |

So no unit above the editor fits while `bim_ui.dl` (4,587 lines) and
`bim_plan_panel.dl` (6,339) are single files: the first is 300 lines over
on its own, the second 2,500, and everything else imports one of them.
Neither was cut (the rule was not to force a unit that does not fit). Two
small files beside them fit a unit of their own (`bim_rules_window.dl` and
`bim_cad_export.dl`, 752 lines, closure about 26,500) and were left: a seam
for 1% of the program.

The same split would make them fit. `tools/split_editor_core.py --core FILE`
plans it without writing (**measured**):

| file | lower part | upper part | functions of the lower part the upper calls |
|---|---|---|---|
| `ui/panels/bim_ui.dl` | 2,387 | 2,175 | 27 |
| `ui/panels/bim_plan_panel.dl` | 3,298 | 3,005 | 88 |

With both split, the panels become four or five units (**estimated**: two
of `bim_ui`, two of the plan panel with projection and recording, one of
the view panel), the type manager with the automation one, the shell's
files besides `main.dl` one. `ui/shell/main.dl` stays the program: 4,691
lines, of which the tool finds 718 that are definitions calling nothing
else in the file; on a fixed cost of about 25,200 and the facades of six or
seven more units its closure would be about 32,000 to 33,000 lines
(**estimated**), so the ceiling there needs its functions moved out as well.

## 8. Verdict

**Done:** fifteen units of at most 29,857 lines each (eight library units,
seven of the editor and the properties panel), the generator that writes and
keeps their seams, the script that splits the editor core and can redo it,
an application that compiles in 3:32 (7:37 before the editor cuts; with its
libraries from an empty build directory 6:03, before 10:04), and a full test
set of twelve minutes.

**Decided and done (2026-12-02):** the split of `bim_editor_core.dl` this
section recommended, in three files rather than two (§5a).

**Needs a decision:** the panels do not fit as they are. `bim_ui.dl` and
`bim_plan_panel.dl` are each larger than a unit above the editor can hold
(§7), and the view panel, the type manager, the automation and the shell
all import one of them, so none of those can be cut first. The application
stays at 60,789 lines until they are split.

**Recommendation:** split `ui/panels/bim_ui.dl` and
`ui/panels/bim_plan_panel.dl` with the same script, each in two files (the
plan in §7 shows clean boundaries: 27 and 88 functions cross), then cut the
panels, the type manager with the automation, and the shell's files as
units. **Estimated** from the seven cuts done (25 minutes each with the
application build and the tests): one day, and an application closure of
about 32,000 to 33,000 lines, `main.dl`'s own. The properties unit (29,649)
and the editor unit (29,366) stand close to the ceiling: the next feature
in `bim_editor_properties.dl` or `bim_editor.dl` will need a file moved to
a unit below, or the properties panel split the same way. The largest lever
on every unit is the fixed cost: the kernel's shared source (7,514 lines in
each closure, §6) and the facades each unit file imports whole (a facade
per file, where a caller needs a few patterns of it).
