# Views, grids, levels, georeferencing and building systems: the planning round

**Scope** — planning and hand-off. The [maintainer's answers](../../open-questions.md)
settle the order and ownership of the work. Each linked feature has its own acceptance checks.
Epic: [#67](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/67).

**Decision question:** what must the view, grid, level, georeferencing and building-system
model look like so that a structural plan can be drawn from the model, IFC-based throughout,
before any of it is coded?

**Principle:** IFC first ([#66](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/66)).
Every native object maps to an IFC entity; properties are IFC property sets where IFC defines
them, native property sets only for what IFC lacks. Rules that select or style objects are keyed
by IFC entity type and predefined type, not by native category names.

**Order of attack:** the structural plan first (A3), which needs the one view object (A1), the
layered drawing properties (A2) and the grid work (B).

## A. Views

One kind of object, a **view**, covers plan, section, elevation and detail; the drawing kind
follows from its properties (projection, cut plane and view range, view depth, scale, discipline,
drawing rules). The view is **layered**: a discipline view type (architectural, structural, …)
fixes a set of rules, the view one layer deeper fixes others, and project defaults sit below
both. What each layer fixes is expressed in IFC categories.

| Issue | Item |
|---|---|
| [#56](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/56) | One view object; the drawing kind follows from its properties |
| [#57](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/57) | Layered drawing properties: automated drawing layout (tags, tag sizes, grid appearance) as view properties, keyed by IFC categories |
| [#58](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/58) | Structural plan as the first view type |

### View ownership and migration (#56)

The maintainer settled inheritance and detail ownership in round 1, questions 12, 17 and 18.
Keep one [view definition](../../../views/common/records.dl) per saved view. Its stable ID
connects the browser entry, open tab and any sheet viewport. Renderers can still specialize
by projection.

| Owner | Values and behaviour |
|---|---|
| Project | Defaults for units, drawing standards, north and presentation rules. |
| Drawing type | Discipline and default visibility, annotation, line weights and hatches. Follow the parent chain for unset values. Use IFC entity and predefined type for rule selectors. |
| View | Projection and orientation, level or section line, cut height, range above and below, view depth, rotation, crop, scale and explicit exceptions. A reset reveals the inherited value. |
| Detail | A cropped view with its own scale. Its 2D detail lines and annotations belong only to that view. Generated marks are derived again from the rules. |
| Sheet viewport | Reference the existing `viewId` and retain placement. Changing a viewport's position leaves the view's crop, scale, rules and model untouched. |

Migration sequence for the view and exchange owners

1. Reuse existing view IDs, names, kind codes and `drawingTypeId` links. Interpret a legacy
   kind as its existing projection. Keep the 3D model tab linked to its existing view. Create
   a default only where one is missing. Run initialization twice to detect duplicates.
2. Keep the existing section line and depth for sections and elevations. Retain the level,
   cut height and crop on plans. Preserve the current drawing when translating the legacy
   `automatic` flag. Automatic views inherit. Preserve manual masks as explicit settings
   until their owner resets them. Leave a missing type reference visible for repair.
3. Keep existing dimensions attached to their scope. Give new detail-only geometry an
   explicit owner and copy it when duplicating the detail. Do not assign unowned legacy
   annotations to a detail by proximity. Reject a dangling owner or sheet reference.
4. Read old BIM and IFCX records through the existing readers. Before adding storage fields,
   follow [the IFCX checklist](../../../CONTRIBUTING.md#ifcx-changes). Preserve unedited
   files and unknown records. Compare IDs, display and placement after an edit, reopen and Undo.

Current checks cover initialization and round trips ([views](../../../views/common/tests/views.dl)),
a non-rectangular [crop](../../../views/common/tests/crop_outline.dl), copying and
[placement](../../../views/common/tests/view_editor.dl), and [sheet drops](../../../views/sheets/tests/sheet_drop.dl).
The remaining implementation checks belong with #57 and #58. Exercise a type change with one
overridden category, reset it, then edit a detail line and prove it stays out of the parent
and a sibling detail. Repeat at 1:50 and 1:100 and compare their sheet output.

## B. Grids

| Issue | Item |
|---|---|
| [#59](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/59) | Add lines with a plus handle and a spacing pattern (`4 x 5400`); the numbering continues |
| [#60](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/60) | Renumber and rename lines easily |
| [#61](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/61) | The shape handle at a set distance from the bubble end; extent handles |
| [#62](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/62) | Grid lines are IfcGrid/IfcGridAxis with a height: vertical planes in 3D |

The grid's appearance (bubbles, sizes, line pattern) is one of the drawing properties of A2.

## C. Levels

| Issue | Item |
|---|---|
| [#63](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/63) | A non-rectangular, editable extent per level (relates to #45) |
| [#64](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/64) | Levels are IfcBuildingStorey with their elevation relative to the datum (NAP through the CRS) |

## D. Georeferencing

| Issue | Item |
|---|---|
| [#65](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/65) | Latitude and longitude on the project (worldwide), plus a local CRS where one exists (RD/NAP in the Netherlands) as IfcProjectedCRS and IfcMapConversion |
| [#66](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/66) | IFC first: a table in `docs/domain/` of native object → IFC entity → property sets, gaps marked |

The [datum check](../../../views/drawings/tests/level_datum.dl) covers relative storey
heights and the IFC map conversion. For #65 the maintainer chose a location-based CRS
shortlist and a Protomaps world map in PMTiles hosted by OpenAEC, with a configurable
alternative source. Verify the map against a known control point before accepting #65.

## E. Building systems

Owner of `pattern/`: Nino (see `docs/OWNERS.md`).

| Issue | Item |
|---|---|
| [#68](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/68) | A building system as a window frame (*kozijn*) → IfcWindow, with the KW or FB coding as an option |
| [#69](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/69) | Select a whole system with shape handles around it (with #30) |
| [#70](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/70) | Edit sketch of a whole system: change its outline |
| [#71](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/71) | Round mullions and round panels |
| [#72](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/72) | An open corner: two systems meeting without a corner mullion |

## F. Viewer performance

For [#76](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/76), measure open
time, first frame and orbit on the same large model before changing detail levels. The
viewer and pattern owners then compare the same camera path, visible parts and picking
at each scale. Verify that culling leaves model data and IFC export unchanged.

## Decisions for implementation

Answered by the maintainer on 31 October 2026 ([`open-questions.md`](../../open-questions.md),
round 1, C):

1. **Where each property lives (#56, #57):** project → drawing type → view, each layer falling
   through to the one below. The properties panel shows per value whether it is inherited (grey)
   or overridden (bold, with a reset). The view type is native only, in its own property set.
2. **Acceptance of the structural plan (#58):** the design's §3, plus a comparison with one real
   structural drawing that the maintainer supplies and that stays outside this repository. The
   maintainer makes that comparison themselves, on a build of `main`, at the end (5 November).
3. **Grid pattern syntax (#59):** both `4x5400` (also `4*5400`) and `5400 6000 5400`, in
   millimetres; new lines go in the direction of the end where the plus handle sits. Levels get
   no plus handle; they are added one at a time.
4. **KW and FB codings (#68):** round 3, question 2 supersedes the earlier deferral.
   The maintainer supplies one anonymised frame schedule per coding outside the repository.
   Derive and verify the tag and schedule rules against both examples.
5. **Reference schema (#66):** IfcX, taking entity names and property sets from IFC4.3 as far as
   possible; native-only property sets carry the prefix `OpenAEC_`
   ([ADR-0010](../../architecture/decisions/0010-ifcx-as-the-reference-schema.md)).

The answers to the per-issue questions (#56–#65, #68–#72) are in the same table and go to each
issue.

## Verdict

A1–A3 and B can be built: questions 1–3 are answered. C and D follow in parallel, with the CRS
chosen from a shortlist by world location and stored in both WGS-84 and the local system (#65).
The pattern owner coordinates E with #30 and the viewer owner measures F first.
The KW and FB examples remain inputs to the implementation of #68.
