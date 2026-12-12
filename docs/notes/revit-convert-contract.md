# The Revit reader's output: format `rvt-convert`, version 1

This is the interface between the Revit reader (a separate executable built on
[rvt-dll](https://github.com/OpenAEC-Foundation/rvt-dll), today the spike
`spikes/rvt-port/`) and Open BIM Studio's importer
(`exchange/ifcx/bim_revit_import.dl`). The reader writes one JSON document;
the importer reads nothing else. Why it is a file and a process, and not a
library or a port, is argued in
[`docs/research/revit-files-open-and-change.md`](../research/revit-files-open-and-change.md).

## The command

```
rvt-port convert IN.rvt OUT.json     exit 0: OUT.json is complete
                                     exit 1: one line on standard error, "rvt-port: <reason>"
                                     exit 2: wrong arguments
rvt-port --version                   "rvt-port <version> convert-format <n> rvt-dll <revision>"
```

The reader writes `OUT.json.part` and renames it into place, so `OUT.json`
never exists half written. It reads `IN.rvt` and writes nothing else. It
never writes a Revit file: the library has no writer.

## Versioning

`format` is the text `rvt-convert`; `version` is a whole number. A reader
raises it when a member changes meaning or disappears. Adding a member does
not raise it: an importer ignores members it does not know, and treats every
member below as optional (a missing list is an empty list). An importer
refuses a document whose `format` differs or whose `version` is higher than
the one it knows, naming both numbers.

## Units and axes

`units.length` is `"ft"` or `"m"`, `units.angle` is `"rad"`. Version 1
readers write `"ft"`: every length in the document is as the library gives
it, in Revit's internal feet, and the importer converts in one place.
Coordinates are model coordinates, Z up. Element ids are Revit element ids;
`-1` or `null` is "none".

## Members

Marked **library**: the record is the library's own serialisation
(`crates/rvt-model/src/lib.rs` at the pinned revision), unchanged. Marked
**reader**: assembled by the reader from the library's generic object view or
its viewer scene. Marked **reserved**: no reader fills it yet; it is in the
contract so that the importer, which is tested against it, needs no change
when a reader does.

| Member | Source | Content |
|---|---|---|
| `format`, `version` | reader | `"rvt-convert"`, `1` |
| `reader` | reader | `name`, `version`, `library`, `library_rev` |
| `source` | reader | `file` (name only, no folder), `revit_version` (year), `bits`, `element_count`, `has_object_records` |
| `units` | reader | `length`, `angle` |
| `levels` | library `Level` | `id`, `name`, `elevation` |
| `grids` | reader | `id`, `name`, and for straight grids `a` and `b` (each `[x, y]`); an arc grid has neither |
| `materials` | reader | the materials the compound types' layers name: `id`, `name`, `rgb` (`[r, g, b]`, 0 to 255) |
| `compound_types` | library `CompoundType` | `id`, `cat` (category id), `name`, `width`, `layers`: `function`, `material` (id), `width` |
| `walls` | library `Wall` | `id`, `type`, `base_level`, `top_level`, `base_offset`, `top_offset`, `height`, `p0`, `p1`, optional `curve` (arc: `C`, `r`, `X`, `Y`, `t0`, `t1`), `in_place`, optional `stacked`, `stacked_parent`, `curtain_panel` |
| `floors`, `ceilings` | library `Floor` | `id`, `level`, `type`, `offset`, `thickness`, `curves` (the boundary loops' curves in table order) |
| `roofs` | library `Roof` | `id`, `kind` (`footprint` or `extrusion`), `level`, `type`, `offset`, `thickness`, `edges` (a curve with `slope` and `angle`) |
| `columns` | library `Column` | `id`, `cat`, `base_level`, `base_offset`, `top_level`, `top_offset`, `height` |
| `instances` | library `Instance` | `id`, `cat`, `O` (origin), `M` (rotation, row-major), `type` (symbol id), `level`, `hand_flipped`, `facing_flipped` |
| `hosted` | library `Hosted` | `id`, `level`, `host`, `host_param`, optional `sill` |
| `stairs` | library `Stair` | `id`, `base_level`, `top_level`, `risers`, `runs` (ids), `run_geometry` (per run id: lists of curves by kind, `path` among them) |
| `stairs_runs` | library `StairsRun` | `id`, `stairs`, `width`, `base_elevation`, `top_elevation` |
| `railings` | library `Railing` | `id`, `level`, `host`, `path` (curves), `height` |
| `segments`, `systems` | library `Segment`, `MepSystem` | straight ducts, pipes, trays and conduits; the systems' names. Carried, not yet mapped by the importer: these elements arrive through `elements` as meshes |
| `beams` | **reserved** | `id`, `level`, `p0`, `p1` (`[x, y, z]`), `width`, `depth`, optional `name`, `material` |
| `rooms` | **reserved** | `id`, `level`, `name`, `number`, `height`, `boundary` (`[[x, y], ...]`, one closed outline without its first point repeated) |
| `elements` | reader | every element the library's viewer scene draws: `id`, `category` (id), `category_name` (the scene's batch: "Walls", "Doors", ...), `class` (schema class), `bbox` (`[xmin, ymin, zmin, xmax, ymax, zmax]`), `props` (`type`, `family`, `level`, `materials`: names), `params` (stored parameter values: `param` id, `kind`, `value`, and `name` for project, shared and family parameters), `mesh` |
| `loose_meshes` | reader | what the scene draws without saying which element is where: `name`, `mesh` |
| `undrawn` | reader | the elements of the file that are in no mesh, counted per category id: `category`, `count` |

A curve is the library's `Curve`: `type` (`line`, `arc`, `ellipse`, `circle`
and the spline kinds), `p0`, `p1`, and for an arc `C`, `r`, `X`, `Y`, `t0`,
`t1`: the point at parameter `t` is `C + r (cos t X + sin t Y)`.

