# Spike: rvt-port — the Revit reader behind a local port

> **Throwaway spike.** Not product code, not part of `build.sh`, exempt from the quality
> standards (see [`../README.md`](../README.md)). It answers one question and is then deleted or
> rewritten; it must not grow into the product by staying here.

## Decision question

**Can Open BIM Studio read Revit files through
[rvt-dll](https://github.com/OpenAEC-Foundation/rvt-dll) behind a local port, leaving both
builds untouched?**

"Both builds" means: the rvt-dll repository and its Cargo build are not edited, copied or
vendored, and the Open BIM Studio build (DynLex, no Rust) gains no Rust step. The only link
between them is a separate program that speaks a line protocol on `127.0.0.1`.

## What is here

| File | What it is |
|---|---|
| `Cargo.toml`, `Cargo.lock`, `src/main.rs` | A standalone crate, its own workspace root, producing one binary `rvt-port`. It depends on `rvt-read`, `rvt-model` and `rvt-export` by git revision `d055526424d6c1d8fcff9c3a72613879eaa5df1f`, the upstream head of 24 November 2026 and the first revision under LGPL-3.0-or-later (it was `fc9c5ac7`, declared proprietary, until 3 December). `src/convert.rs` is the one-shot mode. |
| `client.py` | A client in standard-library Python: starts the server, runs either a protocol self-test or a walk through a real file. |
| `.gitignore` | Keeps `target/` out of the repository. |

## Run it

```sh
cd spikes/rvt-port
cargo build --release                       # fetches rvt-dll and five crates.io crates
python3 client.py --self-test               # no Revit file needed
python3 client.py /absolute/path/model.rvt  # summary, a few elements, exports
./target/release/rvt-port --port 47810      # or by hand; 47810 is the default, 0 = any free port
./target/release/rvt-port convert /path/model.rvt /path/model.json   # one shot, no port
```

## One-shot mode

`rvt-port convert IN.rvt OUT.json` writes the whole model as one JSON document and exits; no
port, no state. This is what Open BIM Studio's File > Open runs
(`exchange/revit/bim_revit_open.dl`): starting a process and reading a file is all the editor
needs, where the port would need sockets in the platform shim. The document is format
`rvt-convert` version 1, specified in
[`docs/notes/revit-convert-contract.md`](../../docs/notes/revit-convert-contract.md). The port
stays for the automation side.

The server prints one line, `rvt-port listening on 127.0.0.1:PORT`, and then serves until it
receives `shutdown`. The client writes its output to `~/.cache/obs-loop/rvt-port/` (`--out DIR`
to change it) and refuses a folder inside the repository.

By hand:

```sh
printf '%s\n' '{"verb":"ping"}' | nc -q1 127.0.0.1 47810
```

## Protocol (version 1)

Plain TCP on `127.0.0.1` only. A request is one line of UTF-8 JSON, at most 1 MiB, with a
`verb`; the reply is one line of JSON. Requests on a connection are answered in order; several
connections may be open and share the handles. A request may carry a `tag` of any JSON type,
which comes back unchanged.

```json
{"verb":"open","path":"/data/model.rvt","tag":1}
{"ok":true,"result":{"handle":1,"summary":{...}},"ms":412,"tag":1}

{"verb":"open","path":"model.rvt"}
{"ok":false,"error":"path \"model.rvt\" is not absolute","ms":0}
```

Every path must be absolute and free of `..`. Documents are held in memory by handle (at most
8); the server keeps no state on disk and writes one file only, the `out` of an `export`, which
must not exist unless `"overwrite": true` is given and whose folder must exist already.

| Verb | Fields | Result |
|---|---|---|
| `ping` | | `name`, `protocol`, `library_rev`, the lists of `verbs`, `typed` kinds and `export_formats` |
| `open` | `path` | `handle` and the `summary` below |
| `summary` | `handle` | `path`, `version` (Revit year), `bits`, `element_count`, `has_object_records`, `class_count`, `levels` (id, name, `elevation_ft`), `categories` (`category` id and `count`, largest first) |
| `classes` | `handle` | schema class name → number of elements |
| `levels` | `handle` | the library's `Level` records (id, name, elevation, origin, extents, type) |
| `grids` | `handle` | per grid `id`, `name` and, for straight grids, the end points `a_ft`, `b_ft` |
| `elements` | `handle`, `category` (built-in id, e.g. `-2000011` walls) or `class` (schema class, subclasses included), `offset`, `limit` | `total` and `items`: `id`, `class`, `category`, `bbox_ft`, `view`, `partition`, `chain` |
| `element` | `handle`, `id`, `object` (default true) | the element-table `info`, its `class`, and its full object view: every field of its schema class with typed values, element references and nested objects |
| `params` | `handle`, `id` | the parameter values stored on the element: `param` id, `kind` (number, integer, text, element), `value`, and `name` and `spec` for project, shared and family parameters |
| `typed` | `handle`, `kind`, `offset`, `limit` | the library's own primitives of one kind, as it serialises them (lengths in feet): walls with location curve, type and levels; floors and roofs with sketch curves; instances with placement; MEP segments; and so on. `ping` lists the 23 kinds |
| `triangles` | `handle`, `id` | the triangles of one element from Revit's saved graphics: `count` and `triangles`, nine numbers each, model coordinates in feet, Z up |
| `scene` | `handle` | the viewer scene: per batch (one per category) its `name`, `color`, vertex, triangle and element counts; bounds and levels. Metres, Y up |
| `batch` | `handle`, `name` | one batch inline: `positions`, `normals`, `indices` and the index range per element (up to 200 000 triangles) |
| `views` | `handle`, `all`, `offset`, `limit` | model views: kind, name, camera, section and crop box, level, view range, scale |
| `schedules` | `handle`, `rows`, `offset`, `limit` | schedules with columns, filters and sorting; the computed rows with `"rows": true` |
| `export` | `handle`, `format`, `out`, `overwrite` | writes one file and returns `format`, `out`, `bytes` |
| `close` | `handle` | `{"closed": handle}` |
| `shutdown` | | `{"stopping": true}`, then the process exits |

Listings take `offset` and `limit` (default 100, 0 = all) and return `total`, `offset`, `items`.

Export formats:

| Format | Content | Writer |
|---|---|---|
| `rvtm` | the whole scene in the library's binary mesh format (batches, element ranges, vertex colours, element properties, levels) | `rvt_export::mesh::encode` |
| `json` | the document facts and every `typed` kind in one JSON object | the library's serialisers |
| `obj` | the scene as Wavefront OBJ, one object per batch, metres, Z up | the spike's own twenty lines; the library has none |
| `ifc`, `step`, `dxf`, `dwg` | **refused**: the library has no such writer | — |

## What the library can and cannot do

Read from the source of rvt-dll at the pinned revision (**claimed** unless marked measured; none
of it could be checked against a Revit file, see below).

It can:

- open a `.rvt` from a path or from bytes, with no Revit installed, and list every element with
  category id, class tag, bounding box and owner view;
- read typed records for levels, walls, floors, ceilings, roofs, columns, family instances, MEP
  segments and systems, railings, stairs, topography, building pads, wall sweeps, slab edges,
  hosted elements and compound types with their layers;
- give any element as an object of its schema class with named, typed fields (files with object
  records; the source says Revit 2023 and later);
- triangulate elements from Revit's own saved graphics and build a viewer scene with material
  colours and element properties (type, family, level, materials);
- read views and compute schedules.

It cannot, at this revision:

- **export IFC, STEP, DXF or DWG.** `rvt-export` contains `mesh`, `props`, `rebar`, `saved`,
  `schedules` and `views` only; its crate documentation says "later IFC, STEP, DXF and DWG". The
  repository description announces these exports, the code does not have them. The head of the
  upstream main branch (`d0555264`, 24 November 2026, read through the GitHub API) adds
  `browser` and `sheets` and still has no such writer. The `cad` feature only pulls in a DXF/DWG
  library that nothing calls.
- name things: there is no table of category names or built-in parameter names. The protocol
  therefore speaks category ids (`-2000011`) and parameter ids; only project, shared and family
  parameters come with a caption.
- return computed parameters (length, area, volume): only values stored on the element exist.
- give exact solids (B-rep) for import as native objects: geometry is either the typed sketch
  and location curves or triangles.
- write Revit files.

The mapping from this neutral model to native Open BIM Studio objects is, by the library's own
README, the job of Open BIM Studio. That importer is the real work and no port removes it.

## Measured

Machine: AMD Ryzen 7 9700X, Linux 7.0 x86_64, rustc 1.87.0, 2 December 2026.

| What | Result |
|---|---|
| Clean `cargo build --release` of the spike (sources already fetched) | 9.8 s wall, 54 s CPU; no system library or toolchain install needed |
| Binary | 3.9 MB, one file, no runtime dependency beyond libc |
| Dependencies beyond rvt-dll | `serde`, `serde_json` (and, through rvt-dll, `flate2`, `earcutr`, `delaunator`) |
| rvt-dll repository | untouched: cargo builds it in its own cache from the pinned revision |
| Open BIM Studio build | untouched: nothing outside `spikes/rvt-port/` changed |
| `client.py --self-test` | passed: 14 accepted requests, 21 refusals and one malformed line, every reply under 1 ms, 0.03 s in total including server start and stop; since 3 December also `convert` on the empty container (599 bytes, 21 empty lists) and four refusals |
| Build against the upstream head `d0555264` | compiled without a change to the spike's code, 12.9 s; the self-test passes as before |
| Listening address | `127.0.0.1` only (checked with `ss -ltn`) |
| Shutdown | the `shutdown` verb ends the process with exit code 0 |

The self-test opens an **empty compound file** that the client generates (a container with a
root entry and no streams, which the reader accepts as a document with no elements). It proves
the transport, the handle life cycle, the path rules, the error replies, a second connection
sharing a handle, and that each export writes exactly the one file named.

**Not measured: anything on a real Revit file.** No `.rvt`, `.rfa` or `.rte` file exists on the
machine this ran on, the library ships no fixtures (its rules forbid committing them), and no
file was downloaded. So open time, reply sizes, memory, meshing time, and whether `levels`,
`grids`, `params`, `triangles` and `scene` return correct data through this server are all
**unverified**. The `grids` and `params` verbs decode schema fields by name in the same way
Open 3D Viewer does with the same library revision; that they work there is a claim taken from
its source, not something this spike observed.

## Verdict

**Yes for the plumbing, not yet for the feature.**

- The port works as an isolation boundary. A 560-line program wraps the library, builds in ten
  seconds without touching either build, and a client needs nothing but a socket and JSON.
  *Measured.*
- Reading Revit data through it is plausible but unproven here: it has not seen a Revit file.
  *Unverified.* The first follow-up is one run of `client.py` on a model the maintainers may
  use, recording the sizes and times it prints.
- "Export to IFC" cannot be delivered by wrapping: the library has no IFC writer. Either
  rvt-dll gains one upstream, or Open BIM Studio imports the neutral model and uses its own IFC
  export. The second is what the library's README already assumes.

### What a product version would need

1. **A DynLex client.** Nothing in this repository opens a socket today. What exists:
   - `platform/obs_platform.c` (the C shim): threads, clock, paths, directories; no sockets, no
     process start. A handful of functions there (connect to a loopback port, send a line,
     receive a line, close; Winsock start-up on Windows) is the fitting place, because the two
     platforms differ exactly where the shim already absorbs differences.
   - `automation/bim_api.dl`: the editor's own automation API is not a socket either. It
     exchanges `request` and `response` files in a folder, renamed into place, through
     `libc` calls from DynLex. A folder transport for the Revit reader would need no new
     platform code at all, at the price of polling and of state on disk.
   - `automation/mcp/open_bim_studio_http.py`: a loopback HTTP adapter in Python in front of
     that folder. Python tooling (the automation scripts) can use this spike's port today.
   - JSON reading exists in DynLex (`exchange/ifcx/bim_ifcx_read.dl`), so replies can be parsed
     with what is there.

   Recommendation: the port with a small socket addition to the platform shim for the editor,
   because the request was a port and the automation scripts get it for free; fall back to the
   folder transport only if sockets in the shim prove awkward on Windows.
2. **Geometry out of band.** JSON lines are fine for summaries and element lists, wasteful for
   meshes. Let the editor ask for an `export` to a temporary file in a binary format and read
   that, as it reads other files.
3. **Process life cycle.** The editor starts the server on demand with a port it chose and
   stops it on exit; the server should also exit when its parent is gone or after an idle time.
   The spike only stops on `shutdown`.
4. **Access control.** Any local process can connect, make the server read any file the user
   can read and write an export to any path the user can write. A product needs a secret handed
   to the server at start and required in every request, or a Unix socket / named pipe with
   user-only permissions instead of TCP.
5. **Names.** Tables of category and built-in parameter names (upstream, or in the importer),
   and unit conversion from feet at one defined place.
6. **Licence and pin.** The pinned revision declares `LicenseRef-Proprietary` and calls the
   repository private; the upstream head (`d0555264`) is public under LGPL-3.0-or-later. A
   product must pin a revision at or after the licence change, and ship the reader's notice
   with the helper binary. A separate process keeps the reader's licence apart from the
   editor's.
7. **Distribution.** A second executable per platform in the installer, built in CI from its
   own crate. The DynLex build still needs no Rust.
8. **The importer.** Mapping walls, floors, instances and types to native elements, in DynLex.
   This is where the effort is; the port only delivers the input.
