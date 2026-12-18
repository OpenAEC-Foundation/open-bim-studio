# Layering: the import direction between modules

Since the module split of 2026-10-28 (`docs/superpowers/specs/2026-10-28-module-split-design.md`)
`scripts/check-layers.sh` checks the six module layers: a file may import its own
module, the kernel, `lib/` and lower layers; programs (`ui/shell`, tests) import
anything. The edges the tree still carries from before the split are recorded in
`scripts/layer-baseline.txt` (104 on 2026-10-28, most of them the editor framework
importing element modules and the viewer importing the model); the check fails on a
new edge, never on a known one, so the count can only go down. Removing a baseline
edge is each module owner's work when the module's records and extension points move
behind the generated composition.

## The unit layering of stage 1 (2026-10-27), superseded

`scripts/check-layers.sh` enforces the direction of the design
(`docs/superpowers/specs/2026-10-27-restructuring-design.md` §5): kernel →
kernel, lib; model → model, kernel, lib; formats and graphics → themselves,
each other, model, kernel, lib; editor → editor, graphics, formats, model,
kernel, lib and app. The application, automation, tests and tools import
anything. The script prints every forbidden edge and exits non-zero.

## Repaired in stage 1 (2026-10-27)

- `bim_section_gpu` imported the view panel: moved to `app/`.
- `bim_drawing_rules` and `bim_images` imported the editor: moved to `editor/`.
- `bim_clash` imported the scene, and `bim_schedule` imports clash: both moved
  to `graphics/`.
- The GPU example imported the editor: moved to `tools/gpu_example/`.
- The scene mesh record, the category colouring, the id base of imported
  elements and the triangulation of a free mesh moved from the scene to
  `model/bim_mesh.dl`, so the importers and the IFC writers no longer depend on
  the scene for those. `bim_import` keeps importing the scene all the same:
  the readers built on it (`bim_ifc_read`, `bim_ifcx_read`, `bim_ifc_promote`,
  `bim_ifc_native`) and their tests use scene helpers such as `the bim metres
  text of` through that import, and a smaller closure silently removes
  definitions a pattern call needs (found by the final review). Cutting the
  edge needs every such call listed first; the compiler is the only tool that
  finds them.
- `bim_steel_profiles` imported the `.bim` reader for the real and whole
  number readers: those moved to `model/bim_readings.dl`.

## Left, by design

- `formats/bim_ifcx.dl` and `formats/bim_ifc.dl` import `graphics/bim_scene.dl`:
  the IFCX writer tessellates the evaluation through the scene builder (`the
  bim scene meshes of … layered true`), and the IFC writer shapes linear
  members through the scene's `the bim linear shape of … cut by …`. The
  direction formats → graphics is allowed today; cutting formats as its own
  unit (design §10, stage 6) first needs that tessellation and shaping below
  the scene, in the model or the kernel seam.
- The nine editor → app imports the design leaves (`bim_api`, `bim_grid_controls`,
  `bim_model_explorer`, `bim_modify_options`, `bim_modify_preview`,
  `bim_type_manager`, `bim_ui_files` import `app/bim_ui.dl`, `bim_plan_panel.dl`
  or `bim_view_panel.dl`): editor and app are one unit.

## Localisation foundation (issue #157)

The localisation module is layer 1: UTF-8 decoding and message catalogues depend
only on the standard library. Both rendering and the application consume it.
Regional catalogues remain data; BIM type factories belong to their domain
modules. This removes the unused BIM dependency instead of introducing a
renderer-to-service exception in the baseline.

## Library units (2026-11-30)

The units of `docs/superpowers/specs/2026-11-30-ui-compile-units-design.md`
(`units/<name>/UNIT`) are compiled only in their libraries; every other file
imports a unit file's facade, `units/<name>/facade/<path>`, never the file.
`scripts/check-layers.sh` refuses a direct import and places the facades in
layer 1. Units form an acyclic graph (model, gpu, scene, views; files, ifc,
ifcwrite; drawing): each unit's record classes are copied for its callers,
and in a cycle a library would compile its own classes twice. Cutting the
model and the services out removed 61 baseline edges (103 to 42).

The editor and the properties panel followed on 2026-12-02 as seven units on
top of those (tools; editbase, editmiddle, editcore, the three files
`tools/split_editor_core.py` cuts the editor core into; edithelp; properties;
editor), which removed seven more edges (42 to 35).

Since 2026-12-02 a file inside a unit imports another unit's file through
its own unit's below file, `units/<its unit>/below/<path>` (the patterns of
that file's facade that the unit's files call, and no others); a program's
or a test's file imports the facade. `tools/unit_seam.py imports` writes
every such import as it must be, and `scripts/check-layers.sh` refuses a
facade import inside a unit and a below import outside its unit. The panels,
the plan panel, the view panel, the automation and the shell became five
more units (panels, plan, viewpanel, automation, shell), which removed five
more edges (35 to 30); `units/app/UNIT` lists the program's own files.
On 2026-12-17 the model and the panels units each gave up a group of files
to a new unit directly above them (connections above model, windows above
panels), so both have headroom under the 30,000-line ceiling.
Later that day the scene unit gave up the view definitions (`views/common`
and the drawing standards) to a new unit directly below it, viewdefs, which
stands on the model alone; the scene calls it through its below files.
On 2026-12-18 three more units gave up groups to new units: the model the
code that derives elements' parts (stairs, building systems, windows in
openings, precast corbels and joints, the reinforcement on them) to
assemblies, directly above it; the plan what it draws of the model (the plan
panel's drawing functions, moved whole into three new files, with the
projection and the filter strokes) to plandraw, directly below it; the shell
the frame's parts, the element drawings and the view projection to frame,
directly below it.
Later on 2026-12-18 the program gave up most of its frame loop to a new
unit, studio, directly above shell and below the program: the frame state
record and the loop's handler groups as functions taking it by pointer
(`ui/shell/bim_shell_state.dl` and `ui/shell/bim_frame_*.dl`). The program
calls them through `units/app/below/`, as it calls every unit; the start,
which calls the program's own generated files, stays in `main.dl`.
