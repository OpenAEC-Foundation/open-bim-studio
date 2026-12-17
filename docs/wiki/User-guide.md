# User guide

This page describes Open BIM Studio as it is on `main` (31 October 2026 (evening)). It is a guide to where things are, not a complete manual.

## Starting

- `open-bim-studio --example` opens the example building: two storeys on piles with grids, layered walls, windows and doors.
- Without `--example` the start screen offers new models from templates, **Open...** (`.ifcxb`, `.ifcx`, `.bim`) and recent files.
- The window title and the bottom of the start screen show the version and source commit, for example `Open BIM Studio 2026.49.93 dev (fec6f42)`: year, ISO week and, for a development build, the number of commits of that week it stands on. Quote it in bug reports.

## The window

- **Ribbon** at the top, with tabs. At the end of the tab row is the **Discipline** menu.
- **Project browser** on the left: views, sheets, schedules, families.
- **View area** in the middle: plans, sections, 3D, sheets and schedules as tabs.
- **Properties** panel on the right: the selection's properties, in groups that fold.
- **Floating toolbar** at the top of the active view: the actions of the active tool, the open sketch or the selection.

## Disciplines and ribbon tabs

The Discipline menu chooses which tabs the ribbon shows; the choice is remembered.

| Discipline | Tabs shown |
|---|---|
| Common 3D, Architectural, Civil | Home, Sketch, Modify, View, Model, Collaborate, IFC |
| Structural | the above plus Concrete+Rebar, Structural Steel, Wood/Steel Framing, Fabrication, Structural (IFC stays last) |
| MEP | the above common tabs plus MEP |

| Tab | Groups (buttons) |
|---|---|
| **Home** | Select · Build: four family buttons — **Point** (Place, Component), **Line** (Column, Beam, Pile, Frame; Pipe, Duct, Cable tray), **Plane** (Wall, Floor, Roof, Ceiling; Dormer, Gutter, Box gutter, Downpipe; Space), **System** (Building System and every system recipe); click the icon to repeat the last choice, the arrow for the menu · Openings (Window and Door; Floor/roof opening, cut in a selected floor or roof; Opening detail, the reveals and sill of a selected opening) · Grid · Circulation (Stair, Railing, On stair) |
| **MEP** | Piping (Pipe) · HVAC (Duct) · Electrical (Cable tray) · Systems |
| **Sketch** | Free geometry: Select, Draw, Shape (Push/Pull, Split face, Offset), Transform, Components, Solids (Box, Cylinder, Sphere, Add, Cut, Intersect) |
| **Modify** | Move, Copy, Rotate, Mirror, Array, Scale, Copy to storeys · Trim, Extend, Offset, Fillet, Chamfer, Stretch, Split, Align, Join, Lengthen, Explode · Selection (Create similar, Group, Ungroup, Match properties, Select previous, Filter selection, Saved selections, Delete) · Make editable (IFC) |
| **View** | Annotate (Dimension, Text, Tag, Tag all, Tag members) · **Create view** (a chooser: a plan per drawing type, Section, 3D/Section, Schedule, Duplicate) · Windows (Tile, Tabs, Crop, Uncrop) · Drawing types (Automatic, Drawing Rules) · Phasing (Demolish) · Sheets (New sheet, Place view, Place schedule, **Viewport** menu) · Display (Visibility, Detail) · 3D mode (Section box, Box from selection, Isolate storey) |
| **Model** | Project (Settings, IfcTypes) · Levels (Level, Levels) · Checks (Decimals, Round to mm) · Library (Export, Import, NL doors) |
| **Collaborate** | **Import** (a chooser: DWG/DXF, PDF, Image, IFC, Storeys from IFC, IfcX) · **Export** (active plan as DWG/DXF; open sheet as PDF/SVG; model as IFC, IFC 4.3, IFC5, 3D DWG/DXF) · Clashes · API / MCP |
| **Concrete+Rebar** | Bar, L bar, U bar, Cage, Mesh, Area · 3D reinforcement |
| **Structural Steel** | members (Grid, Column, Beam) · connections (End plate, Fin plate, Base plate, Double cleat, Splice, Gusset) · member ends (Butt, Miter, End cap) · custom node (Node, Plate, Bolts, Screws, Fillet weld, Butt weld) · connection types (Save, Apply, Next) · document (Structural plan, Section, Detail, Dimension, Schedule) |
| **Wood/Steel Framing** | Building System, Frame |
| **Fabrication** | Bending schedule · M8–M40 fastener library, CSG detail · IFC 4.3 and 3D DWG/DXF for production |
| **Structural** | Piles (Pile, Pile tip level) · Pile plan, Drawing Rules · Frame (Grid, Column, Beam, At grids, Pad footing, Structural plan) |
| **IFC** | File (Open IFC, Export IFC) · Model (Expand all, Collapse all) · Structure (3D, IFCX JSON) · Selection (Hide in view, Box from selection); while this tab is open the window shows the model as IfcX, see below |

