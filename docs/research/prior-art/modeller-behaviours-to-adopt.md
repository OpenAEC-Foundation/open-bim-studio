# Other BIM modellers: behaviours to adopt next

**Decision question:** Which concrete behaviours and features of other BIM modellers should Open
BIM Studio adopt next, and in what order?

**Status:** under review
**Author:** research agent, for the maintainers
**Last updated:** 2026-12-13
**Serves:** the UI improvement list worked through in December 2026; the product roadmap's
structural-plan MVP ([`../../roadmap.md`](../../roadmap.md)). No ADR depends on it.
**Read against:** Open BIM Studio at commit `10a2cf43`, as described by
[`../../wiki/User-guide.md`](../../wiki/User-guide.md).

---

## Summary

The most useful single source is Lapin, an MIT-licensed IFC-native modeller whose user guide
documents click flows at the level of keys and grips; it is not a product with a "free edition" but
free and open source as a whole. The top of the list is not new element kinds but **interaction
around what already exists**: temporary dimensions that move the element when typed, Tab to cycle
what lies under the pointer, a keyboard-shortcut dialog, rule-based view filters, an underlay of
another storey and copy-to-storeys. Everything here is *claimed* from documentation; nothing was
tried in a running program.

## Scope and method

Scope is what a user touches: modelling tools and their click flows, editing, views, annotation,
sheets, types and libraries, keys and command entry, selection and menus, MEP and structure,
exchange, extensions and collaboration. Kernel, performance and data-model questions are out of
scope; the earlier notes ([`revit.md`](revit.md), [`bonsai.md`](bonsai.md),
[`synthesis.md`](synthesis.md)) answer *why BIM modelling is slow* and are not repeated.

Evidence labels follow [`../README.md`](../README.md):

- **claimed** — the product's documentation or a named third party states it. Nearly every row.
- **inferred** — our reasoning; used for "Open BIM Studio today", which was read from the user
  guide and a text search of `ui/` and `views/` at `10a2cf43`, not from the running application.
  "Not found" therefore means *not in the guide and not found by search*, not *proven absent*.
- **measured** — none. No program was installed or run, and no file was downloaded.

Documentation versions read: Lapin user guide as served on 2026-12-12/13 (its pages state their
pictures are from build `6d7e6d761`, 2026-12-12); Revit help 2014–2026 (the page cited names its
year in the URL); Archicad help 21; BricsCAD BIM help (current, unversioned URL); Vectorworks help
2024–2025; Bonsai documentation (stable); the FreeCAD wiki through a third-party HTML mirror, as
the wiki itself refused the page reader; Rayon documentation; AEC Magazine articles for Qonic and
Motif, for which no public manual was found.

## Lapin

The maintainer named Lapin, so it gets its own section.

### What it is, and what could be verified