A `mesh` is `{"points": [x, y, z, x, y, z, ...], "triangles": [i, j, k, ...]}`:
point numbers from 0, three per triangle. The version 1 reader takes meshes
from the library's viewer scene, which is in single precision.

## What a version 1 reader does not give

Stated here so that nobody reads more into the document than is in it.

- **Names of categories and built-in parameters.** The library has no table
  of either. `category_name` is the name of the scene's batch (a handful of
  categories); a built-in parameter has an id and no name.
- **Computed parameters** (length, area, volume): only values stored on the
  element.
- **Rooms and beams.** The library has no reader for room boundaries or for
  the axis of a structural framing member. Beams arrive as meshes, rooms not
  at all (they have no saved graphics).
- **Sizes of doors, windows and columns.** The typed records carry placement,
  not the family's dimensions. The importer derives sizes from `bbox` and says
  so in its report.
- **Which line of a wall its location line is** (centre, core face, finish
  face). `p0` and `p1` are the stored location line; the importer takes it as
  the centreline.
- **Exact solids.** Geometry is typed curves or triangles.

## Example

The smallest valid document, as the reader writes it for a compound file
without streams (the spike's self-test):

```json
{"format":"rvt-convert","version":1,
 "reader":{"name":"rvt-port","version":"0.0.0","library":"rvt-dll","library_rev":"d055526424d6c1d8fcff9c3a72613879eaa5df1f"},
 "source":{"file":"empty-container.bin","revit_version":null,"bits":null,"element_count":0,"has_object_records":false},
 "units":{"length":"ft","angle":"rad"},
 "levels":[],"grids":[],"materials":[],"compound_types":[],"walls":[],"floors":[],"ceilings":[],"roofs":[],
 "columns":[],"instances":[],"hosted":[],"stairs":[],"stairs_runs":[],"railings":[],"segments":[],"systems":[],
 "beams":[],"rooms":[],"elements":[],"loose_meshes":[],"undrawn":[]}
```

Hand-written fixtures that exercise every member are in
`exchange/ifcx/tests/fixtures/revit/`.