Buttons with a key can also be typed, for example `PI` for Pile, `CV` for Crop, `DV` for Duplicate view. Zooming (`ZR`, `ZP`), Fit (`F`) and storey up/down (Page Up/Page Down) are keys only. The keys can be changed, or set as in Revit, under [Keyboard shortcuts](#keyboard-shortcuts).

## The command line

The strip at the bottom left is a command line in DynLex's own style: you type
English sentences. Press `:` or Ctrl+L, or click the box, to give it the keys;
while it has them, keys and letters go to it and not to the tools (the letter
shortcuts such as `CO` work again once it lets go). Without the keys it shows
the active tool's prompt, as before.

- As you type, the list above the box shows the sentences that fit, with their
  open places: `draw a wall from (x, y) to (x, y)`. The greyed text after the
  caret is what **Tab** adds: the rest of the word, or the next word.
- **Up**/**Down** pick another suggestion; on an empty line they go through the
  sentences run before. **Enter** runs the line; **Escape** clears it, and on an
  empty line gives the keys back (as do Enter on an empty line, a click
  elsewhere, and Ctrl+L).
- On an empty line the list shows the last sentences with their answers.
- A tool's prompt stays in the list's first row while the line has the keys,
  so a sentence can be typed while a tool runs. A dialog that opens (the type
  manager, the project window, a file screen) takes the keys from the line.
- "a", "an" and "the" may be left out; a full stop at the end is fine.
- **Points** are `(x, y)` in metres; a coordinate may carry its unit, as in
  `(5000 mm, 0)`. **Values** for properties are in the project's length unit,
  as the properties panel reads them (millimetres by default).
- A sentence that is not understood is answered with the closest one and the
  word where it goes astray.

| Sentence | What it does |
|---|---|
| `draw a wall from (0, 0) to (5, 0)` | a wall of the current type on the active storey |
| `draw a floor from (0, 0) to (5, 4)` | a floor over that rectangle (`slab` also reads) |
| `draw a section from (2, -1) to (2, 5)` | a section line, as two clicks with the Section tool |
| `draw a grid from (0, 0) to (0, 10)` | a grid line, as two clicks with the Grid tool |
| `place a door at (2.5, 0)`, `place a window at …` | the Door or Window tool, clicked there |
| `place the cursor at (1, 2)` | the 3D cursor |
| `start the wall tool` | any tool by its ribbon label (`start the curtain wall tool`) |
| `press "View/Section"` | any ribbon button by its label, `Tab/Label` or `Tab/Group/Label` |
| `select the wall 162`, `select 162`, `select nothing` | selection; the kind is checked |
| `set the height of the selected wall to 3000` | a property by its label; the kind is checked |
| `set the name of the selected space to "Küche"` | text values in quotes |
| `set the name to "Ground floor"` | a property of the selection, or of the storey and plan when nothing is selected |
| `delete the selected wall` | |
| `open the view "A-A"`, `open the sheet "A-101"` | a plan, section, elevation or sheet as its tab (`plan`, `section`, `elevation` also read) |
| `export the sheet to PDF`, `export the sheet to SVG` | the open sheet |
| `show the View tab` | a ribbon tab |
| `save the selection as Ground floor walls`, `select the saved selection Ground floor walls` | a saved selection, kept in the model |
| `select the previous selection`, `match properties` | Select previous, the Match properties tool |
| `fit the view`, `save`, `undo`, `redo`, `escape` | |

The same sentences run through the automation API (`run SENTENCE`) and the MCP
server (`run_sentence`). A line starting with `>` is kept for real DynLex code,
which needs a JIT that is not built yet.

## Keyboard shortcuts

**File > Settings > Keyboard**, or `KS`, lists every command with its keys and where it is found (ribbon tab and group, the right-click menu, or the keyboard alone), after Revit's and Lapin's Keyboard Shortcuts dialogs.

- **Search** by name, key or place: type while the page shows (Backspace shortens, Esc clears). The list beside the search filters by ribbon tab.
- Click a command (or move with Up/Down) to see its keys as chips; the x on a chip removes that key. **Add key** (or Enter) waits for new keys: two letters, or Ctrl or Alt with a letter; Esc gives up. Keys another command has are named first ("WA is used by Wall"): **Replace** (or Enter) moves them, **Cancel** (or Esc) keeps them. **Default keys** gives the command the program's own keys back. A letter a command is the letter's own (S for Select) is shown first and is fixed.
- **Presets**: *Open BIM Studio default* (the program's keys) and *Revit-like* (Revit's standard keys given to the commands that exist here, see below).
- **Import...** and **Export...**: a text file, one line a key, `KEYS COMMAND Name` (`WA 87 Wall`). Importing a file gives exactly the keys it lists.
- Changes take effect at once and are kept per user in `shortcuts.txt` in the application's folder (`~/.config/open-bim-studio`, or `%APPDATA%/Open BIM Studio`), never in a model. The two-letter keys, Ctrl and Alt with a letter, the ribbon's tooltips and the right-click menu all follow them.

The **Revit-like** preset binds, where the program's own key meant something else, Revit's meaning:

| Keys | Command here |
|---|---|
| `WA`, `DR`, `WN`, `CL`, `BM`, `GR`, `LL`, `RM`, `SB` | Wall, Door, Window, Column, Beam, Grid, Level, Space (room), Floor |
| `DI`, `TG`, `TX`, `DL`, `LI` | Aligned dimension, Tag, Text, Line (detail and model line) |
| `MV`, `CO`/`CC`, `RO`, `MM`/`DM`, `AL`, `TR`, `OF`, `SL`, `AR`, `RE`, `SF` | Move, Copy, Rotate, Mirror, Align, Trim, Offset, Split, Array, Scale, Split face |
| `PN`, `UP`, `DE`, `GP`, `UG`, `CS`, `RC`, `PP` | Lock, Unlock, Delete, Group, Ungroup, Create similar, Repeat last command, Properties |
| `MA`, `SA` | Match properties, Select all instances in entire project |
| `HH`/`EH`, `HC`/`VH`, `HI`, `IC`, `HR`/`EU` | Hide in view, Hide category, Isolate element, Isolate category, Reset temporary hide/isolate |
| `VV`/`VG`, `TL`, `WT` | Visibility, Thin lines, Tile views |
| `ZA`, `ZF`/`ZE`/`ZX`, `ZR`/`ZZ`, `ZP`/`ZC`, `KS` | Zoom to fit, Zoom region, Zoom previous, Keyboard shortcuts |

Revit keys without a counterpart here keep the program's meaning or none: `RP` (reference plane; here Ramp), `EL` (spot elevation; here Ellipse), `CM` (place component), `RT` (tag room), `MD` (modify; here Select), `WF`/`HL`/`SD` (visual styles), `RR` (render), `SU` (sun settings), `ER` (editing requests), `CG` (cancel; Esc), `RW`/`RL` (reload latest; here `RL` is Railing), `WC` (cascade windows), `ZO`/`ZV`/`ZS` (zoom out, sheet size), `BR`, `BS`, `FT` (brace, beam system, wall foundation) and the snap overrides (`SE`, `SM`, `SI`, `SC` and on).

## The right-click menu

A right click in a view opens a menu of commands for what is under the pointer, each with its shortcut. It holds commands only; properties are edited in the Properties panel, which the menu's last row (*Properties*) opens.

- **On an element**: the element becomes the selection (an element that is already part of the selection, or of the selected group, keeps the selection as it is). The menu offers, in this order: *Repeat last command* (once a command has run); the element's own editing (*Edit sketch* for a floor, roof, ceiling, wall or building system, *Edit component*, a door's *Flip hand* and *Flip swing*, a building system's part); *Hide in view*, *Select all instances* (visible in view, or in the entire project: every element of the same type, or every instance of the component), *Filter selection...* (a selection of more than one), *Select previous*, *Match properties* and *Create similar* (see [Selecting](#selecting)); *Move*, *Copy*, *Rotate*, *Mirror*; *Tag*, *Group* or *Ungroup*, *Make component* or *Explode*, *Delete*; *Zoom to fit*; *Properties*. Grids, levels, dimensions, tags and spaces get the commands that apply to them.
- **On the empty canvas**: *Repeat last command*, *Deselect* (when something is selected), *Select previous* and *Saved selections...* (when there are), *Zoom to fit*, *Zoom region* (plan), *Zoom previous*, *Reset temporary hide/isolate*, *Visibility*, *Thin lines* (plan), *Drawing Rules*, *Undo*, *Redo* and *View properties*.
- **On a view's tab**: *Close*, *Close other tabs*, *Tile views*, *Tabbed views*.
- **On a sheet**: a viewport's menu activates it, opens its view, sets its title type, moves, copies or deletes it; the sheet's own menu fits the sheet, opens the sheet overview and, for a page of a sheetview, manages the pages.
- **While a tool runs**: in the plan a right click ends the tool, as Esc does (Enter or Space starts it again); the next right click opens the menu. In the 3D view the menu opens with *Cancel* as its first row.
- **Keys**: Down and Up move through the commands, Enter runs the lit one, Esc closes the menu; so does a click beside it.

The menu always opens wholly inside the window and is as wide as its longest row; in a window too low for its rows it continues in a second column.

## Selecting

- **Select all instances** (right-click menu of an element): *visible in view* (on the active storey and not hidden in the plan) or *in entire project* (`SA`): every element of the same type, or every instance of the component. *On this storey* is a command of the Keyboard page.
- **Select previous** (Ctrl+Left, the right-click menu, Modify > Selection): the selection before the present one again; again goes back.
- **Saved selections**: *Save selection* (Modify > Selection > Saved selections, or the empty view's right-click menu once one is saved) keeps the selection in the model as "Selection 1", "Selection 2", …; on the command line `save the selection as Ground floor walls` gives it a name. *Saved selections...* lists them; a click selects one again (what of it is still there), as does `select the saved selection Ground floor walls`. They are kept as the properties of the project (element 0) in the set "Saved selections", so the model file carries them.
- **Filter selection...** (right-click menu of a selection of more than one, Modify > Selection): a menu of the categories the selection holds with their counts, all ticked; a click on a row ticks or unticks it, *All / none* switches them all, *OK* keeps the ticked categories selected.
- **Match properties** (`MA`, Modify > Selection, the right-click menu of a wall, opening, member or floor): click the element to copy from (the one selected is taken at once), then click others of its kind: a wall takes the type, base offset, height and top constraint (held at the same level when on the same storey, else let go at the source's height); a window or door its type (so its sill) and opening detail; a column its type and base and top; a beam its type and height; a floor or roof its type. Each click is one undo step; Esc ends the tool.
- **Hide and isolate** in the view under the pointer: *Hide in view* (`HH`, right-click menu), *Hide category* (`HC`), *Isolate element* (`HI`, a wall keeps its windows and doors), *Isolate category* (`IC`); *Reset temporary hide/isolate* (`HR`, the empty view's right-click menu) shows everything again. Grids, levels and spaces show by the view's rules. What is hidden this way is not saved in the model.

## Modelling

- **Wall** (Home > Plane) is one tool. Its shape is chosen in the floating toolbar: Line (chain), Arc (3 points), Tangent arc, Rectangle, Circle, Pick lines; *Location line* switches between centre, exterior and interior face. `AW` starts the three-point arc. Shift keeps the wall straight. While a chain of walls is drawn: **Backspace** takes the last wall back (one undo step; the chain goes on from its start, and with no wall yet Backspace drops the first point; a length being typed is erased first), **C** closes the chain with a wall back to its first point (two walls or more; on a face the last corner is mitred like the others) and ends it, and **Space** flips the side of the drawn line the wall lies on: on the exterior or interior face it switches between those two faces (the wall's body goes to the other side of the line, its exterior stays on the right of the drawing direction); on the centreline it mirrors the wall about the line (it runs from its end back, its exterior on the left). The choice holds for the following walls; Space again flips back. The tool's hint names the keys.
- **Door, Window** (Home > Openings): over a wall the plan previews the opening at the pointer. The side of the wall's centreline the pointer is on decides a door's swing (its leaf opens to that side) and a window's frame (flush with the face on that side). **Space** moves a door's hinges to the other jamb before the click; they stay at that jamb whichever side the door opens to, and for the doors that follow, until Space again. The click places the opening as previewed, its hand, swing or frame side stored with it (one undo step). Afterwards *Flip hand* and *Flip swing* (right-click menu, floating toolbar) and the *Frame position* rows change them.
- **Floor, Roof, Ceiling**: with a space selected they follow it; otherwise they open a sketch. In the sketch, **Pick walls (W)** takes the walls' inner faces and **From space (S)** takes a space's outline.
- **Dormer** (Home > Plane, Roof group): click on a pitched roof plane where the dormer's front starts, then where it ends (or press, drag and let go). The front runs level along the roof, so only how far the second point lies along it counts. One undo step builds the dormer as a group named *Dormer 1*, *Dormer 2*, ...: a front wall standing on the roof with a window fitted into it, two triangular cheek walls whose feet follow the roof's slope, a flat roof overhanging 100 mm and running back into the main roof, and the opening in the main roof between the cheeks (timber walls *Hout 120* and roof *Hout 200*, added once). A click on any of its parts selects the dormer; its properties show *Width* and *Front height* (typed in mm; the front height runs from the roof's top at the front to the underside of the dormer's roof), the *Depth* that follows from the roof's slope, *Roof* (click: Flat or Pitched, with a typed *Roof pitch*; a pitched roof gives the front wall a gable), *Window* (click: Fitted or None) and *Fit to roof (click)*, which builds it again where its front wall now stands after a move. Each change builds the parts again as one undo step and moves the opening in the roof with them; a dormer that would reach past the roof plane is refused and stays as it was. Changing the type of its walls or roof keeps that type through later changes. Delete removes the dormer with its opening in the roof. Plans, sections, elevations, 3D, schedules, the `.bim` file and IfcX see its parts as the walls, roofs and window they are; IFC writes them as IfcWall, IfcSlab (ROOF) and IfcWindow, grouped in an IfcGroup.
- **Gutter, Box gutter, Downpipe** (Home > Plane, Roof group): *Gutter* hangs a half-round zinc gutter (125 mm) along the roof eave nearest the click (within a metre; an eave is a level edge on the low side of a pitched roof, or any edge of a flat one), its inner rim on the eave's line and its rim 30 mm under the roof's top; *Box gutter* a 150 x 100 mm box gutter. *Downpipe*: click on a gutter where the outlet goes, then where the pipe stands: the same point drops an 80 mm zinc pipe straight down to the lowest storey's floor, a point beside it (towards the facade, at most as far as the pipe can fall) adds a swan neck (100 mm down, across at 45 degrees, then down). Gutters and downpipes are pipes: they join the model's *Rainwater* system (made once), the Pipes and Services schedules list them by length, and IFC writes them as IfcPipeSegment of the predefined types GUTTER and RIGIDSEGMENT in an IfcDistributionSystem RAINWATER.
- **Building System** (Home > System): the floating toolbar places it **Vertical** (two clicks, like a wall), **Horizontal** (sketch its outline on the plan like a floor, Tab makes it) or **Tilted** (type the pitch from horizontal and Enter, click the line, then the side it rises to or type its length up the slope). A floor or ceiling recipe chosen without an orientation lies level: click its line, then the side it spans to. In the properties, *Orientation (click)* switches a placed system, *Pitch* and *Base above storey* (for a level system *Middle above storey*: the height of its panels' mid-depth, so a 400 mm hollow-core floor whose top lies 70 mm under the storey takes -270 mm) adjust it; changing the recipe keeps the orientation.
- **Wall joins**: where two walls meet, the plan shows a small blue icon in the corner (L where two ends meet, T where an end meets another wall's side), while the Select tool is active and walls are shown; icons never print on sheets or PDFs. Click the icon to select the join; its properties show the kind and the two walls. *Join style (click)* goes Automatic (an L is mitred, a T butts against the host), Mitre, Butt, Square off; for a Butt or Square off at an L, *Runs through (click)* swaps which wall runs through (at a T the host always does). *Not joined (click)* keeps both ends square and free, so neither wall is cut and the plan draws a line between them. Each click is one undo step, and plan, section, 3D, quantities and IFC follow. Delete does not remove a join; use *Not joined*. With a wall selected its end handles still drag the ends: a press selects the join only on the icon itself.
- **Wall ends**: a selected wall shows square handles at its ends in the plan; dragging one makes the wall longer or shorter along its own axis (at least 0.1 m). Only that wall moves: the walls joined at that end stay where they are, the join lets go, and it is made again where the end lands on a wall (as in Revit). The axis arrows at an end and the grip in the 3D view do the same, and may turn the wall; a press on an end point with nothing selected takes the wall under the pointer. To move a corner with both its walls, select both (Shift) and drag the corner. Windows and doors stay where they stand while a wall's end moves. Dragging a wall by its body moves the whole wall and takes the ends of the walls joined to it along; the Move tool (M) moves the wall alone.
- **Spaces** are selected on their edge only: click just inside the room, close to its outline. A click elsewhere on the floor selects what lies there, or nothing; the wall along the edge keeps a click on its own body.
- **Section lines**: a selected section (its line clicked in the plan, or chosen in the project browser) shows handles at both ends; dragging one makes the section longer or shorter without turning it (at least 0.5 m).
- **Wall top**: in the properties, *Top constraint* is Unconnected, a level (with a *Top offset*) or a floor, roof or ceiling above; the wall follows when that level or element changes.
- **Piles** take their toe level from the nearest **pile tip level** (Structural tab), a point with a NAP level and a source.
- **Columns on the grid** (Structural tab): the Column tool pulls the pointer to a grid crossing from two and a half times the snap aperture away, so a column lands on its crossing without aiming. **At grids** places a column of the Column tool's type on every crossing of the selected grids (select two or more grids first), or, with no grids selected, on every crossing inside a box of two clicks (the plan marks the crossings the box takes); a crossing with a column on the storey already is passed over and counted in the message. It is one undo step, and the Column tool stays for single columns. A **beam** drawn from column to column stops at the columns' faces by itself (its axis, and so the analytical line, still runs from centre to centre).
- **Copy to storeys** (Modify tab, or *Copy to storeys...* in the right-click menu of a selection): a menu lists the other storeys with a tick box each (*All / none* ticks every other storey or clears them); tick the storeys, choose *Relative: same offset from the level* (the default) or *Absolute: same height*, and click *Copy*. Ticking keeps the menu open. The selection is copied onto every ticked storey as one undo step; a wall's doors and windows come along, a pad footing copied with its column follows the column's copy, and relative copies of a wall or column whose top is held at a level are held as many storeys up from the copy's storey (let go at the top of the building). An element that would land where one of the same kind and type already stands on that storey is skipped, and the message counts them. Walls, floors and roofs, columns and beams, building systems, sketches, masses and component instances are copied; grids, levels, spaces and annotations are not. Absolute keeps the height of walls (base offset), floors and roofs (top) and linear elements; the others are placed relative.
- **Pad footing** (Structural tab): with columns selected, a square pad footing under each: a floor-type plate of 500 mm concrete (type *Poer beton 500*, added once), centred on the column's foot with its top at the foot, the column's larger side plus 300 mm all round (at least 800 mm). With nothing selected, click the columns one by one (Esc ends). A column gets one footing; the footing follows its column when the column is moved or its position typed (and comes back with it on undo). A copied footing is a free one. It is exported as a slab (IfcSlab), not yet as IfcFooting.
- **Settings** (File menu): the Gizmo page (local or global axes, size, handles, move and turn steps) and the Navigation page (Open BIM Studio, Revit/AutoCAD, Blender, SketchUp or Rhino mouse).
- **3D cursor**: a moved 3D cursor is the base point of the next Move and the first point of Wall and other creation tools.
- **Gizmo**: the arrows move, the up arrow lifts the whole selection, the rings tilt about X and Y. Position and rotation can also be typed in the *Placement* group of the properties.

## Sketches

Tab on a floor, roof, ceiling, wall profile, building system or crop region opens its outline as a sketch. Tab again finishes it (one undo step).

**Tab cycling** (plan, Select, nothing selected): with the pointer over several elements, Tab highlights the next of them and Shift+Tab the one before, and the status line names it (`Tab 2/5: Wall 181 …`); a click then selects the one highlighted. The candidates, in the order a plain click prefers them: a grid line, a dimension, a tag, a column or beam, the opening of the wall under the pointer, the walls (nearest first), the **chain** of walls joined to that wall end to end (a click selects every wall of it), and the floors under the pointer or with an edge at it. The first Tab skips the candidate a plain click takes anyway. Moving the pointer away (more than twice the pick distance) or a click ends the cycle. Tab's meanings are told apart by the selection: with nothing selected Tab cycles; with an element selected Tab keeps its meaning (it opens the sketch or the points of the selected element, steps through a group or a building system's grid lines), and Tab in a sketch finishes it. So press Esc first to cycle over a selected element.

- Draw: line, rectangle (R), circle (C), ellipse (E), arc by start–end–radius (D), arc by centre (O), tangent arc (N).
- Type a value while drawing (digits, Enter): a length, a radius, the ellipse's semi-axes, a rectangle's width then height.
- Trim/Extend to a corner (T): click two lines on the parts to keep.
- Openings: in the sketch of a floor, roof or ceiling, a rectangle drawn wholly inside the outline becomes an opening on Tab, the same opening the *Floor/roof opening* tool makes. Opening the sketch again shows each opening as an inner loop: move it to move the hole, delete its lines to remove it. An opening is a rectangle (four straight lines at right angles, at any angle); a circle, an arc or another shape inside the outline is refused, as is a loop that is open, crosses the outline, lies outside it or lies inside another opening.
- Box selection: left to right selects what lies inside, right to left also what it touches; Shift adds. Drag a point or edge to move it; K switches an arc between keeping its bulge and keeping its radius.

## Views and sheets

- **Create view** lists a plan per drawing type — including the MEP plans and the VO/DO/TO phases of the structural and floor plans — and the other view kinds.
- **Underlay** (a plan view's properties, *Underlay*): another storey drawn faint grey under the plan's own elements, its walls and columns, to draw over, as Revit's underlay. *One below* is the default; choose *None*, *One above* or any storey by name (a click on the row steps to the next choice). It is a setting of the view, kept with the model: each plan view has its own. The underlay's wall faces and corners are snap targets (end points, mid points, intersections, nearest), but a click never selects it, and it is left out of sheets, PDFs and exports.
- **Crop region**: click a plan's crop frame to select it; drag its handles, or Tab / *Edit sketch* to give it any outline.
- **Visibility/Graphics** (View > Visibility): a category tree by IFC class (walls and floors split into structural and non-structural) with overrides for shown, halftone, colour and line weight, inherited along the drawing types.
- **View filters** (Drawing Rules > *Filters*, as Revit's view filters): a filter is a named rule set the model keeps: categories (none ticked: every category; besides the view categories *Pipes*, *Ducts* and *Cable trays*; a ramp counts as a stair) and conditions on the *type name*, *IFC class*, *material*, *load-bearing* (Yes/No, as a wall's or floor's *Structural*), *phase*, *storey*, *system* (a building services system's name) or any *property* (written `Set.Name`, such as `Pset_WallCommon.FireRating`, or just `Name`; the element's own value, else its type's), compared by *equals*, *does not equal*, *contains*, *is greater than* or *is less than* (as numbers when both read as numbers), all of them or any. A drawing type applies filters in order, and the first one that takes an element draws it, over its category: shown or hidden, halftone, projection and cut line colour and weight, line pattern (solid, dashed, dash-dot), cut fill (none, solid, diagonal, crossed, in a colour) and a transparency for the 3D view. A click on a cell runs through its choices (- is the category's own); ^ and v reorder, x takes the filter off. A type that applies none follows its parent's. Views that keep their own rules (no drawing type, or *Manual*: the 3D view, elevations, most sections) are listed beneath the types and get their own filters there. *Load-bearing vs the rest* applies the two built-in filters, *Load-bearing* (walls, floors, columns, beams that bear load) in black with 0.50 mm cut and 0.35 mm projection lines and *Not load-bearing* in halftone. *New filter* makes one and opens it below: click its name or a condition's value to type (Enter keeps it), click a condition's field or comparison to run through them, tick categories, *Add condition*, *Delete*. Walls, floors, columns, beams, doors and windows (their plan symbols and section cuts), stairs, ramps and railings, and pipes, ducts and cable trays (a fitting as the run it sits on) all follow them. Plans, sections and elevations draw the filters on screen and on sheets alike, so the PDF, SVG and DXF show what the screen shows; the 3D view hides what a filter hides and fades what it draws halftone or transparent (it draws no see-through faces yet). Filters and their use are kept as properties of the project and of the drawing type or view, in the `.bim` file and IfcX.
- **3D view**: the status button at the bottom right shows GPU/CPU and frame rate (click for details); the display mode is one drop-down; the Sun panel sets a fixed angle or a place and time.
- **Opening a view from the plan**: double-click a section's line or head, or an elevation's mark, and that section or elevation opens in its tab, as from the project browser. A single click selects the view (its properties show).
- **Working in a section** (with the Select tool):
  - *Selection box*: drag from open space. Left to right is a window (what the section draws wholly inside it), right to left a crossing (also what it touches). It takes what the section cuts, what it sees beyond the cut, openings, levels and grids; with Shift or Ctrl the box toggles what it takes in the selection, and a Shift- or Ctrl-click toggles one element.
  - *Levels*: click a level's line to select it and drag it up or down; it lands on the top or underside of what the section cuts when near, else to 10 mm, and stays between the levels below and above. While dragging, type a distance and press Enter (or release) to move it exactly that far. Walls and columns whose top is held at the level, the floors and walls standing on it, and the storey heights that reached it follow; it is one undo step. Click the level's name to rename it, its elevation to type a new one. *Level* (Model tab) then waits for a click in the section and places a level at that height, with its plan view (press *Level* again for one above the highest; Esc cancels). Delete removes the selected level when nothing stands on it.
  - *Grids*: click a grid's line to select it and drag it sideways; the grid moves in the plan too. A typed distance works as for levels. Drag its head up or down, or the handle at its foot, to change how far the grid reaches in height; drag the head sideways to move the grid. Click the head of a selected grid to rename it, as in the plan.
  - *Move and Copy* (MV or G, CO): select what moves (a wall, floor, column or beam the section cuts or sees, a level, a grid; with nothing selected the tool's first click selects), click a base point, then the destination. Both points snap as in the plan, on what the section draws: end points and mid points of cut edges and of edges seen beyond the cut, intersections, the perpendicular from the base point, level lines, the tops and undersides of what is cut, grid lines, and with *Near* on the nearest point of an edge; the mark and the snap's name show at the pointer, the status bar's snap buttons and F3 apply, Shift or ORTHO keeps the move level or upright, and polar tracking and the extension and parallel snaps work as in the plan. Type a distance and press Enter to move that far toward the pointer (`x,y`, `@dx,dy` and `@distance<angle` are read across and up). The move is in the section's plane and one undo step: sideways everything moves along the section's line in the plan; upward a wall changes its base offset and keeps its height (a top held at a level is let go), a floor changes its top above its storey, a column or beam the heights of its ends, a level moves and its storey heights follow; other elements move sideways only. A window or door stays in its wall: drag its sill or head handle instead. Copy leaves the original and, with *Multiple*, keeps placing copies. With the Select tool, drag a selected wall, floor or column directly to move it the same way (hold Ctrl on release for a copy; type a distance while dragging). A column that stands on a grid line is selected by clicking its edge.
- **Working in an elevation**: an elevation is the 3D view held level toward one side. Drag a level's line up or down there, or the head of a grid that runs away from you sideways, as in a section (a typed distance works too); everything else picks and box-selects as in the 3D view. Levels are renamed and placed in a section or in the properties.
- **Sheets**: drag a plan, section or schedule from the project browser onto an open sheet; it snaps to other viewports and a 5 mm grid. Right-click a viewport (or use the floating toolbar) to activate it, open its view, change its title type, move, copy or delete it.
- **Title block**: a sheet's title block is a type the model holds, as a title block family is in Revit. The sheet's properties show its *Type* (a menu of the model's types); typing a name in *New type* copies the sheet's type under that name and gives it to the sheet (an A1 and an A3 version, say), *Type name* renames it and *Remove type* removes it. A model without a stored type draws the built-in block of NEN-EN-ISO 7200 with its revision table.
- **Edit title block** (right-click the sheet, or *Edit title block* in the sheet's properties) edits the sheet's type in place; every sheet that uses the type follows, on screen and in PDF and SVG. Click an item to choose it (Tab takes the next), drag it to move it, drag its upper right corner (or an end of a line) to resize it; its place and size can also be typed in the properties, in millimetres on paper. A text has a *Caption*, a *Text height*, an *Alignment* and *Shows*: either a fixed text or a label bound to a parameter (project name, project number, client, architect, phase, sheet number, sheet name, scale, format, date, drawn by, checked by, revision, page). The floating toolbar adds a *Text*, a *Label* or a *Line* (thin or heavy), loads a *Logo* and *Delete*s the chosen item; *Finish* keeps the changes and *Cancel* puts the block back as it was. Each change is one undo step.
- **Logo**: a PNG file (JPEG and SVG are not read), at most 2 MB. The model carries the file itself, so a project file stays whole without it and grows by about four thirds of the PNG's size. The PDF embeds the picture, the SVG holds the PNG.
- A title block text that does not fit its cell is lettered smaller, down to 1.8 mm, and then wraps over the lines the cell has; it is cut, with three dots, only when that is not enough.

## Text notes

*Text* (TX, LB or Ctrl+T; on the View tab under Annotate and on the Sketch tab) writes a note in a floor plan.

- Click where the note starts and type; the caret shows where. Enter starts a new line, Backspace takes the last character. Esc or a click outside finishes the note (a right click finishes it and leaves the tool); with nothing typed nothing is placed. The tool stays for the next note; Esc again returns to Select.
- A note belongs to the plan view it was typed in, as an annotation does: other plans of the same storey do not show it. It is lettered at its height on paper (2.5 mm unless changed) at the view's scale, on screen, on a sheet and in a PDF alike.
- Click a note's lettering to select it; a second click (or a double click) opens it for typing; drag it to move it; Delete removes it. Each is one undo step.
- Properties: *Text* (a line break shows as ¶), *Height (paper)* in millimetres (0.5 to 100), *Alignment* (a click steps Left, Centre, Right, about the point clicked).
- Notes are saved in .bim and IfcX files (the text as a sketch element, its view, height and alignment as element settings). Not yet: notes in sections and elevations or directly on a sheet, a box for wrapped text, a leader.

## Dimensions

- **Aligned dimension** (`DI`, View > Annotate > Dimension) places a dimension string in a plan. Move over the plan: the reference under the pointer is marked (a stretch of a line, a square on a point). Click it to take it, click the next one, and so on; the string is drawn through the pointer while you pick. Click where no reference is to place the line there: one line with a segment between every two references, one undo step. The tool stays active for the next string; Enter drops the string begun, Esc leaves the tool.
- **What can be taken**: a wall's face, centre line or end; an opening's edge; a masonry line; a building system's face or end; a grid line; a floor's or roof's edge or corner; of a column, beam, stair or ramp its faces, its two centre lines, its centre and its corners; a placed component's origin. A point within reach is taken before a line. Not yet: a component's faces, the crossing of two grids where no column stands (take the grid lines).
- **Direction**: between faces the string measures square to them, and every further face must be parallel to the first (another is refused with a message); points among them are measured along the same axis. Between points only it measures point to point; when the first two points lie askew, place the line above or below them for a horizontal dimension, beside them for a vertical one, between them or beyond a corner for an aligned one.
- **Taking a reference out**: click a reference that is already in the string.
- **Associative**: a dimension refers to the elements, so its value follows when a wall, column or grid moves. Deleting an element removes the dimensions on it.
- **Editing**: click a dimension's line to select it. Drag the handle on the middle of its line to move the line (of a string: the whole string); drag an end handle onto another reference; Delete removes it (a string whole). With a dimension selected, `DI` edits its string's references: click to add or take out, then Enter to keep the line where it is or a click on an empty spot to place it there. The value's text cannot be dragged yet.
- **Linear** (`DL`) and **Chain** (`DH`) keep their own click flow (first feature, second, then the line; a chain adds one dimension per further click) and take the same references.
- **In a section or an elevation** the aligned tool works as in a plan: open the section (its panel) or the elevation (the 3D view turned level toward that side) and click its references there; the reference under the pointer is marked, the string is drawn through the pointer, a click on an empty spot places it, Enter drops the string begun, Esc leaves the tool. Between level edges the string measures up (heights), between upright edges across (widths), between two corners aligned, horizontally or vertically as in a plan.
- **What can be taken in a section or elevation**: an upright edge of what the view cuts or sees (a wall's faces, centre line or ends; an opening's jambs; a floor's or roof's edges; a column's, beam's, stair's or ramp's faces and axes), a level edge (a wall's top and foot, a floor's or roof's top and underside, an opening's sill and head, a column's or beam's top and bottom), a level line, a grid line, and a corner of one element (where one of its upright edges meets one of its level edges, also the middle of a wall's top). A corner is taken within half the pointer's reach, else the nearest edge. Not yet: the point where two different elements meet, a sloping edge (a pitched roof's slope), the top of a stair, ramp or building system, a dimension's text dragged.
- **A section's or elevation's dimensions** belong to that view: they show there only, on screen and on its sheets (at paper size, in the plan's dimension style), and are saved in .bim and IfcX with their view. They are associative (moving a level, a floor or a wall updates them; a deleted element removes the dimensions on it). Click one with the select tool to select it (its string in the selection colour), drag it to move its string's line, Delete removes the string. An elevation's line follows the model's extent, so a height chain placed beside it moves with that extent. **Height dimensions** (View > Annotate) makes its automatic chains again and leaves the ones placed by hand.

- **Temporary dimensions**: with one wall, door or window, column, beam or grid selected in a plan, light blue dimensions show from it to its neighbours, as in Revit. A straight wall: square across to the nearest parallel wall or grid on either side (centreline to centreline; a wall counts where the two overlap along their length), and its length. A beam: to parallel beams and grids, and its length. A grid: to the nearest parallel grid on either side. A door or window: along its wall, from the edges of its rough opening to the wall's ends or the next opening on either side, and its width. A column: to the nearest grid line on either side in both directions the grids run (with no grids, to the nearest column centre in the same row). They follow a drag live, are not stored and do not print. Click a value to type it (the value is selected, so typing replaces it; a sum such as `1200+300` is read): Enter moves the selected element so that the distance becomes the value typed, its neighbour staying, as one undo step; a wall moves as a drag moves it, with the ends of the walls joined to it. Typing a wall's or beam's own length moves its finish, its start staying. A locked element stays, and an edit that would leave an opening outside its wall is refused. An opening's width is its type's and is shown only. Esc, or a click elsewhere, cancels.

## Properties and types

- The properties panel shows **Instance** and **Type** rows apart (type rows are marked); groups fold by name and stay folded. Choices are drop-down menus. *Add property set* offers IFC common sets, manufacturer, warranty and condition sets, or an own set.
- **IfcTypes** (Model tab, or *Edit type* in the properties) shows the types by family: Layered (wall, floor, roof, ceiling), Profiled (column, beam, pile), Openings and Profiles. Type to filter; the layer table edits function, material, thickness and core, with a section to scale.
- The Dutch type library holds 86 types from the INB template (walls, floors, roofs, columns, beams); the default cavity wall has a 40 mm cavity.
- **Model > Settings** opens the Project settings window (units, decimals, georeferencing) and **Levels** its levels page.

## The IFC tab: the model as IfcX

The **IFC** tab shows the model as the IfcX (IFC5) file that Save writes, after the IFC tab of the OpenAEC Blueprint. Nothing on it changes the model. While the tab is open:

- **Left, IFCX nodes** (in the project browser's place; above the node on the right when the browser is closed): the tree of the file's nodes, from the root through the project, the site and the building to the storeys and their elements, with the types, views and sheets beside them. A row shows the node's name, its IFC class and how many children it has; an amber `!` with a number says how many findings the check has there. Click the arrow to open or close a node, the row to choose it. The two arrows in the head open or close every node, as *Expand all* and *Collapse all* in the ribbon do.
- **Search**: click the field above the tree and type a name, a class (`IfcWall`) or a part of a path; the tree becomes the list of nodes that answer. Enter keeps the search, Esc or the cross clears it.
- **Over the view area** a strip with the IfcX version, the number of nodes, imports, schemas and findings, and the choice **3D** / **IFCX JSON**: the views as they are, or the whole file as text (the first 3000 nodes; a long line is cut).
- **Right, the node** (in the properties' place): its name, class and path; **Attributes** lists the findings and every attribute with its value, then the parent and the children, which you can click; **Raw JSON** shows the node as it stands in the file. With no node chosen it shows the file: what the check found, the header, the imports and the schemas.

Selecting goes both ways: a click on an element's node selects the element, and an element selected in a view opens the tree down to its node.

The check says where the file departs from what IfcX and the imported IFC5 schema files ask: an attribute that is declared nowhere, a value of another kind than declared, a child or inheritance that names a node the file does not have, an element that hangs under no node. A note (`i`) says that the file has no OpenAEC Blueprint document node, so a Blueprint tool does not open it as its document. Copying text out of the view is not there yet.

## Files and exchange

- Projects are saved as IfcX (`.ifcx`, binary `.ifcxb`); `.bim` still opens.
- IFC goes in (as read-only elements that *Make editable* turns into model elements) and out (IFC, IFC 4.3, IFC5).
- Plans export as DWG/DXF, sheets as PDF/SVG, the model in 3D as DWG/DXF.
