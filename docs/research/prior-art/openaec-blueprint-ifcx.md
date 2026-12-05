# The OpenAEC Blueprint's IFC tab and its IFCX document

**Decision question:** What is the IFCX view of the OpenAEC Blueprint (where it sits, what it
shows, what one does there), and does the `.ifcx` that Open BIM Studio writes conform to what the
Blueprint's IFCX layer and the IFC5 schema files it imports expect?

**Status:** draft
**Author:** Open BIM Studio maintainers
**Last updated:** 2026-12-05

---

## Summary

The Blueprint has no tab called IFCX: its ribbon tab **IFC** shows the open model "in IFCX terms"
(node tree left, header with a 3D / IFCX JSON switch in the middle, the selected node's attributes
or raw JSON right), read-only, on the open pull request
[#118](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint/pull/118) and in its Tauri form
only. Open BIM Studio's `.ifcx` is valid `ifcx_alpha` in shape and in every attribute value
measured, but the reference model showed three plain writer mistakes (attributes declared nowhere,
stairs and ramps outside the project's tree, the user's directory in the header id), and the two
programs do not open each other's documents: each asks for its own document node.

## What it is

The [OpenAEC Blueprint](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint) is the standard
application every OpenAEC tool starts from, in a Tauri form and a Rust (iced) form. Read at
`2eb8a95` (main, 18 November 2026) and `00e17bb` (branch
`feat/ifc-structure-section-box-account`, pull request #118, 1 December 2026).

**The document.** Every Blueprint document is an `.ifcx` file written and read by the crate
`crates/openaec-ifcx` (`docs/ifcx.md`, `crates/openaec-ifcx/src/lib.rs`): a header (`id`
`openaec-blueprint-<name>`, `ifcxVersion` `ifcx_alpha`, `dataVersion`, `author`, `timestamp`),
`imports: []`, `schemas` with **every attribute the file uses**, and `data` with a document node
(`openaec::blueprint::document`), a drawing node with one child per object
(`openaec::canvas2d::entity` in millimetres plus `usd::usdgeom::basiscurves` in metres, Z up) and a
calculation sheet node. Every node is written with `path`, `children`, `inherits` and
`attributes`. Nodes of other software are kept: `read` returns them as `other`, `write` puts them
back at the end.

**The IFC tab** (pull request #118; `docs/3d-en-ifc.md` section "Tabblad IFC: de IFC-structuur",
`style-book/project-templates/Tauri+React/src/components/ifc/IfcStructure.tsx`,
`src/openaec/ifcxView.ts`, `src/components/ribbon/IfcTab.tsx`, strings in
`src/i18n/locales/en/ifc.json`). It is the ribbon tab **IFC**, between Start and 3D Viewer. While
it is the active ribbon tab the three panes change:

- **Left, "IFCX nodes"**: the tree of project, site, building, storeys and spaces with each
  spatial node's elements under it (by class and name). A row shows the name, the class and the
  number of children; the path (the GlobalId) is the tooltip. Above the tree: the schema, the
  number of nodes, Expand all and Collapse all. It opens down to the storeys.
- **Middle**: a header "IFC structure" with the schema, the file and the counts (nodes, spatial,
  elements, classes, entities) and a switch **3D** / **IFCX JSON**; under it the 3D view or the
  whole model as an IFCX document (`header` and `data`; the first 3000 nodes), with Copy.
- **Right, the node**: its name, class and path (with Copy path), two tabs **Attributes** (the
  key with its namespace dimmed, the value) and **Raw JSON** (with Copy), then **Parent** and
  **Children** as rows one can click. With nothing selected: the model's header.
- **Ribbon groups**: File (Open IFC), Model (Spaces, Expand all, Collapse all), Structure (3D,
  IFCX JSON), Selection (Isolate, Hide, Show all, Zoom to selection).

Selection goes both ways: a node selects its element in 3D (a spatial node everything under it,
a double click zooms), an element picked in 3D opens the tree down to it. The view is derived in
the frontend from the IFC (STEP) model the crate `openaec-ifc` read; it is not an IFCX export.
There is **no search** in this tree (the IFC Explorer on the Start tab has one: name, class,
GlobalId or `#id`), **no editing**, **no validation** and no composing of layers. The Rust form
does not have the view yet (`docs/3d-en-ifc.md`, table "In de code": "nog niet").

## Evaluation

Open BIM Studio's writer (`exchange/ifcx/bim_ifcx.dl`) against the Blueprint's crate and the three
schema files both name. The measured file is the reference model of the drawing rounds (a villa of
three storeys, 429 nodes, 343 kB), written by the application on 1 December 2026.

| Criterion | Finding | Evidence type | Source / method |
|---|---|---|---|
| File shape | `header`, `imports`, `schemas`, `data`, as the Blueprint writes | measured | key set of the file |
| Header fields | the same five fields; `ifcxVersion` `ifcx_alpha`, `dataVersion` `1.0.0` | measured | header of the file against `lib.rs` `write` |
| Header id | `open-bim-studio/` + **the absolute path of the file** + `@` + timestamp: the user's directories travel with the file. The Blueprint writes `openaec-blueprint-<name>` | measured | header of the file; `ui/editor/bim_editor.dl` `save bim editor to` |
| Node shape | empty `children`, `inherits` and `attributes` are left out; the Blueprint always writes all four. Both read each other's shape (`read` uses `get`) | measured | key sets of the 429 nodes; `lib.rs` |
| Paths | UUIDs derived from the project and the element id; the Blueprint uses readable paths (`openaec-blueprint-drawing-3`), its IFC tab the GlobalId. No conflict | measured | file; `ifcxView.ts` `pathOf` |
| Imports | three: `ifc@v5a`, `prop@v5a`, `usd@v1` from ifcx.dev; the Blueprint imports nothing and declares `usd::usdgeom::basiscurves` itself | measured | file; `lib.rs` `schemas` |
| Every attribute declared | **no**: 4 `openbim::` attributes (`drawingType`, `phase`, `properties`, `settings`; 46 uses) and 7 `bsi::ifc::prop::` names that `prop@v5a.ifcx` does not define (`GrossFloorArea`, `LongName`, `NetFloorArea`, `NumberOfRiser`, `PredefinedType`, `RiserHeight`, `TreadLength`; 29 uses) are in neither `schemas` nor an import. The Blueprint's rule: every attribute stands in `schemas` | measured | attributes of the file against its `schemas` and the three files fetched from ifcx.dev |
| Attribute values | every value of an attribute the imports define has the declared type (0 violations in 1,100 values, nested members included) | measured | type check against the three schema files |
| References | no child or inheritance names a missing path; no path occurs twice | measured | file |
| One tree | **no**: besides the root and the two materials (reached by `inherits`), one stair and two ramps are nobody's child. The writer lists a storey's walls, slabs, sketches, members, meshes, instances, reinforcement, connections and spaces as children, and leaves out stairs, ramps, railings and curtain walls | measured | file; `bim_ifcx.dl`, the storey loop |
| Units | geometry in metres, Z up, as the Blueprint's curves; the element's own record in metres too, the project's display unit in `openbim::project` | measured | file; `lib.rs` `curve` |
| The Blueprint opens the file | **no**: `openaec_ifcx::read` returns "Dit IFCX-bestand bevat geen document van de OpenAEC Blueprint" (no `openaec::blueprint::document` node) | measured | throwaway program on the crate, built with `cargo --offline` |
| The Blueprint keeps the nodes | yes, 429 in and 429 back as `other`; but its `write` drops the file's `imports` and `schemas`, and three numbers changed in the last digit (`9.475000000000001` became `9.475`): `serde_json` without `float_roundtrip` | measured | the same program |
| Open BIM Studio opens a Blueprint document | **no**: "this IfcX file carries no Open BIM Studio model (no openbim::project)" | measured | the crate's sample document opened in the dev build |
| Open BIM Studio keeps the nodes of other software | **no**: opening rebuilds the model from the `openbim::` records and saving writes the model alone | inferred | `exchange/ifcx/bim_ifcx_read.dl` `the bim native text of ifcx` |

## Measurements

- **Hardware:** the development computer of the drawing rounds.
- **Versions:** Blueprint `2eb8a95` (crate) and `00e17bb` (IFC tab); Open BIM Studio `a4a478c1`;
  cargo 1.87.0; schema files fetched from ifcx.dev on 3 December 2026 (`ifc@v5a.ifcx` 13 schemas,
  `prop@v5a.ifcx` 19, `usd@v1.ifcx` 4).
- **Benchmark model:** the reference villa of the drawing rounds (not in `reference/`; a model
  made in the application).
- **Method:** a Rust program of forty lines outside this repository with a path dependency on
  `crates/openaec-ifcx` calls `read` on the file, writes a Blueprint document that carries the
  file's nodes as `other` and reads it back; a Python script checks the file against its own
  `schemas` and the three imported schema files (declared, type of the value, references, roots).

| Test | Result |
|---|---|
| `openaec_ifcx::read` on the file | error: no Blueprint document |
| nodes carried through `write` and `read` | 429 of 429, three numbers differ in the last digit |
| attributes declared nowhere | 11 names, 75 uses |
| values against the imported schemas | 0 violations |
| nodes that are nobody's child and carry an IFC class | 3 (one `IfcStair`, two `IfcRamp`) |
| the Blueprint's sample document in Open BIM Studio | refused: no `openbim::project` |

## Strengths

Open BIM Studio writes real IFC5 composition: elements under storeys, materials and types by
`inherits`, geometry as `usd::usdgeom::mesh`, IFC classes with their bSDD URI, and every native
record beside them, so the file opens again as it was. The Blueprint's IFC tab is a clear way to
show exactly that structure.

## Weaknesses

The Blueprint's IFC tab shows a derived view of a STEP model, not a file it can write; its
document layer knows three node kinds of its own. Neither program opens the other's document.

## Risks

`ifcx_alpha` and the `v5a` schema files are development versions: names under `bsi::ifc::prop::`
that this application uses and buildingSMART has not defined may be defined differently later.

## Verdict

Take the Blueprint's IFC tab as it is defined (place, panes, names), shown from the real export
of the open model rather than from a derived view, with the search of its IFC Explorer and the
findings of this note per node. Fix in the writer, as plain mistakes: declare every attribute
the file uses, hang stairs, ramps, railings and curtain walls under their storey, and keep the
directory out of the header id.

Needing a decision of the maintainer, not settled here:

1. **A shared document node.** Should Open BIM Studio write an `openaec::blueprint::document`
   node (name, notes, report, parts, model) so that Blueprint tools open its files, and should it
   open a file that has only that node? Today both refuse.
2. **Nodes of other software.** The Blueprint keeps them; Open BIM Studio drops them on save. To
   keep them the model needs a store for foreign nodes (the model unit is at its line ceiling).
3. **Names under `bsi::ifc::prop::` that buildingSMART has not defined.** Declared in the file's
   own `schemas` after the fix; the alternative is to move them to the `openbim::` namespace,
   which changes what other software reads.
4. **Always writing `children`, `inherits` and `attributes`**, as the Blueprint does. IFC5 and
   both readers accept their absence; writing them costs bytes only.

For the Blueprint, to report there: `write` drops a carried file's `imports` and `schemas`, and
numbers of carried nodes lose their last digit.

## Sources

- [OpenAEC Blueprint](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint): `docs/ifcx.md`,
  `crates/openaec-ifcx/src/lib.rs`, `docs/standaardapplicatie.md`, `docs/3d-en-ifc.md`
- [Pull request #118, the IFC structure tab](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint/pull/118)
- [IFC5 development repository](https://github.com/buildingSMART/IFC5-development)
- Schema files: <https://ifcx.dev/@standards.buildingsmart.org/ifc/core/ifc@v5a.ifcx>,
  <https://ifcx.dev/@standards.buildingsmart.org/ifc/core/prop@v5a.ifcx>,
  <https://ifcx.dev/@openusd.org/usd@v1.ifcx>
- [ADR-0010](../../architecture/decisions/0010-ifcx-as-the-reference-schema.md)
