# Work board — two computers

## How this board works (from 31 October 2026)

**Claims are made per module in GitHub issues.** Ownership per module is in
[OWNERS.md](OWNERS.md); cross-module claims and decisions go in
[#13](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/13). This board only holds
**code reservations** (command, property, setting and tool codes) and **handovers between
computers**. Do not add new task claims here. See [the working agreements and start
instructions](TWEE-COMPUTERS.md).

Previous rule (reference date 23 October 2026, superseded by the rule above): current claims
went via an issue/draft PR with task, owner, branch and files; the board was updated as soon as
a task was handed over or completed; an old claim did not disappear automatically because a
session dropped out.

## Code reservations

These codes stay reserved even though the claims that reserved them are closed. Do not reuse a
reserved number for another function. Record new public command codes in advance.

| Code / range | Kind | Reserved for | Reserved by (date) |
|---|---|---|---|
| **2493–2499** | commands | 2493 Update pages, 2494 Detach page and 2495 Pin page of a workshop book (ui/editor/bim_editor.dl, docs/notes/sheet-workspace.md); the roof's tools: 2496 Box gutter, 2497 Dormer, 2498 Gutter, 2499 Downpipe (ui/editor/bim_roof_tools.dl). The roof's Dormer, Gutter and Downpipe were 2493 to 2495 on their branch and moved when it met the workshop pages' commands on main | `agent/main-merge` (25 December 2026) |
| **2482–2485** | commands | Fabrication > Precast: 2482 Corbel (a corbel on the selected column), 2483 Corbels from members (corbel members made corbels of their columns), 2484 Host reinforcement (unhosted bars given the element they lie in), 2485 Bearings (pads, dowels and grouted joints where beams rest on corbels) (elements/linear/bim_corbels.dl, bim_precast_joints.dl, structural/rebar/bim_reinforcement_owner.dl) | `agent/precast-2` (17 December 2026) |
| **13000–13199** | properties | A column's corbels in its properties: 13000 + 10 × the corbel (in the model's order, at most 20) + the field: 0 face (1–4), 1 top, 2 offset along the face, 3 width, 4 depth, 5 height at the face, 6 height at the tip (ui/properties/bim_corbel_properties.dl); 2485 Bearings now also places pads and grouted joints on other beams' tops and ledges and under hollow-core planks (elements/linear/bim_ledge_bearings.dl) | `agent/precast-3` (17 December 2026) |
| **2402522** | setting on an opening or an opening type | The face of its host wall the opening's frame stands flush with: 1 Exterior, 2 Centre (the wall's line), 3 Interior; on a type, the default of its openings without their own. Absent on both: a door Interior, a window Exterior (before: every frame on the wall's line). A window system standing in the opening follows; its depth setting (500006) counts from that face (bim/bim_model.dl) | `agent/frame-side` (1 December 2026) |
| **12832–12833** | properties | An opening's Frame position (click) and its type's Frame position (click): Exterior, Centre, Interior | `agent/frame-side` (1 December 2026) |
| **2402900–2402901** | settings on a column | The level a column's top is held at (its id; absent: unconnected, its height its own) and its top offset above it in whole millimetres (absent: 0). The base level is the column's storey, the base offset its lower end's height above it (bim/bim_model.dl, `place bim column`) | Computer 1, `agent/column-levels` (1 December 2026) |
| **12890–12894** | properties | A column's Base level (menu), Base offset (typed), Top level (menu: Unconnected and the levels), Top offset (typed, held at a level) and Unconnected height (typed, unconnected) | Computer 1, `agent/column-levels` (1 December 2026) |
| **2402600–2402601** | settings on a wall (later also a linear element) | How the wall's start (2402600) and finish (2402601) join: 0 Automatic, 1 Mitre, 2 Butt with this wall running through, 3 Butt with the other running through, 4 and 5 Square off likewise, 6 Not joined. Absent: Automatic, as before. At an L join the editor writes both ends, mirrored; a missing end reads its partner's mirrored (bim/bim_joins.dl) | Computer 1, `mod/ui/editor/join-handles` (7 November 2026) |
| **12850–12852** | properties | A selected join's Join style (click: Automatic, Mitre, Butt, Square off), Runs through (click, at an L join) and Not joined (click) | Computer 1, `mod/ui/editor/join-handles` (7 November 2026) |
| **40** | selection kind | A join (`bim join picked`): the selection id is the wall whose end names it, the part code that end (0 start, 1 finish) | Computer 1, `mod/ui/editor/join-handles` (7 November 2026) |
| **1076** | command (key) | Ctrl+L: gives the command line at the bottom left the keys, and takes them back (`bim command line focus command`); `:` does the same when no text is being typed | Computer 1, `mod/ui/shell/dynlex-command-line` (7 November 2026) |
| **12841** | property | A section's, elevation's or 3D view's Name, typed (a plan keeps its level's name); kept as the view record's `name` | Computer 1, `fix/section-facade-openings` (6 November 2026) |
| **2401710–2401749** | settings on a wall | The further plates a wall's top is attached to after the first at 2401701 (the n-th further plate's id at 2401710 + n); a top attached to several plates follows the lowest one covering each stretch of the wall (a gable under two roof planes). Absent: attached to one plate, as before. In the Top constraint row (12670) such a wall reads "Attached to roofs above"; the choice's target id is −2, no element's | Computer 1, `mod/elements/wall-top-two-roofs` (6 November 2026) |
| **12840** | property | A section's or elevation's View depth, typed in metres (0: all that lies beyond), and a plan's (how far below its cut it looks; 0: to the storey's floor); kept as the view record's `depth`, the native file's `viewdepth` line and IfcX's `depth` field | Computer 1, `mod/views/section-projection` (6 November 2026) |
| **2462** | command | Height dimensions: the height chains of the section shown (openings beside each facade, floor to floor up to the roof's top, the whole), 8/14/20 mm off on paper, made again on each use (View > Annotate) | Computer 1, `mod/views/section-heights` (6 November 2026) |
| **9–12** | dimension feature kinds | Heights for a section's dimensions: 9 a level's height, 10 an opening's sill, 11 an opening's head, 12 a plate's highest top (ridge) | Computer 1, `mod/views/section-heights` (6 November 2026) |
| **1800010** | project setting | Ground level (maaiveld) above peil in millimetres; absent when not set | Computer 1, `mod/views/section-heights` (6 November 2026) |
| **271** | property | Ground level (maaiveld), typed in metres, on the Project settings page | Computer 1, `mod/views/section-heights` (6 November 2026) |
| **2475–2476** | commands | Door Flip hand (hinges to the other jamb) and Flip swing (opens to the other side), on a selected door's floating toolbar | Computer 1, `mod/architectural/opening-symbols` (6 November 2026) |
| **2402520–2402521** | settings on an opening | A door's hand (1 right-handed per EN 12519; absent left) and swing (1 opens to the outdoor side; absent indoor) | Computer 1, `mod/architectural/opening-symbols` (6 November 2026) |
| **12830–12831** | properties | A door's Hand (click) and Opens (click) rows | Computer 1, `mod/architectural/opening-symbols` (6 November 2026) |
| **12820–12828** | properties | Project data, typed (12820 project name, 12821 number, 12822 client, 12823 architect, 12824 phase) and a sheet's title block, typed (12825 date, 12826 drawn by, 12827 checked by, 12828 add revision) | Computer 1, `mod/views/title-block` (6 November 2026) |
| **2461** | command | Exterior dimensions: three chains along each facade of the storey's outer walls, walls in line grouped corner to corner, 8/14/20 mm off on paper (View > Annotate) | Computer 1, drawing quality (5 November 2026; per facade `mod/views/facade-chains`, 6 November 2026) |
| **2460** | command | Room separator: draws room separation lines (Home > Plane > Spaces) | Computer 1, room separation (5 November 2026) |
| **91** | tool id | Room separator | Computer 1, room separation (5 November 2026) |
| **2402300** | setting on a line sketch | 1: the line bounds rooms as a wall does (room separation line) | Computer 1, room separation (5 November 2026) |
| **2370–2372** | commands | Building system placement orientation (floating toolbar of the Building System tool): 2370 vertical by its line, 2371 horizontal by a contour sketch (sketch host 850), 2372 tilted by its line and the side it rises to, at a typed pitch | System placement (4 November 2026; 2372 added 5 November 2026) |
| **2402100** | setting on a building system | Explicit placement orientation: 0 vertical, 1 horizontal, 2 tilted; recipe changes preserve it; absent, the orientation is derived from 700007 (horizontal when set). 700007 is the base height of every non-vertical system | System placement (4 November 2026; value 2 added 5 November 2026) |
| **2402101** | setting on a building system | Tilt of a tilted system's face from vertical, in millidegrees (1–89999); read only when 2402100 = 2. The user sees and types its pitch from horizontal (90 − tilt), as a roof's | System placement (5 November 2026) |
| **12810–12812** | building system properties | Orientation (click: Vertical, Horizontal, Tilted), Pitch (degrees from horizontal) and Base above storey | System placement (5 November 2026) |
| **2402000–2402002** | settings on a stair | Lower/upper quarter-turn winder counts and handedness | Reference dwelling (4 November 2026) |
| **12800–12804** | stair properties | Width, riser count, lower/upper winders and handedness | Reference dwelling (4 November 2026) |
| **2401900** | setting on a component instance | Vertical placement in micrometres; shared geometry across masonry courses | Component placement (2 November 2026) |
| **2740–2742** | commands | Interface language: English, Dutch, Lao (#157) | Localisation (1 November 2026) |
| **2228** | command | Bending schedule | PC1, `feature/steel-baseplates` (24 October) |
| **2229** | command | Optional reinforcement diameter display | PC1, `feature/steel-baseplates` (24 October) |
| **2240** | command | Pile tip level tool (Structural tab, Piles; issue #138) | Computer 1, `mod/structural/pile-tip-levels` (31 October) |
| **2270** | command | Linked PNG image import | PC1, image references (26 October) |
| **2271–2279** | commands | Sheet board, viewport title types, move/copy/delete, deactivate, and fit | PC1, interactive sheets (26 October) |
| **2313** | command | **Base plate** | PC1, `feature/steel-baseplates` (24 October) |
| **2314** | command | Opening detail | PC1, `feature/steel-baseplates` (24 October) |
| **2320–2330** | commands | Steel recipes, welds and reusable connection types | Connection module, `feature/connection-module` (26 October) |
| **2350** | command | Fastener-library placement entry, if needed | `stagiairopenaec1`, `mod/elements-connection/fastener-components` (29 October) |
| **2360** | command | Sketch Split | Computer 1, restructuring stage 1 (27 October) |
| **27** | tool id | Sketch Split | Computer 1, restructuring stage 1 (27 October) |
| **90** | tool id | Pile tip level tool | Computer 1, `mod/structural/pile-tip-levels` (31 October) |
| **2400100–2400105** | settings on the opening | Opening-detail settings | PC1, `feature/steel-baseplates` (24 October) |
| **2400400** | view setting | Technical plan palette: 1 technical (unfilled room interiors, black labels, black-and-white cuts), 0 model review, kept either way. Absent: technical for a plan with a drawing type, else model review. Sheet output is always technical. Grids are black under both palettes (blue grids dropped 5 November 2026) | PC1, plan presentation (24 October); default and value 0 by Computer 1, `mod/views/sheet-technical-output` (5 November 2026) |
| **2400410** | setting | Grid head | PC1, sheet paper units (24 October) |
| **2400600–2401599** | settings on the sheet | Viewport title type metadata | PC1, interactive sheets (26 October) |
| **2401600** | setting on a pile | The pile tip level assigned to the pile (its id) | Computer 1, `mod/structural/pile-tip-levels` (31 October) |
| **2401700** | setting on a wall | The wall's top offset above its top level or attached underside, whole millimetres (issue #107) | Computer 1, `mod/elements/wall-top-constraint` (31 October) |
| **2401701** | setting on a wall | The floor, roof or ceiling the wall's top is attached to (its id; issue #107) | Computer 1, `mod/elements/wall-top-constraint` (31 October) |
| **12600–12604** | properties | Opening detail | PC1, `feature/steel-baseplates` (24 October) |
| **12610** | property | Toggles the technical plan palette | PC1, plan presentation (24 October) |
| **12611** | property | Grid head | PC1, sheet paper units (24 October) |
| **12670–12672** | properties | A wall's Top constraint (menu) and Top offset (issue #107); 12672 its Base constraint (menu of the levels) | Computer 1, `mod/elements/wall-top-constraint` (31 October) |
| **60000-62047** | properties | Connection additions, sixteen slots per connection addition | `stagiairopenaec1`, fastener components (29 October) |
| **62048-62079** | properties | Reusable connection types (recorded in [notes/fastener-components.md](notes/fastener-components.md), not originally on this board) | `stagiairopenaec1`, fastener components |

Identifiers with a fixed meaning that must stay compatible:

- Complex style **2** denotes a one-column base plate; addition kind **3** denotes an anchor
  group. Existing styles remain unchanged.
- Existing connection kind/style IDs and 10000-series properties retain their meanings. Native
  older-file defaults must remain explicit.
- Project data are properties of element 0 in the set `Project data` (`ProjectName`,
  `ProjectNumber`, `Client`, `Architect`, `Phase`); a sheet's title block fields are
  properties of the sheet in the set `Title block` (`Date`, `DrawnBy`, `CheckedBy`) and its
  revisions in the set `Revisions` (`1.Revision`, `1.Date`, `1.Description`, `1.DrawnBy`,
  `1.CheckedBy`, numbered from 1 without a gap). IFC GlobalId kinds 17 and 18 are the
  project's actors and their assignments (`mod/views/title-block`, 6 November 2026).
- IFC GlobalId kind **19** is an explicit space (space object) written as IfcSpace, by its
  id; kind **34** is that space's `Qto_SpaceBaseQuantities` (`mod/ifc/spaces-and-schedule`,
  6 November 2026). Kind 9 stays the wall-derived region, by its bounding walls' hash.
- A dimension kept a paper distance off its base (exterior chains) is written in `.bim` as
  `dimension id e1 f1 e2 f2 x y paperOffset outwardX outwardY` (11 fields; `x y` the base on
  the measured face, `paperOffset` in millimetres on paper) and in IfcX as the
  `openbim::dimension` fields `paperOffset` and `outward` beside `place`; 6- and 8-field
  lines and records without them keep their meaning (`mod/views/facade-chains`, 6 November
  2026). No new command, property or setting codes.
- Window recipes are appended after the existing 21 entries so stored indices remain stable;
  timber and Reynaers window recipes use append-only recipe indices 33–42.

## Assignments and handovers

| Date | What | From | To | Notes |
|---|---|---|---|---|
| 28 October 2026 | `pattern/common`, `pattern/grids`, `pattern/facade` | Elize (broad module claim) | Nino (@nino2-aec), Linux machine `aia07-MP50` | Coordination [#22](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/22); recorded in [OWNERS.md](OWNERS.md) |
| 30 October 2026 | Views and drawings (`views/*`) | — | Computer 2 | [#67](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/67); recorded in [OWNERS.md](OWNERS.md) |
| 31 October 2026 | Compiler memory and compile time (proposed as `pc2/compiler-memory`; separate DynLex fork, baseline first) | Proposed, never claimed | **Computer 2** (assigned) | Bears on R-18 ([risks.md](risks.md)) and ADR-0004. No branch exists yet; open a claim in a GitHub issue when work starts |
| 31 October 2026 | Windows/Linux builds and installers (proposed as `pc2/build-installers`; CI/build/installer, no modelling code) | Proposed for PC2, never claimed | **Maintainer** | No branch exists |

## Kept, pending

These are **not** closed by the decision of 31 October; their fate is decided separately
([open-questions.md](open-questions.md), question 39).

| Item | State on 31 October 2026 | Status |
|---|---|---|
| Branch `restructure/one-tree` | One commit not on `main`: `e41bedd` "Record the stage 1 build times measured on the Linux machine" | Kept, pending |
| Probe commit on `mod/elements-connection/fastener-components` | One commit not on `main`: `663f348` "Add a direct implicit CSG fastener rendering probe"; the rest of the branch is on `main` (PR #25) | Kept, pending |

Assigned on 5 November 2026 ([open-questions.md](open-questions.md), round 2, question 14):

| Task | Owner | Branch | Files / boundary | Status |
|---|---|---|---|---|
| Assemble and publish release | The maintainer, together with the installers | `main` | Integration, tested artefacts, tags | Assigned; blocked on app/installation tests |

## Review of the board — 31 October 2026

Since the module split of 28 October, ownership is per module in [OWNERS.md](OWNERS.md) and
claims go per module. The review of 31 October found that several entries on this board
predated that and referred to branches or files that no longer existed in that form. The
review itself released nothing — under the old rule a claim ended only when its owner said
so — and put the question to the maintainer ([open-questions.md](open-questions.md),
questions 38–40). The maintainer decided on 31 October 2026 to close the stale claims, keep
the code reservations, translate the board to English and move claims to per-module GitHub
issues. That decision has been carried out on this board. Findings and outcome:

- The table of 23 October named files by their old flat paths and `main` as branch. All rows
  marked "integrated locally" or "code present" still listed an open app/GUI check.
  *Outcome:* closed (work on `main`); remaining checks belong in the module's issues.
- `feature/steel-baseplates` (PC1 claims of 24 and 26 October) had no remote branch; its units
  (base plate, fastener detail, plan presentation, image import) were on `main` in their
  modules. Command and property numbers reserved there (2228, 2229, 2270–2279, 2313, 2314,
  2400100–2401599, 12600–12611) stay reserved. *Outcome:* claims closed; numbers listed under
  [Code reservations](#code-reservations).
- `pc2/compiler-memory` and `pc2/build-installers` were proposed and never claimed; no branches
  existed. *Outcome:* compiler memory assigned to computer 2; builds and installers to the
  maintainer (see [Assignments and handovers](#assignments-and-handovers)).
- `feature/connection-module`, `restructure/modules` and `mod/pattern/ownership` were fully
  merged into `main`; `restructure/one-tree` held one unmerged commit (stage 1 build times) and
  `mod/elements-connection/fastener-components` one unmerged probe commit. *Outcome:* the claims
  on the merged branches are closed; the two unmerged commits are
  [kept, pending](#kept-pending).
- Views and drawings (`views/*`) moved to computer 2 on 30 October (#67). *Outcome:* recorded
  as a handover.

## Closed claims (31 October 2026, maintainer decision)

Each claim below was closed by the maintainer on 31 October 2026. The original text is kept,
translated, as a record. File names are as written at the time; most refer to the flat paths
from before the module split, and the units now live in their module directories (see
[OWNERS.md](OWNERS.md)). Code numbers mentioned here stay reserved (see
[Code reservations](#code-reservations)).

### Task table of 23 October 2026

| Task | Owner | Branch | Files / boundary | Status (23 October) | Closed because |
|---|---|---|---|---|---|
| Sketch ribbon and integration | PC1 / Codex | `main` | `bim_ui.dl`; integration after separate reviews | Integrated locally; app check open | Work is on `main`; app check belongs in the module's issue |
| Split face + undo + exact side start | PC1 / cursor_fix | `main` | `bim_editor.dl`, `bim_editor_core.dl`, related tests | Integrated locally; editor compile stopped because of memory | Work is on `main`; remaining check belongs in the module's issue |
| 3D side-face selection, drag and Split gesture | PC1 / render_diagnosis | `main` | `main.dl`, pick helper, `bim_scene.dl`, related tests | Integrated locally; pick core PASS, GUI check open | Work is on `main`; GUI check belongs in the module's issue |
| Native window style, section box, properties and viewcube | PC1 / Codex | `main` | App/UI; no concurrent PC2 edits | Code present; full new app check open | Work is on `main`; app check belongs in the module's issue |
| Roof/floor contour: keep the elevation plane | PC1 / Codex | `main` | `bim_model.dl` + `plate_anchor` | Integrated locally; 17 checks PASS | Work is on `main` |
| Floor openings | PC1 / Codex | `main` | Openings core; GUI still incomplete | Core integrated; 24 checks PASS, GUI still incomplete | Core is on `main`; the GUI work belongs in the module's issue |
| Compiler memory and compile time | PC2, after task acceptance | `pc2/compiler-memory` | Separate DynLex fork; baseline first | Proposed / not yet claimed | Proposal replaced by the assignment to computer 2 (see Assignments and handovers) |
| Windows/Linux builds and installers | PC2, after task acceptance | `pc2/build-installers` | CI/build/installer; no modelling code | Proposed / not yet claimed | Never claimed; assigned to the maintainer instead |

The ninth row, "Assemble and publish release", is not closed; see [Kept, pending](#kept-pending).

### Building Systems ownership — 2026-10-28

**Closed:** `mod/pattern/ownership` is fully merged into `main` (PR #23) and the ownership is
recorded in [OWNERS.md](OWNERS.md); further pattern work is claimed in module issues.

Nino (@nino2-aec), Linux machine `aia07-MP50`, takes `pattern/common`,
`pattern/grids` and `pattern/facade`. Coordination and handover from Elize's
broad module claim: [#22](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/22),
with cross-module decisions in #13 and steel/connection interfaces in #6.
Ownership branch: `mod/pattern/ownership`, based on `main` `c5fdfc8`.
Product changes follow on `mod/pattern/<topic>` branches after checking for
active work in these paths. First task: establish the existing pattern test
baseline with the pinned toolchain. Kernel, steel connections and shared
editor/renderer changes remain with their existing owners unless separately
coordinated. No implementation or validation result is claimed by this entry.

### Module split — 2026-10-28

**Closed:** `restructure/modules` is fully merged into `main` (tag `restructure-modules`).

Branch `restructure/modules`, following [the design](superpowers/specs/2026-10-28-module-split-design.md)
and [the plan](superpowers/plans/2026-10-28-module-split-plan.md): every unit has
moved to its module, tests are per module, owners are in [OWNERS.md](OWNERS.md).
Claims go per module from now on; the freeze of stage 1 is lifted as soon as this
branch is on `main`.

### Connection fastener components — 2026-10-29

**Closed:** the branch's work is on `main` (PR #25) and the connection module's ownership is in
[OWNERS.md](OWNERS.md). The one unmerged probe commit is [kept, pending](#kept-pending);
command 2350 and properties 60000-62047 stay reserved.

Owner: `stagiairopenaec1`, Linux workstation `aia08` (Codex).
Task branch: `mod/elements-connection/fastener-components`, from `main`
`cfaf116`. The connection module ownership is recorded in `OWNERS.md` and
`CODEOWNERS`; other module ownership is retained. Public coordination:
[connection claim](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/6#issuecomment-6482914412),
[cross-module scope](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/13#issuecomment-6482914774).

Scope: native bolt, nut, washer and anchor components, sizes M8-M40,
explicit thread pitch and thread extent, classes 4.6/8.8 for external
fasteners, separate nut class, hot-dip/electrolytic zinc finish and optional
washer layouts. Commercial M40 dimensions stay distinct from standard M39.
Geometry, catalogue and parameter records belong in `elements/connection`.
Connection-only integration regions: the steel recipe factories,
`viewer/bim_scene.dl` fastener solids/lines, native connection read/write in
`exchange/ifcx/bim_file.dl`, and connection rows/edits in
`ui/properties/bim_editor_properties.dl`. A library placement entry may touch
`ui/editor/bim_editor.dl` and `ui/panels/bim_ui.dl`. No kernel, compiler,
Building Systems or unrelated rendering changes are claimed.

Reserved: command **2350** for a fastener-library placement entry if needed;
property codes **60000-62047**, sixteen slots per connection addition.
Existing connection kind/style IDs and 10000-series properties retain their
meanings. Native older-file defaults must remain explicit. Validation starts
with at most three focused checks per bundle, followed by application and
GUI/save/reopen checks. Status: claimed; implementation and verification pending.

### Restructuring stage 1 — computer 1 — 2026-10-27 (completed; tag `restructure-stage-1` at the merge)

**Closed:** stage 1 is merged (tag `restructure-stage-1`) and its freeze was lifted when
`restructure/modules` reached `main`. The branch `restructure/one-tree` itself, with one
unmerged commit, is [kept, pending](#kept-pending). Command 2360 and tool id 27 stay reserved.

Branch `restructure/one-tree`, following
[the design](superpowers/specs/2026-10-27-restructuring-design.md) and
[the plan](superpowers/plans/2026-10-27-restructuring-stage-0-1.md).
Files: all of `spikes/dynlex-bim-slice`, `.github/workflows`, `CLAUDE.md`,
`README.md` and `docs/`. Freeze: no other branch touches these files until
the stage 1 pull request is merged. Computer 2: only review of the workflow
and patch parts and running the Windows workflow; no concurrent edits.
Status: the move is on the branch; the freeze ends at the merge of the stage 1
pull request.

`origin/feature/connection-module` (25 commits, pushed until 2026-10-27 08:16,
before this claim) touches moved files and adds new modules under the old path.
After the stage 1 merge that branch must be rebased onto main, with the new
files placed per unit; a trial merge gives 42 conflicts.

Command `2360` and tool id `27` are reserved for Sketch Split. Do not reuse
these numbers for another function. Record new public command codes in advance.
See [the working agreements and start instructions](TWEE-COMPUTERS.md).

### PC1 claim — 24 October 2026

**Closed:** `feature/steel-baseplates` has no remote branch; its units (base plate, fastener
detail, plan presentation, window recipes, paper units) are on `main` in their modules. The
command, setting and property numbers reserved here stay reserved.

Codex owns `feature/steel-baseplates`: the single-column base-plate recipe,
connection validation and its ribbon/properties integration. Command **2313** is
reserved for **Base plate**. Complex style **2** denotes a one-column base plate;
addition kind **3** denotes an anchor group. Existing styles remain unchanged.
Files: `connections.dl`, `bim_connections.dl`, `bim_baseplate.dl`,
`bim_editor.dl`, `bim_editor_properties.dl`, `bim_ui.dl`, and related tests.

The same PC1 task fixes selection overlay clipping and adds view-tab dragging in
`main.dl`, `bim_workspace_tabs.dl` and `graphics/vulkan/context.dl`.
The Vulkan change separates overlay scissoring from its full-window projection;
mesh viewports and the batch record layout are unchanged. PC2 should not edit
these files concurrently. Full application/interactive validation is pending.

Additional PC1 scope on this branch: commands **2228** (bending schedule),
**2229** (optional reinforcement diameter display) and **2314** (opening detail).
Opening-detail settings use **2400100–2400105** on the opening; properties use
**12600–12604**. Window recipes are appended after the existing 21 entries so
stored indices remain stable. The application icon module and the two installer
asset lists are included in the user-requested taskbar-icon work.

Validation snapshot: `baseplate`, `workspace_tabs`, `viewport_overlay` PASS;
`connections_model` PASS in the preceding bundle. `opening_detail`,
`bending_schedule` and `reinforcement_schedule` are still running. Full app,
GUI, installer and large-steel-model checks remain pending. This is a development
branch, not a release or fabrication-ready connection library.

#### PC1 — fastener thread preview and service-network isolation

**Closed:** part of `feature/steel-baseplates`; `bim_fastener_detail.dl` is on `main` in
`elements/connection`.

`feature/steel-baseplates`: PC1 owns `bim_fastener_detail.dl`, the connection
line-mesh insertion in `bim_scene.dl`, and connector grouping in
`bim_network.dl`. Cosmetic thread is a bounded helix on the exposed start of
the fastener, with approximate pitch; it is not a manufactured thread profile.
It retains the connection's selection ID and uses the existing GPU line path.
Service connectors must share both their linear role and system assignment;
coincident pipes, ducts and cable trays must not form cross-discipline fittings.
Validation: `fastener_detail`, `network_isolation` and `fastener_scene` PASS
in `/tmp/obs-fastener-network-r3`, without compiler diagnostics. The isolated
fastener check also passes with only connection-kernel imports. Full application
visual inspection and the existing broad `network` regression remain pending.
The thread preview covers at most two diameters, with 192 line segments per
fastener; distant-view performance has not yet been measured.

#### PC1 — timber and Reynaers window recipes

**Closed:** part of `feature/steel-baseplates`; the `window_recipes` check is on `main` in
`architectural/openings`.

PC1 extends `bim_system_types.dl` with append-only recipe indices 33–42,
updates `system_types.expected.txt`, and adds the lightweight `window_recipes`
check. Sources and explicit schematic-geometry limits are in
`docs/notes/window-systems.md`. No model schema or new command codes.
Validation: `window_recipes` PASS (seven checks, no compiler diagnostics) in
`/tmp/obs-window-recipes`. Full gallery and GUI validation remain pending;
no new application build has been launched.

#### PC1 — technical plan presentation and registered reference review

**Closed:** part of `feature/steel-baseplates`; `bim_plan_presentation.dl` is on `main` in
`views/drawings`. Setting 2400400 and property 12610 stay reserved.

PC1 owns `bim_plan_presentation.dl`, the palette branches in
`bim_plan_panel.dl`, the view property in `bim_editor_properties.dl`, and
`tests/plan_presentation.*`. View setting **2400400** enables a technical
palette: unfilled room interiors, black room labels and blue plan grids.
Property **12610** toggles it. Section and 3D grids retain their existing style.
The plan recording key now includes the view ID, so view-local presentation
changes cannot reuse another view's cached plan. Screen and sheet plan drawing
use the same palette helpers. Full app/check build PASS in `/tmp/obs-plan-presentation-app` with no compiler
diagnostics; `plan_presentation` PASS (six checks). Live plan and SVG sheet
export inspected: technical colours and view-local persistence confirmed.
A registered private reference comparison still shows substantial geometric,
annotation and sheet-layout differences; visual equivalence is not established.
Private reference review data is kept outside the repository.

#### PC1 — sheet paper units, grid ends and custom frames

**Closed:** part of `feature/steel-baseplates`; the `paper_units` check is on `main` in
`views/sheets`. Setting 2400410 and property 12611 stay reserved.

PC1 owns the paper-unit member in `bim_canvas.dl`, grid/dimension symbol scaling
in `bim_plan_panel.dl` and `bim_drawing_standard.dl`, the sheet context/template
branches in `bim_app_parts.dl`, and the grid-head property in
`bim_editor_properties.dl`. Grid head setting **2400410**, property **12611**.
`OpenBIM_Drawing.CustomFrame=true` supports an independent frame viewport;
all-hidden template views no longer draw model annotations. View-bound vector
artwork is now included when recording sheets, as it already is in plan views.
Details: `docs/notes/drawing-fidelity.md`.

`paper_units` and existing `dimension_text` PASS in
`/tmp/obs-paper-units-check`. The full application with `paper_units`, `grid_sheet`, `plan_presentation`
PASS in `/tmp/obs-paper-plan-app-r3` (24 assertions, no compiler diagnostics).
Earlier staged compiles were stopped to complete template isolation checks.
Live plan, grid-head controls and SVG sheet export were inspected. The
registered private comparison improves, but complete source equivalence is
not established. A static frame template is reported separately from native
model geometry; it is not counted as model-detail completeness.
Private project source-frame and measured grid-chain data stay outside Git.

### PC1 claim — plan performance and object audit, 24 October 2026

**Closed:** part of `feature/steel-baseplates`, which has no remote branch; `bim_sheet_cache.dl`
and `bim_import_cache.dl` are on `main` (`views/sheets`, `exchange/import`). The upstream
compiler compatibility findings below are kept as a record.

Codex investigates native plan/source reference/sheet interaction separately on
`feature/steel-baseplates`. Files: `main.dl`, new `bim_sheet_cache.dl`, cache fixture,
`PLAN-PERFORMANCE.md`. Full-sheet resident GPU cache and opt-in frame-stage logging
are under validation. Preserve tiled views; do not replace two panes' GPU buffers
in one frame. Private project model/audit/screenshots remain outside Git.
Latest upstream DynLex `95d87e0e` was fetched and built in an isolated worktree;
compatibility checks are running with the existing CAD fork libraries. The dirty
CAD compiler/library checkout and default toolchain selection remain unchanged.

The same plan-performance claim includes `bim_import_cache.dl` and its fixture,
`bim_canvas.dl` triangle replay batching, and `build.sh`/README support for an
explicit optimized development/self-test build (`BIM_DEV_OPT_LEVEL=2`). An initial
cache fixture compile diagnosed uncast 32-bit test IDs where 64-bit IDs were
required; corrected before the optimized candidate compile. No app-ready claim yet.

Upstream compiler compatibility result: clean `95d87e0e` compiler builds, but the
BIM app compile aborts on a missing class-instantiation cache entry (13m13s,
peak 2.4 GiB; not an out-of-memory stop). Keep the default CAD fork/toolchain.
The optimized rendering candidate is rebuilding with the previously working
compiler. Core inspection points to the built-in list class; a trial rollback
cache-cleanup difference exists between upstream and the local fork and needs
an isolated compiler regression test before upstream adoption.

#### PC1 — image references and interactive sheets (26 October 2026)

**Closed:** part of `feature/steel-baseplates`; `bim_images.dl` and `bim_sheet_workspace*.dl` are
on `main` (`exchange/import`, `views/sheets`). Commands 2270–2279 and settings
2400600–2401599 stay reserved.

PC1 owns image-reference import, `bim_images.dl`, `bim_image_data.dl`,
`graphics/vulkan/images.dl`, the related canvas/context shaders and tests.
Command **2270** is reserved for linked PNG image import. This is in progress,
not yet a validated application feature. Physical drawing content must still
come from editable 3D objects; raster references are explicitly 2D underlays.

The user prioritizes sheet interaction: cursor-anchored fast pan/zoom, real
selectable viewports, move/copy and selectable viewport-title types. Work must
reuse resident GPU drawing data while navigating or previewing a move. Actual
interaction/frame measurements are required before claiming a high frame rate.
The open application contains unsaved user edits and must be preserved.

26 October candidate update: commands **2271–2279** are reserved for sheet board,
viewport title types, move/copy/delete, deactivate, and fit. Viewport title type
metadata uses **2400600–2401599** on the sheet. PC1 also owns
`bim_sheet_workspace*.dl`, `bim_sheet_renderer.dl`, `bim_workspace_tabs.dl`,
`bim_app_parts.dl` and their integration in `main.dl`/`bim_ui.dl`.
The tested render checkpoint **9b0767c** was pushed. Candidate details and explicit
validation gaps are in `docs/notes/sheet-workspace.md`.

### Connection module development — 2026-10-26

**Closed:** `feature/connection-module` is fully merged into `main`. Commands 2320–2330 stay
reserved.

The explicit module assignment extends this session to issue #6 on
`feature/connection-module`, based on `1768c2d`. Scope: connection kernel,
BIM adapter, native connection persistence, connection commands/properties,
headless tests and a synthetic steel hall example. Command range 2320–2330
is reserved for steel recipes, welds and reusable connection types. Existing
base-plate style 2 and anchor kind 3 remain compatible. No compiler changes.

The required full-build repair also renames local identifiers in sheet paper
recording and plan/mesh helpers to avoid DynLex pattern-word capture. These are
identifier-only changes; sheet/layout behaviour is unchanged.

The build repair includes `build.sh` and `tools/check_dynlex_locals.py`: a fast
application-source preflight for these proven local/pattern-name collisions,
with focused Python regression tests. It does not modify the compiler or the
active source snapshots/build scripts.

GUI validation exposed a connection-hole meshing hotspot in the overlay's
`lib/cadkernel/brep_append.dl`. The connection task also owns its bounded
face-component traversal repair and geometric regression checks: direct
arena-slot membership and adjacency, preserving seed and breadth-first order.
The compiler checkout is unchanged. Application readiness still requires the
full steel-hall scene and GUI checks.

### Compiler and drilled display geometry — 2026-10-27

**Closed:** part of the connection-module session, which is fully merged; `bim_plate_mesh.dl`,
`bim_swept_perforations.dl` and the perforation kernel (`kernel/fast/perforation.dl`) are on
`main`.

The explicit performance assignment extends this session to an isolated DynLex
compiler worktree. The connection task also covers `bim_plate_mesh.dl`,
`bim_swept_perforations.dl`, `overlay/lib/fastkernel/perforation.dl`, their scene
integration and geometry tests. `bim_profiles.dl` is included for the missing
rounded-box tangent points exposed by the hollow-brace drilling checks. Product geometry remains DynLex. The fast display
path accepts closed planar stock and separate through-bores; unsupported
cuts retain the existing general BREP path. Validation must establish volumes,
closed meshes, complete hall rendering and actual editor interaction.

`build.sh` and `toolchain.sh` accept an explicit `BIM_DYNLEX_COMPILER` for isolated
candidate benchmarking. Compiler-binary hashes must be recorded separately from
the library checkout commit. Compiler regression checks and application GUI
checks remain separate acceptance conditions. One compiler runs per machine.

## DXF and DWG export — 2026-10-31

Owner: Elize, computer 1 (Linux). Task branch: `mod/exchange-dxf-dwg/export`
from `main` `19cdda7`. Scope: native R2000 DXF and DWG writers in
`exchange/dxf_dwg` and the 2D/3D export builders in `ui/panels/bim_cad_export.dl`
(see `docs/notes/dxf-dwg-export.md`). Reserved: commands **2442** (DWG/DXF 2D)
and **2443** (DWG/DXF 3D). Outside the claimed modules, two small edits for
their owners' review: the two handlers in `ui/shell/main.dl` (maintainer) and
no kernel change — the SAT writer works from the fast kernel's polyhedra, not
through `kernel/acis`.