| Point | Finding | Evidence | Source |
|---|---|---|---|
| Nature | "a BIM modeller for architects and engineers": walls, floors, roofs, doors and windows drawn in plan; the 3D model, sections, elevations and sheets follow | claimed | [guide index](https://lapin.ciuntucbimstudio.ro/docs/) |
| Licence | "free and open source, under the MIT licence"; calls itself *helpware*; "takes no donations" | claimed | [guide index](https://lapin.ciuntucbimstudio.ro/docs/) |
| Maker | GitHub organisation *Ciuntuc BIM Studio* (note the spelling: Ciuntuc, not Ciuntu); a community page names Ionut Ciuntuc as the author | claimed | [GitHub organisation](https://github.com/Ciuntuc-BIM-Studio), [community page](https://www.skool.com/bubblebim-club-1376) |
| Source | repository `lapin`, TypeScript, MIT, 213 stars, updated 12 Dec 2026; `bubble-core` (C#, MIT): "geometry kernel, booleans, STEP/IFC"; `lapin-extensions` | claimed | [GitHub organisation](https://github.com/Ciuntuc-BIM-Studio) |
| Platforms | desktop app for Windows, macOS and Linux (`.deb`, `.rpm`, AppImage), and a browser edition that "is a little slower" | claimed | [guide index](https://lapin.ciuntucbimstudio.ro/docs/) |
| Guide | 66 pages, in nine languages | claimed | [guide index](https://lapin.ciuntucbimstudio.ro/docs/) |
| Release pace | builds `0.1.2618` (5 Dec 2026) and `0.1.2897` a few days later | claimed | [community page](https://www.skool.com/bubblebim-club-1376) |
| Paid parts | the guide's MEP page refers to sizing in "MEP Pro" / a "Lapin MEP edition"; the community around it is a paid club | claimed | [MEP](https://lapin.ciuntucbimstudio.ro/docs/mep.html), [community page](https://www.skool.com/bubblebim-club-1376) |

**Not verified.** The maintainer's "free edition" is not how the guide describes it: the core is
MIT; which features sit in paid editions (MEP Pro is the only one seen) was not established. The
application at `lapin.ciuntucbimstudio.ro` shows only a loading screen to a page reader, so nothing
was tried. The repository was not read, so the split between the TypeScript front end and the C#
kernel, and how much of the guide is implemented as described, is unknown. Five guide pages are
longer than the reader's limit (interface, walls, drafting, views, import-export) and were read to
about 100 000 characters; their tails are unread. Of the 66 pages, 17 were read.

### What it does notably well

All rows **claimed** from the page linked.

**Command entry and keys** — [interface](https://lapin.ciuntucbimstudio.ro/docs/interface.html),
[drafting](https://lapin.ciuntucbimstudio.ro/docs/drafting.html)

- Letters typed over the view run a tool; when a short alias is the prefix of a longer one "Lapin
  waits a moment"; a suggestion list opens and "nothing runs from a partial word on its own".
- **Keyboard shortcuts dialog** (`KS`): commands by tab, search by name or key, a conflict offers
  *Reassign*, *Keep both* or *Cancel*, per-row restore, *Reset all*, presets "Revit-style"
  (default) and "Lapin classic", Export and Import.
- **Commands palette** (Ctrl K) lists every tool, including those on hidden ribbon tabs.
- AutoCAD-style point entry: `@` relative, `#` absolute, `4000<90`; snap overrides typed at a point
  prompt (`END`, `MID`, `PER`, …); F3 snap, F8 ortho, F10 polar.
- Interface modes Comfortable, Compact, Focus and Flow; first launch asks for Beginner, Revit-like,
  AutoCAD-like or SketchUp-like ([getting started](https://lapin.ciuntucbimstudio.ro/docs/getting-started.html)).
- Undo and Redo tooltips "say what they undo".

**Selection** — [interface](https://lapin.ciuntucbimstudio.ro/docs/interface.html)

- **Tab** cycles overlapping elements under the pointer; holding Tab opens a list of them.
- Right-click on a selection: *Select similar* (view or project), *Select all with the same…*,
  *Previous selections* (the last ten); `QS` Quick select; `MA` Match properties; `HH`/`HI`/`HR`
  hide, isolate, reset.
- Selection takes only what the view shows; hidden, cropped or sectioned-away elements are passed
  over.

**Walls** — [walls](https://lapin.ciuntucbimstudio.ro/docs/walls.html)

- Chain: Enter or right-click ends it; **Backspace removes the last wall** and steps the start
  point back; after two walls a **Close** marker appears and `C` closes from anywhere.
- **Space flips the wall to the other side of its location line** while drawing; the location line
  list includes core faces, any layer face and an offset.
- **Temporary dimensions** on a selected wall — *Across* to parallel walls or grid axes, *Along*
  from free ends, *Length* — and "typing a new value in a dimension moves the wall", one undo step.
  What they measure to (centrelines, faces, core faces, reference line) is a setting.
- Grips: end grips lengthen; the **middle grip bends a straight wall into an arc**; Ctrl keeps the
  angle; **Alt on release means "no join"**. An end joins "only where it touches that wall, or
  comes within 20 mm of it".
- Top: *Storey above* by default, a storey, or an unconnected height, with a top offset.

**Doors and windows** — [doors and windows](https://lapin.ciuntucbimstudio.ro/docs/doors-windows.html)

- The preview follows the pointer: "the side of the wall your cursor is on is the side it opens
  to"; **Space** moves the hinges to the other jamb and stays so.
- Exact position three ways: temporary dimensions (sums such as `1200+300` are accepted), an
  *Along the wall* field with *Measured from* / *Measured to*, or Move with a typed distance.
- A type holds the construction, each instance its own width and height: "one type serves every
  size of the same window". Dragging a jamb resizes; the other jamb stays.
- Tags are templates of fields (`{width}`, `{clearWidth}`, `{sill}`, …) with a unit per tag type.

**Floors, roofs, stairs** — [floors and roofs](https://lapin.ciuntucbimstudio.ro/docs/floors-roofs.html),
[stairs](https://lapin.ciuntucbimstudio.ro/docs/stairs.html)

- Floor methods: Polygon, Rectangle, Rotated rectangle, Circle, **Inside walls** (one click),
  **From room**, and **Trace building** (the outline on the exterior core face of the enclosing
  walls).
- **Edge palette** on a selected slab edge: insert node, curve edge, offset edge, offset all edges;
  fillet or chamfer a corner; Ctrl-click the mid diamond to add a corner.
- Roof from the outline of the walls under it; shape hip, gable, shed, mansard, barrel or flat;
  **each edge its own kind (eave or gable), pitch and overhang**, switched by clicking an edge
  marker. Walls on the roof's storey "rise to its gables by themselves"; others after *Attach to
  roof*.
- Floor falls: a drain point or an edge slope typed as `1.5 %` or `1:50`, the floor staying one
  element with its layers.
- Stair: click the foot, then the direction; a third click sets the turn of an L or U. Risers and
  treads come from the type's rules; a **Checks** list shows each number "in green or red". Plan
  drawing with break line, dashed part above the cut, walking line, UP and DN.

**Levels and views** — [levels](https://lapin.ciuntucbimstudio.ro/docs/levels.html),
[views](https://lapin.ciuntucbimstudio.ro/docs/views.html)

- *New levels* takes a pattern: `3*3000 2800` makes four storeys.
- Dragging a level in a section first shows a **3D preview: red for what would break, green for
  what is extended or made, amber for what changes height**; Enter applies, Esc discards.
- **Underlay** of another level: faded, tintable, "you can snap to the underlay but not select it",
  never printed.
- **Copy to storeys**, relative or absolute, with *Hosted elements too* and *Skip duplicates*.
- Section: two clicks for the line and **a third for the side it looks to**; a far-depth grip;
  jogged, curved and along-an-element sections; *Beyond the cut* as full depth, cut + near (grey
  background pen) or cut only.
- Section box: right-click a face to make a section, elevation or plan from it; *Fit to selection*.
- **View filters**: rules over IFC class, type, material, storey, phase or any parameter, combined
  as all/any, applied in list order, each setting colour, pattern, halftone and transparency.
- View styles and named sets of visibility settings shared by views, with *Make them this view's
  own* and *Reset to style*.
- Detail level as LOD 100–400 chosen per view, "never taken from the scale".
- Callouts as rectangle, circle or polygon; the head shows number and sheet once placed.

**Sheets** — [sheets](https://lapin.ciuntucbimstudio.ro/docs/sheets.html)

- Arrow keys nudge a viewport 1 mm (10 mm with Shift); **Align** matches a line in one viewport to
  one in another.
- *Place on sheet…* from an open view; *Place again at 1:…* for a detail copy at another scale.
- A blue square in the browser marks views already on a sheet; a placed view cannot be deleted.
- Sheet numbers by discipline and kind (A-101 plan, A-301 elevation) with a previewed *Renumber*.
- Title blocks: a library (own, ISO 7200, national), fields such as `{sheet.number}`, an unknown
  field reported by a check, export and import as a file, firm folders.
- **Publish sets**: saved groups of sheets and views to a PDF per item, one combined PDF or DXF per
  item, with a DXF profile.
- Revision clouds, and sheets "changed since their last issue" flagged by a check.

**Structure and MEP** — [structure](https://lapin.ciuntucbimstudio.ro/docs/structure.html),
[MEP](https://lapin.ciuntucbimstudio.ro/docs/mep.html)

- *Columns at grid* places a column at every crossing; a pad footing snaps under column centres;
  "a beam drawn from column axis to column axis stops at the columns' faces".
- A *Structure* view shows load-bearing cores only, with other disciplines halftone.
- MEP run: `E` sets a typed elevation mid-run and a vertical leg is added; an end landing on a port
  connects, on a run of the same system branches; tees, bends and reducers "are worked out from
  the carriers, never drawn by hand"; *Detour* routes round an obstacle with four corners.

**Exchange** — [import and export](https://lapin.ciuntucbimstudio.ro/docs/import-export.html)

- IFC import turns walls, floors, columns, beams, footings, doors and windows into editable
  elements, **and checks each against the file's own geometry**: one "that differs by more than
  1 mm or 0.5 % of its volume stays a reference".
- Linked IFC, DXF and Lapin projects: read-only, reloaded when the file changes.
- DXF export profiles (clean plot, consultant coordination, fabrication, BIM round-trip with
  GlobalIds) and custom layer maps. DWG is not read; RVT is not read.
- Also: Fragments, BIM Open Schema, STEP out, gbXML out, point clouds (LAS, LAZ, E57) streamed from
  an octree, Gaussian splats.

**Components, collaboration, extensions** — [families](https://lapin.ciuntucbimstudio.ro/docs/families.html),
[groups](https://lapin.ciuntucbimstudio.ro/docs/groups.html),
[sharing](https://lapin.ciuntucbimstudio.ro/docs/sharing.html)

- Parts with parameters, formulas in cells (`W - 0.04`) and a *Made when* condition per body;
  edited in a separate Parts editor entered with Tab; kept per project, per computer or in firm
  folders.
- Groups, and components whose copies stay the same until *Make unique*.
- Live sharing: the project stays on the host's computer, guests join by link (a browser suffices)
  as editor or viewer, traffic through a relay or the local network; undo takes back only one's
  own edit.
- An extension catalogue as a public repository open to pull requests
  ([GitHub organisation](https://github.com/Ciuntuc-BIM-Studio)); MCP and Python pages exist but
  were not read.

### Where Open BIM Studio already matches or leads Lapin

So the list below is not read as "copy Lapin". All **inferred** from the user guide.

- Sentence command line shared with the automation API and MCP; Lapin's is alias-based.
- Wall joins selectable as objects with a join style; Lapin has Mitre/Butt/Swap commands.
- Dimension strings over any reference with re-editable references.
- Title block types edited in place with a logo; level and grid editing in sections.
- DWG import and export; Lapin needs DXF.
- Steel connections, rebar, building systems and piles with tip levels are far deeper here.

## The other modellers

One or two things per product that are worth the reading; **claimed** unless marked.

| Product | Notably well or different | Source |
|---|---|---|
| **Revit** | Temporary dimensions appear on placing and on selecting, to the nearest element; witness lines can be moved to another reference; a snap increment governs dragging | [About temporary dimensions](https://help.autodesk.com/cloudhelp/2023/ENU/Revit-DocumentPresent/files/GUID-74FFB00B-FB29-44B7-8FEA-613DBE010AD4.htm) |
| | Tab on a highlighted wall or line highlights the chain connected to it; a click then selects the whole chain; further Tab presses step between part and whole | [Select chains of walls and lines](https://help.autodesk.com/cloudhelp/2017/ENU/Revit-GetStarted/files/GUID-86A50B39-334D-4EE2-B2B8-F28DC6C2D26C.htm), [Select part of a chain](https://help.autodesk.com/cloudhelp/2015/ENU/Revit-Model/files/GUID-5384787E-CB0B-4749-A6EF-23A48B70801A.htm) |
| | Underlay: a plan view's *Range: Base Level* shows another level in halftone; the top level follows as one above | [About underlays](https://help.autodesk.com/cloudhelp/2023/ENU/Revit-DocumentPresent/files/GUID-F03617DC-541D-49CF-B40C-B2537175F561.htm) |
| | Align: pick the reference, then one or more elements; *Multiple Alignment*; *Prefer* wall faces, centrelines, faces of core or centre of core; a padlock turns the alignment into a constraint | [Align elements](https://help.autodesk.com/cloudhelp/2025/ENU/Revit-Model/files/GUID-9C867721-1970-4ECC-90F1-3C112B9EC2E6.htm) |
| | View templates: *applying* copies the settings once, *assigning* links the view so template edits flow to it | [About view templates](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-Customize/files/GUID-C3B5FB82-3247-48F6-82F0-73011A0F8027.htm) |
| **Archicad** | Magic Wand: with the tool for the new element active, press Space and click; it "saves you work by finding and tracing a linear or polygon shape from among existing elements", and a click in empty space traces the closed area formed by the nearest elements | [Magic Wand](https://help.graphisoft.com/AC/21/INT/AC21Help/02_Interaction/02_Interaction-60.htm) |
| | Tracker: values at the cursor, "dynamic feedback on such values as edited lengths, angles", in every editable window; relative to the edit origin by default | [Tracker](https://help.graphisoft.com/AC/21/INT/AC21Help/02_Interaction/02_Interaction-45.htm) |
| | Input aids documented as one chapter: Guide Lines, Snap Guides, Gravity, Mouse Constraints | [On-screen input aids](https://help.graphisoft.com/AC/21/INT/AC21Help/02_Interaction/02_Interaction-43.htm) |
| | Favorites palette: saved settings per tool, applied to new or existing elements; Trace & Reference shows a second view under the active one | [Favorites palette](https://helpcenter.graphisoft.com/user-guide/127929), [Trace & Reference](https://helpcenter.graphisoft.com/?p=76416) |
| **BricsCAD BIM** | BIMIFY "automatically classifies 3D solids to building elements", assigns storeys, detects spaces and can create a plan section per floor: model freely first, classify after | [Using Bimify](https://help.bricsys.com/en-us/document/bricscad-bim/design-assistance/using-bimify) |
| | Propagate: define a detail once (a connection between solids) and map it to every similar situation in the model; variants for planar elements and for edges (railings, gutters, wall caps) | [BIMPROPAGATE](https://help.bricsys.com/en-us/document/command-reference/b/bimpropagate-command), [Using propagate](https://help.bricsys.com/en-us/document/bricscad-bim/design-assistance/using-propagate) |
| **Vectorworks** | Data tags as styles: a tag style defines fields and layout once; tags align to walls; viewports carry class overrides, or a viewport style that holds them | [Data tags](https://app-help.vectorworks.net/2025/eng/VW2025_Guide/Annotation2/Concept__Data_tags.htm), [Viewport styles](https://app-help.vectorworks.net/2024/eng/VW2024_Guide/Viewports1/Viewport_styles.htm) |
| **Bonsai** | Walls start at the 3D cursor (Shift+A); with a wall selected, Shift+E extends it to another face, Shift+T butts, Shift+F flips, Shift+R turns 90°: one modifier plus a letter per wall verb. Tool hotkeys are shown in the interface while a tool is active. Drawings are SVG, finished in Inkscape | [Creating walls](https://docs.bonsaibim.org/studio/guides/authoring/basic_modeling/creating_walls.html), [Hotkeys](https://docs.bonsaibim.org/reference/hotkeys.html), [Drawings](https://docs-unstable.bonsaibim.org/guides/drawings/index.html) |
| **FreeCAD BIM** | *BIM Setup* sets the common preferences in one dialog and *Setup Project* asks for basic project data; an in-application tutorial; *Preflight Checks* before IFC export; an IFC Explorer to inspect a file before importing; Nudge commands for small moves | third-party mirror of the wiki: [BIM Workbench](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/BIM_Workbench.html) |
| **Rayon** (2D) | Two input modes, shortcut mode and command-line mode, and a choice between its own key set and an AutoCAD-like one in the user settings | [Shortcuts](https://docs.rayon.design/documentation/design/shortcuts) |
| **Qonic** | Browser modeller; windows "tied to sills, reveals, lintels, casings, and the thickness of the host wall", updated by procedures when an opening moves; a project-wide issues view | third party: [AEC Magazine, 22 Oct 2026](https://aecmag.com/bim/qonic-edges-towards-bim-authoring/) |
| **Arcol** | Revit export through an add-in: building geometry as levels, floors, ceilings and generic walls, the rest as mass or DirectShape | [Exporting to Revit](https://intercom.help/arcol/en/articles/10448031-exporting-to-revit) |
| **Snaptrude** | Two-way Revit link through a plugin that reconciles changes back into the Revit model | [Revit interoperability](https://help.snaptrude.com/en/collections/9889956-snaptrude-revit-interoperability) |
| **Motif** | Imported objects can be mapped to native ones, kept in their Revit or IFC schema, or held in several schemas at once | third party: [AEC Magazine](https://aecmag.com/bim/inside-motif-the-agent-native-bim-platform/) |

Not covered, with the reason: **Hypar**, **BIMRocket** and **That Open Engine**-based modellers
(no public user documentation was found by search). Arcol and Snaptrude were read only for their
Revit exchange. See *Missing evidence*.

## Comparison

"OBS today" is **inferred** from the user guide and a text search at `10a2cf43`. In the Revit and
Archicad columns "—" and "(not read)" both mean that no documentation page was read for that
cell; neither means the product lacks the behaviour.

| Behaviour | Lapin | Revit | Archicad | OBS today |
|---|---|---|---|---|
| Temporary dimensions that move the element | yes | yes | Tracker | not found |
| Tab cycles overlapping elements | yes, with list | Tab steps to the connected chain | (not read) | not found; Tab opens a sketch |
| Shortcut dialog, presets, import/export | yes | (not read) | (not read) | fixed two-letter keys |
| Command palette of all tools | Ctrl K | — | — | sentence line (`start the … tool`) |
| Flip side with Space while placing | walls, doors | (not read) | — | toolbar *Location line*; door flips after placing |
| Backspace / Close in a wall chain | yes | — | — | not found |
| Rule-based view filters | yes | (not read) | (not read) | category overrides only |
| View settings shared, with per-view break-away | styles and sets | templates: assign or apply | — | drawing types inherit; break-away not described |
| Underlay of another storey | yes | yes, halftone | Trace & Reference | not described |
| Copy to storeys | yes | (not read) | — | not found |
| Slab edge editing on the element | edge palette | — | (pet palette, not read) | only inside the sketch |
| One-click outline from existing elements | Inside walls, From room, Trace building | — | Magic Wand | Pick walls, From space (inside the sketch) |
| Roof with eave/gable per edge | yes | (not read) | — | roof by sketch |
| Align with reference preference / lock | — | yes / yes | — | Align exists; options not described |
| Publish sets | yes | — | (Publisher, not read) | one PDF per sheet book |
| Sheet numbering scheme and renumber | yes | — | — | not described |
| Links that reload (IFC, DXF) | yes | (not read) | — | IFC imported read-only; reload not described |
| IFC to editable, verified against geometry | yes | — | — | *Make editable*; verification not described |
| DWG read / write | no / no (DXF) | n/a | n/a | yes / yes |
| Sentence commands shared with API and MCP | no (MCP exists) | no | no | yes |

## Ranked improvements

Most valuable first. Size: **S** up to a few days, **M** one to three weeks, **L** more. Kind:
**polish** changes how an existing tool answers the hand; **feature** adds a capability. The order
weighs how often the gesture occurs, whether it serves the structural-plan MVP, and size.

| # | Improvement | In the other modeller | Here today | Why | Kind, size | Source |
|---|---|---|---|---|---|---|
| 1 | **Temporary dimensions** on a selected wall, opening, column or grid; typing a value moves the element | Lapin: Across / Along / Length, value typed moves the wall in one undo step, reference choice is a setting. Revit: shown on placing and selecting, witness lines movable | Not found; exact placing needs Move with a typed distance or the properties | The most frequent precise edit in both references; makes exactness a by-product of selecting | feature, M–L | [Lapin walls](https://lapin.ciuntucbimstudio.ro/docs/walls.html), [Revit](https://help.autodesk.com/cloudhelp/2023/ENU/Revit-DocumentPresent/files/GUID-74FFB00B-FB29-44B7-8FEA-613DBE010AD4.htm) |
| 2 | **Tab cycles** what lies under the pointer; hold for a list; on a wall, Tab takes the connected chain | Lapin (cycle and list); Revit (chain) | Not found; spaces need a click near their edge, joins a click on the icon | Removes the workarounds the guide now documents for overlapping picks | polish, S–M | [Lapin interface](https://lapin.ciuntucbimstudio.ro/docs/interface.html), [Revit chains](https://help.autodesk.com/cloudhelp/2017/ENU/Revit-GetStarted/files/GUID-86A50B39-334D-4EE2-B2B8-F28DC6C2D26C.htm) |
| 3 | **Chain keys in Wall** (and Beam, Pipe): Backspace drops the last segment, `C` closes, a Close marker at the first point, Space flips the side | Lapin | Shift keeps straight; side via the toolbar | Four keys, each saving a cancel-and-redo | polish, S | [Lapin walls](https://lapin.ciuntucbimstudio.ro/docs/walls.html) |
| 4 | **Door/window placing**: side from the pointer's side of the wall, Space for the hinge side before the click | Lapin | Placed, then *Flip hand* / *Flip swing* from the menu | Two decisions folded into the click | polish, S | [Lapin doors](https://lapin.ciuntucbimstudio.ro/docs/doors-windows.html) |
| 5 | **Keyboard shortcuts dialog**: search, conflict choice, presets (Revit-style), export/import | Lapin | Keys are fixed | Navigation styles are already selectable; keys are the other half of feeling at home | feature, M | [Lapin interface](https://lapin.ciuntucbimstudio.ro/docs/interface.html) |
| 6 | **Underlay** of another storey in a plan: faded, snappable, not selectable, not printed | Lapin; Revit (halftone, by base level) | Not described | Structural plans are drawn over the storey below or above | feature, M | [Lapin levels](https://lapin.ciuntucbimstudio.ro/docs/levels.html), [Revit underlays](https://help.autodesk.com/cloudhelp/2023/ENU/Revit-DocumentPresent/files/GUID-F03617DC-541D-49CF-B40C-B2537175F561.htm) |
| 7 | **Copy to storeys** (relative or absolute, hosted elements too, skip duplicates) | Lapin | Not found | Repeating a storey is the commonest bulk edit in a building | feature, M | [Lapin levels](https://lapin.ciuntucbimstudio.ro/docs/levels.html) |
| 8 | **Columns at grid crossings; beams stop at column faces; pad footing snaps under a column** | Lapin | Structural tab has Grid, Column, Beam; these behaviours not described | Directly the MVP drawing | feature, S–M | [Lapin structure](https://lapin.ciuntucbimstudio.ro/docs/structure.html) |
| 9 | **View filters**: rules over class, type, material, storey, phase or parameter, with overrides, first match wins | Lapin | Visibility/Graphics overrides by category only | "Load-bearing walls heavy, the rest halftone" needs a rule, not a category | feature, M | [Lapin views](https://lapin.ciuntucbimstudio.ro/docs/views.html) |
| 10 | **Selection aids**: Select all with the same…, Previous selections, Quick select by rule, hide/isolate/reset keys | Lapin | *Select all instances*, *Hide in view*, *Show hidden elements* exist | Completes what the new right-click menu began | polish, S–M | [Lapin interface](https://lapin.ciuntucbimstudio.ro/docs/interface.html) |
| 11 | **Match properties** (`MA`): click a source, then targets | Lapin | *Create similar* exists; matching existing elements not found | The counterpart of Create similar | polish, S | [Lapin interface](https://lapin.ciuntucbimstudio.ro/docs/interface.html) |
| 12 | **Sums in value fields** (`1200+300`) and units in any field | Lapin | The command line takes units; property fields not described | Small, and every numeric field gains | polish, S | [Lapin doors](https://lapin.ciuntucbimstudio.ro/docs/doors-windows.html) |
| 13 | **Align options**: several elements to one reference; prefer wall face, centreline or core | Revit | Align is on Modify; options not described | Align is the usual way to put a wall on a grid or a face | polish, S–M | [Revit Align](https://help.autodesk.com/cloudhelp/2025/ENU/Revit-Model/files/GUID-9C867721-1970-4ECC-90F1-3C112B9EC2E6.htm) |
| 14 | **Edge editing on a selected floor**: insert node, curve edge, offset edge or all edges, fillet corner, without opening the sketch | Lapin (and Archicad's pet palette, which Lapin cites) | Tab opens the sketch | Most outline changes are one edge | feature, M | [Lapin floors](https://lapin.ciuntucbimstudio.ro/docs/floors-roofs.html) |
| 15 | **Wall grips**: middle grip bends to an arc, Ctrl keeps the angle, Alt releases without joining | Lapin | End handles lengthen, joins follow | Cheap additions to handles that exist | polish, S–M | [Lapin walls](https://lapin.ciuntucbimstudio.ro/docs/walls.html) |
| 16 | **Sheet handling**: arrow keys nudge a viewport, Align between viewports, a marker in the browser for placed views, *Place on sheet…* from the view | Lapin | Drag from the browser with snapping | Lining up plans across sheets is otherwise by eye | polish, S–M | [Lapin sheets](https://lapin.ciuntucbimstudio.ro/docs/sheets.html) |
| 17 | **Publish sets** and **sheet numbering scheme** with previewed renumber | Lapin | One PDF per sheet book; numbering not described | Issuing a set is a weekly act | feature, M | [Lapin sheets](https://lapin.ciuntucbimstudio.ro/docs/sheets.html) |
| 18 | **Assign versus apply** for view settings: a view follows its drawing type until *Make this view's own*, with *Reset* | Revit, Lapin | Drawing types inherit; the break-away is not described | Makes the existing inheritance visible and reversible | polish, S–M | [Revit view templates](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-Customize/files/GUID-C3B5FB82-3247-48F6-82F0-73011A0F8027.htm), [Lapin views](https://lapin.ciuntucbimstudio.ro/docs/views.html) |
| 19 | **Section tool**: third click for the viewing side, a far-depth grip, *Beyond the cut* modes | Lapin | Two clicks; end handles | The viewing side is otherwise a guess followed by a flip | polish, S–M | [Lapin views](https://lapin.ciuntucbimstudio.ro/docs/views.html) |
| 20 | **Level-move preview** in red, green and amber before it is applied | Lapin | The move is applied at once, one undo step | A level move is the edit with the widest consequences | feature, M | [Lapin levels](https://lapin.ciuntucbimstudio.ro/docs/levels.html) |
| 21 | **Make editable, verified**: converted IFC elements are compared with the file's geometry (1 mm, 0.5 % volume) and stay references when they differ | Lapin | *Make editable* exists; verification not described | Turns a silent risk into a stated one | feature, M | [Lapin import and export](https://lapin.ciuntucbimstudio.ro/docs/import-export.html) |
| 22 | **Roof from an outline** with eave or gable, pitch and overhang per edge; walls rise to gables | Lapin | Roof by sketch; wall top can attach to a roof | The usual roof in housing; large | feature, L | [Lapin floors and roofs](https://lapin.ciuntucbimstudio.ro/docs/floors-roofs.html) |
| 23 | **Tag types as field templates** with a unit per type; tag styles | Lapin, Vectorworks | Tag, Tag all, Tag members | Needed once offices want their own marks | feature, M | [Lapin doors](https://lapin.ciuntucbimstudio.ro/docs/doors-windows.html), [Vectorworks](https://app-help.vectorworks.net/2025/eng/VW2025_Guide/Annotation2/Concept__Data_tags.htm) |
| 24 | **Linked IFC and DXF** that reload when the file changes | Lapin | Import; reload not described | Coordination with other parties' models | feature, M–L | [Lapin import and export](https://lapin.ciuntucbimstudio.ro/docs/import-export.html) |
| 25 | **MEP run keys**: `E` for a typed elevation mid-run with the riser added, ends that connect to ports, fittings derived | Lapin | Pipe, Duct, Cable tray tools; flow not described | The MEP tab is young; adopt the flow before habits form | feature, M–L | [Lapin MEP](https://lapin.ciuntucbimstudio.ro/docs/mep.html) |
| 26 | **Stair checks** against the type's rules, green or red; third click for the turn | Lapin | Stairs in progress (winders generated) | Fits the Dutch rules the project wants to encode | feature, M | [Lapin stairs](https://lapin.ciuntucbimstudio.ro/docs/stairs.html) |
| 27 | **Undo tooltips that name the step**; a model-health count in the status bar | Lapin | Not described | Small trust-builders | polish, S | [Lapin interface](https://lapin.ciuntucbimstudio.ro/docs/interface.html) |
| 28 | **DXF/DWG export profiles** and layer maps | Lapin | DWG/DXF export exists; profiles not described | Every receiving office has a layer standard | feature, M | [Lapin import and export](https://lapin.ciuntucbimstudio.ro/docs/import-export.html) |
| 29 | **Preflight check before IFC export**, and a first-run setup dialog for units, navigation and key preset | FreeCAD BIM (Preflight, BIM Setup); Lapin (first-launch interface style) | Checks group has Decimals and Round to mm; settings spread over Settings and Project settings | Catches export faults where they are cheap; a first run that asks three questions | feature, S–M | [FreeCAD BIM (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/BIM_Workbench.html), [Lapin getting started](https://lapin.ciuntucbimstudio.ro/docs/getting-started.html) |
| 30 | **Floor by one click inside walls**, outside the sketch | Lapin (Inside walls, Trace building); Archicad (Magic Wand with Space) | With a space selected the floor follows it; otherwise a sketch with Pick walls | Removes the sketch for the common case where no space exists yet | polish, S–M | [Lapin floors](https://lapin.ciuntucbimstudio.ro/docs/floors-roofs.html), [Archicad Magic Wand](https://help.graphisoft.com/AC/21/INT/AC21Help/02_Interaction/02_Interaction-60.htm) |

Deliberately not on the list: live multi-user sharing, an extension store, point clouds and
splats, analysis, cost and planning. They are real in Lapin's guide but are products in
themselves, and none of them is what the maintainer's remark — made during a list of UI
improvements — was about.

### Polish versus feature

- **Polish** (2, 3, 4, 10, 11, 12, 13, 15, 16, 18, 19, 27, 30): no new data in the model. Most
  are S.
- **Feature** (1, 5, 6, 7, 8, 9, 14, 17, 20–26, 28, 29): new state, new views of state, or new element
  behaviour.

## Risks

- **Documentation is not behaviour.** Lapin's guide is unusually precise, but it is written by its
  author about a program at version 0.1; how well each flow works was not tried.
- **"Not found" may be wrong.** The user guide says of itself that it is "not a complete manual".
  Before any item is started, check the running application.
- **Lapin-weighting.** Most of the thirty rows lean on Lapin because its guide was the
  only one readable in depth. Revit and Archicad almost certainly have the same behaviours, often
  as the original; the row sources understate that.
- **Temporary dimensions touch R-13.** They refer to faces and centrelines of neighbours; they
  must use the same semantic references the permanent dimensions use, not derived geometry.

## Verdict

Adopt, in this order, the ten below. The reasoning: the first four change how the existing tools
feel on every use and are small; five to ten serve the structural plan, which is the MVP.

1. **Temporary dimensions** (#1) — the one feature both references build exact work on.
2. **Tab cycling** (#2) — ends the documented click-near-the-edge workarounds.
3. **Chain keys in Wall** (#3) — Backspace, Close, Space.
4. **Door/window side by pointer and Space** (#4).
5. **Columns at grid, beams to column faces** (#8) — the MVP drawing itself.
6. **Underlay** (#6) — structural plans are drawn over another storey.
7. **Copy to storeys** (#7).
8. **View filters** (#9) — load-bearing against the rest, by rule.
9. **Keyboard shortcuts dialog** (#5) — with a Revit-style preset, since Revit is the stated
   behavioural reference.
10. **Selection aids and Match properties** (#10, #11) — finishes the right-click menu work.

This is a **provisional** verdict: the ranking rests on documentation only.

### Missing evidence

- **Open BIM Studio's actual state** for every "not found" and "not described" cell: an hour in the
  running build with this table settles it.
- **Lapin tried by hand**: whether temporary dimensions, Tab cycling and the level-move preview
  behave as its guide says, in the browser edition, on a two-storey model.
- **Lapin's unread pages**: the tails of interface, walls, drafting, views and import-export, and
  the pages on sketch constraints, schedules, shop drawings, steel, rebar, extensions, MCP and
  Python.
- **Revit help pages not read**: selection filter, paste aligned to levels, view range, keyboard
  shortcuts, view filters, match type properties. They would move sources from Lapin to
  the reference the maintainer names.
- **Archicad's Pet Palette, Publisher and Graphic Overrides** pages (no help page for the pet
  palette was found by search; Lapin's guide names it as the model for its drawing-methods
  palette); the **FreeCAD wiki** itself rather than a mirror; **Hypar**, **BIMRocket** and **That
  Open Engine** modellers; the manuals of **Qonic** and **Motif**, known here only through the
  trade press.
- **A BricsCAD "Quickdraw" command** is named in a vendor blog found by search but not in the help
  pages found; it is left out of the note.

## Sources

- [Lapin user guide](https://lapin.ciuntucbimstudio.ro/docs/) — pages index, getting-started,
  interface, walls, doors-windows, floors-roofs, stairs, levels, views, drafting, sheets,
  structure, mep, families, groups, sharing, import-export
- [Ciuntuc BIM Studio on GitHub](https://github.com/Ciuntuc-BIM-Studio)
- [BubbleBIM Club community page](https://www.skool.com/bubblebim-club-1376)
- [Revit: About temporary dimensions](https://help.autodesk.com/cloudhelp/2023/ENU/Revit-DocumentPresent/files/GUID-74FFB00B-FB29-44B7-8FEA-613DBE010AD4.htm)
- [Revit: Align elements](https://help.autodesk.com/cloudhelp/2025/ENU/Revit-Model/files/GUID-9C867721-1970-4ECC-90F1-3C112B9EC2E6.htm)
- [Revit: About view templates](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-Customize/files/GUID-C3B5FB82-3247-48F6-82F0-73011A0F8027.htm)
- [Revit: Select chains of walls and lines](https://help.autodesk.com/cloudhelp/2017/ENU/Revit-GetStarted/files/GUID-86A50B39-334D-4EE2-B2B8-F28DC6C2D26C.htm)
- [Revit: Select part of a chain](https://help.autodesk.com/cloudhelp/2015/ENU/Revit-Model/files/GUID-5384787E-CB0B-4749-A6EF-23A48B70801A.htm)
- [Revit: About underlays](https://help.autodesk.com/cloudhelp/2023/ENU/Revit-DocumentPresent/files/GUID-F03617DC-541D-49CF-B40C-B2537175F561.htm)
- [Archicad 21: Magic Wand](https://help.graphisoft.com/AC/21/INT/AC21Help/02_Interaction/02_Interaction-60.htm)
- [Archicad 21: Tracker](https://help.graphisoft.com/AC/21/INT/AC21Help/02_Interaction/02_Interaction-45.htm)
- [Archicad 21: On-screen input aids](https://help.graphisoft.com/AC/21/INT/AC21Help/02_Interaction/02_Interaction-43.htm)
- [Archicad: Favorites palette](https://helpcenter.graphisoft.com/user-guide/127929)
- [Archicad: Trace & Reference](https://helpcenter.graphisoft.com/?p=76416)
- [BricsCAD BIM: Using Bimify](https://help.bricsys.com/en-us/document/bricscad-bim/design-assistance/using-bimify)
- [BricsCAD: BIMPROPAGATE command](https://help.bricsys.com/en-us/document/command-reference/b/bimpropagate-command)
- [BricsCAD BIM: Using propagate](https://help.bricsys.com/en-us/document/bricscad-bim/design-assistance/using-propagate)
- [Vectorworks: Concept: Data tags](https://app-help.vectorworks.net/2025/eng/VW2025_Guide/Annotation2/Concept__Data_tags.htm)
- [Vectorworks: Viewport styles](https://app-help.vectorworks.net/2024/eng/VW2024_Guide/Viewports1/Viewport_styles.htm)
- [Bonsai: Creating walls](https://docs.bonsaibim.org/studio/guides/authoring/basic_modeling/creating_walls.html)
- [FreeCAD BIM Workbench, third-party mirror of the wiki](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/BIM_Workbench.html)
- [Rayon: Shortcuts](https://docs.rayon.design/documentation/design/shortcuts)
- [Bonsai: Hotkeys](https://docs.bonsaibim.org/reference/hotkeys.html)
- [Bonsai: Drawings and documents](https://docs-unstable.bonsaibim.org/guides/drawings/index.html)
- [AEC Magazine: Qonic edges towards BIM authoring](https://aecmag.com/bim/qonic-edges-towards-bim-authoring/)
- [AEC Magazine: Inside Motif](https://aecmag.com/bim/inside-motif-the-agent-native-bim-platform/)
- [Arcol: Exporting to Revit](https://intercom.help/arcol/en/articles/10448031-exporting-to-revit)
- [Snaptrude: Revit interoperability](https://help.snaptrude.com/en/collections/9889956-snaptrude-revit-interoperability)
