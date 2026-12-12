# Opening and changing Revit files through rvt-dll

**Decision question:** What can "open a Revit file and change it" mean in Open BIM Studio today,
given what the [rvt-dll](https://github.com/OpenAEC-Foundation/rvt-dll) library can do, and by
which route should the application reach the library so that neither build is touched?

**Status:** draft (the route is proposed; nothing here has been tried on a real Revit file)
**Author:** Open BIM Studio maintainers
**Last updated:** 2026-12-12

---

## Summary

**Opening** means importing: a separate reader program built on rvt-dll writes the Revit model as
one JSON document, Open BIM Studio turns that into its own native model, and from then on the
model is edited and saved here (IfcX, `.bim`) and exported as IFC. **Changing the `.rvt` file
itself is not possible**: the library has no writer of any kind, and none is planned in its
architecture note; the application refuses to save over a `.rvt`. The import path is built and
tested against hand-written documents and a stand-in reader, and is **unverified on real Revit
files**, of which there is none on the machines it was built on.

## What it is

rvt-dll is a Rust workspace of the OpenAEC Foundation that reads Autodesk Revit project files
without Revit, written under clean-room rules from black-box analysis of files. It is pre-alpha.
Its crates: `rvt-core` (compound file, partitions, chains), `rvt-model` (a neutral model, one
serialisable struct per object kind), `rvt-read` (the readers), `rvt-export` (triangle meshes,
views, schedules, sheets), `rvt-ffi` (a C ABI) and `rvt-cli`.

The maintainer asked (in Dutch) for a way to open Revit files and change them, pointing at this
library, with the constraint from the earlier spike that the Rust build files stay intact: the
application's build is DynLex and C and gains no Cargo step.

## Evaluation

Each row is **measured** (run or counted here), **claimed** (the library's own documents say so)
or **inferred** (reasoned from its source, not run).

| Criterion | Finding | Evidence type | Source / method |
|---|---|---|---|
| Revision looked at | `d0555264` of 24 November 2026, the head of `main`; the spike used to pin `fc9c5ac7` of 29 October | measured | `gh api repos/OpenAEC-Foundation/rvt-dll/commits`; the head's tree read from its tarball |
| Licence | LGPL-3.0-or-later at the head (`Cargo.toml`, `LICENSE.md`, `NOTICE.md`); the October revision declared `LicenseRef-Proprietary` | measured | [Cargo.toml](https://github.com/OpenAEC-Foundation/rvt-dll/blob/d055526424d6c1d8fcff9c3a72613879eaa5df1f/Cargo.toml), [NOTICE.md](https://github.com/OpenAEC-Foundation/rvt-dll/blob/d055526424d6c1d8fcff9c3a72613879eaa5df1f/NOTICE.md) |
| Builds against the head | The spike compiled against `d0555264` without a change, 12.9 s | measured | `cargo build --release` in `spikes/rvt-port` |
| A writer for Revit files | **None.** No function in the six crates writes a compound file, a partition stream or an element body. `rvt-core` only inflates (`flate2::read::DeflateDecoder`, `chain.rs`); the only encoders are the viewer mesh format (`rvt_export::mesh::encode`) and JSON through serde | measured | search of every `.rs` under `crates/` at the head for `fn write`, `fn save`, `fn encode`, `Encoder`, `Compress` |
| A writer planned | Not in the plan: the architecture note's goals are query, conversion to open formats and a C ABI; its status table says "Exporters: not started" | claimed | [docs/ARCHITECTURE.md](https://github.com/OpenAEC-Foundation/rvt-dll/blob/d055526424d6c1d8fcff9c3a72613879eaa5df1f/docs/ARCHITECTURE.md) |
| IFC, STEP, DXF, DWG export | None in the code, though the repository description and `rvt-export`'s first line announce them | measured | `crates/rvt-export/src/lib.rs` at the head: `browser`, `mesh`, `props`, `rebar`, `saved`, `schedules`, `sheets`, `views` |
| Changed since the October pin | Added: sheets and browser order, joins, load-bearing flag, family images, materials' cut patterns, phasing, fonts, faster opening, licence and notice. Not added: a writer, an exporter, rooms, beams' axes, name tables | measured | commit list and a file diff of the two trees |
| Typed records | Levels, compound types with layers, walls, floors, ceilings, roofs, columns (levels and offsets), family instances (placement), hosted (host, position, sill), stairs with runs, railings, MEP segments and systems, topography, pads | inferred | `crates/rvt-model/src/lib.rs`, `crates/rvt-read/src/lib.rs` at the head |
| Parity of those readers | 0 mismatches against the clean-room reference on 111 files (1416 walls, 1487 types, 161 floors, 41 008 instances) | claimed | docs/ARCHITECTURE.md, status table |
| Rooms | No reader. Rooms have no saved graphics either, so they do not arrive as meshes | measured | search for `Room` at the head: no reader |
| Beams | Family instances with an insertion point; no axis. They arrive as meshes | inferred | `Instance` in `rvt-model` |
| Names of categories and built-in parameters | No table. Sixteen categories have a name as a viewer batch | measured | `instance_batch`, `saved_batch` in `rvt-export/src/mesh.rs` |
| Sizes of doors, windows, columns | Not in the typed records; family geometry is read for meshing only | inferred | `Instance`, `Hosted`, `Column` |
| Fixtures | None, by rule: no Revit files or exports derived from them in the repository | claimed | [README.md](https://github.com/OpenAEC-Foundation/rvt-dll/blob/d055526424d6c1d8fcff9c3a72613879eaa5df1f/README.md), "Test data" |
| The library on a real file | Not run here: there is no Revit file on these machines | — | — |

## Measurements

- **Hardware:** AMD Ryzen 7 9700X, Linux 7.0 x86-64.
- **Versions:** rvt-dll `d0555264`, rustc 1.87.0; Open BIM Studio on branch `agent/revit-import`.
- **Benchmark model:** none from `reference/`. A compound file without streams (generated by
  `spikes/rvt-port/client.py`) for the reader; hand-written documents
  (`exchange/ifcx/tests/fixtures/revit/`) for the importer.
- **Method:** `python3 spikes/rvt-port/client.py --self-test`; `bash build.sh test
  revit_import_structure revit_import_elements revit_open`; File > Open in the built application
  with a stand-in reader beside it.

| Test | Result |
|---|---|
| Reader, `convert` on the empty container | exit 0, a valid version 1 document of 599 bytes with 21 empty lists; four refusals exit 1 or 2 with one line |
| Importer, frame of a document (`revit_import_structure`) | refuses non-JSON, another format, a newer version, an unknown unit; feet become metres (10 ft = 3.048 m), metres stay; levels sorted with storey heights; grids |
| Importer, a small house (`revit_import_elements`, 40 elements of 14 kinds) | 22 native, 4 as mesh, 14 left out, each with a reason; the model's own reader accepts the text |
| Opening (`revit_open`) | the message without a reader; a failing reader's own line; a stand-in reader's document opens in the editor, saves as IfcX and opens again as the same model; saving over the `.rvt` is refused |
| The built application on a private display, stand-in reader beside it | File > Open (Ctrl+O) on a `.rvt` name and the same name on the command line both show the fixture's house in plan with the import's summary in the status line; the model is "Untitled" and unsaved; the `.rvt` file is byte for byte as before. Without the reader the status line says where to get it |
| Full test set | 477 pass, none fail |

The importer's numbers say that it does what its tests say on documents that follow the
contract. They say nothing about Revit files.

## What "open" is

```
model.rvt --[rvt-port convert, a separate program]--> JSON (rvt-convert 1) --[importer, DynLex]--> native model
```

- **Transport: a process and a file**, not a port and not a library. The editor already starts
  programs through `system` (the file dialog, the drawing import) and reads files; a port would
  need sockets in the platform shim on two operating systems, a library would put Rust in the
  application's link. A one-shot process has no life cycle to manage and no listening socket to
  protect. It follows [ADR-0017](../architecture/decisions/0017-scripting-bridge-is-a-separate-process.md)
  in spirit: other languages reach the application through a separate process. The price: the
  whole model crosses as text, and the window waits while the reader runs.
- **The contract** is [`docs/notes/revit-convert-contract.md`](../notes/revit-convert-contract.md),
  versioned; the importer refuses a version it does not know.
- **The importer** (`exchange/ifcx/bim_revit_import.dl`) writes the native file text, which the
  model's own reader then checks, as it checks an IfcX file. Native: levels, grids, compound
  types with layers, walls, floors, ceilings, flat and single-pitch roofs, columns, doors and
  windows on their wall, straight single-run stairs, railings; and beams and rooms once a reader
  supplies them. Everything else the reader drew becomes a free mesh with its Revit id, category,
  type and stored parameters as properties. An element that cannot be native says why in the
  report and keeps its mesh. Feet become metres in one function.
- **The report** counts per kind what was read, became native, became a mesh and was left out,
  with every reason and how often it held.

## What "change" is, and is not

A model imported from a Revit file is a native model. It can be changed, saved as IfcX or `.bim`
and exported as IFC. The Revit file is never written: the application refuses `.rvt` as a save
name, and an imported model has no file name until it is saved under one.

Writing changes back into the `.rvt` needs a writer upstream, and that is a different size of
work than the reader (**inferred**, from the library's source and the public container format):

1. **A container writer.** A compound file writer
   ([MS-CFB](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-cfb/53989ce4-7b05-4f8d-829b-d08d6148375b)
   is public), the partition streams, the gzip members and the chains; `rvt-core` reads these and
   writes none.
2. **A complete grammar of every record that is touched.** Most typed readers find their fields
   by searching an element's body for markers and reading at offsets from them (for example
   `hosted.rs`). That is enough to read a value and not enough to write the body again. The
   generic object records, which the library decodes completely by schema for files of Revit 2023
   and later, are the only layer from which re-encoding is conceivable.
3. **Everything Revit derives and stores.** Saved graphics, the element table, joins, the views'
   caches, worksharing and history data would have to be regenerated or invalidated in a way
   Revit accepts. Which of them Revit rebuilds on opening is unknown.
4. **An oracle.** The only test that a written file is valid is opening it in Revit, across the
   versions supported; the reader's parity checks against a reference export have no counterpart
   for writing.
5. **A decision of the rights holder's kind.** The library's notice rests on reading for
   interoperability. Writing files that Revit opens is a further step the library's maintainers
   would have to take deliberately.

Routes that return changes to a Revit user without writing `.rvt`, none of them built or tried
here (**claimed** by their own documentation):

- IFC out of Open BIM Studio, opened or linked in Revit
  ([Autodesk's open-source IFC exporter and importer](https://github.com/Autodesk/revit-ifc)).
  This exists today on our side (Collaborate > Export > IFC).
- A list of changes applied inside Revit through its API by an add-in or a Dynamo graph. It needs
  Revit and is outside this project.

## Strengths

- Neither build is touched: no Rust in the application's build, no change to rvt-dll.
- The importer is tested for real without a Revit file, because the contract stands between it
  and the reader.
- Nothing disappears silently: every element is native, a mesh, or in the report with a reason.
- The licences stay apart (LGPL reader, MPL application, a file between them).

## Weaknesses

- The whole model crosses as JSON text. Size and time on a real project are unknown.
- Geometry that is not native is triangles from the viewer scene, in single precision.
- Sizes of doors, windows and columns come from bounding boxes; rooms and beams do not come at
  all until the library reads them.
- The reader is a spike that has to be built by hand and placed beside the application.

## Risks

- The contract was written from the library's source, not from its output on a file. The first
  real file may show members that differ. → the checklist in
  [`docs/notes/revit-reader.md`](../notes/revit-reader.md).
- A wall's stored location line may not be its centreline: walls would then stand half a
  thickness off. Not knowable without a file.
- The model's reader may refuse constructions the importer lets through. One refused line costs
  its element (it is imported again as a mesh), up to 50 elements; a fault that names no line
  costs the import.
- The window waits while the reader and the import run.
- Dropping a file on the window is not handled for any file type, so not for `.rvt` either; File >
  Open and the command line are the two ways in.
- Users may read "open Revit files" as "save Revit files". The messages say otherwise; the
  documentation must too.

## Verdict

**Recommend the import route as built, as a proposal until one real file has been through it;
reject writing `.rvt` as a goal for now.**

- Opening a Revit file as an import into the native model is the right meaning of "open", and the
  process-and-file transport is the smallest thing that honours "the Rust build files stay
  intact". Built: the reader's `convert` mode (in the spike), the contract, the importer, File >
  Open, the report.
- Changing the Revit file is not available and should not be promised. The specific missing
  evidence for reopening that question is upstream: a writer for the container and a complete
  record grammar in rvt-dll, and a statement from its maintainers that writing is in scope.
- The experiment that settles the open half: the ten steps of the checklist in
  `docs/notes/revit-reader.md` on one Revit model the maintainers may use. Until then this note
  stays a draft and the route "proposed".
- The reader should leave `spikes/` for a repository of its own (plan in the same note).

## Sources

- [rvt-dll repository](https://github.com/OpenAEC-Foundation/rvt-dll), read at
  [`d0555264`](https://github.com/OpenAEC-Foundation/rvt-dll/tree/d055526424d6c1d8fcff9c3a72613879eaa5df1f):
  `README.md`, `NOTICE.md`, `Cargo.toml`, `docs/ARCHITECTURE.md`, `crates/rvt-model/src/lib.rs`,
  `crates/rvt-read/src/lib.rs`, `crates/rvt-read/src/hosted.rs`, `crates/rvt-core/src/chain.rs`,
  `crates/rvt-export/src/lib.rs`, `crates/rvt-export/src/mesh.rs`, `crates/rvt-export/src/props.rs`
- [MS-CFB: Compound File Binary File Format](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-cfb/53989ce4-7b05-4f8d-829b-d08d6148375b)
- [Autodesk revit-ifc](https://github.com/Autodesk/revit-ifc)
- [`spikes/rvt-port/README.md`](../../spikes/rvt-port/README.md): the earlier spike and its measurements
- [`docs/notes/revit-convert-contract.md`](../notes/revit-convert-contract.md),
  [`docs/notes/revit-reader.md`](../notes/revit-reader.md)
