# The Revit reader: where it is, how to get it, and the first real file

Open BIM Studio opens a `.rvt` file by running a separate program, the Revit
reader, and importing the JSON document it writes
([`revit-convert-contract.md`](revit-convert-contract.md)). This note says
where that program is today, where it should go, and what has to be checked
the first time a real Revit file is opened. The decision behind it is in
[`docs/research/revit-files-open-and-change.md`](../research/revit-files-open-and-change.md).

## How to get the reader today

The reader is not part of the application's build and is not in the
installer. Until it has a home of its own (below) it is the spike
[`spikes/rvt-port/`](../../spikes/rvt-port/README.md):

```sh
cd spikes/rvt-port
cargo build --release          # needs Rust 1.87 or later; fetches rvt-dll at the pinned revision
cp target/release/rvt-port <the folder of open-bim-studio's executable>/
```

The application looks for `rvt-port` (`rvt-port.exe` on Windows) beside its
own executable first, then on the `PATH`
(`the bim revit reader found`, `exchange/ifcx/bim_revit_reader.dl`). When it
finds neither, File > Open on a `.rvt` file leaves the model as it is and
says so in the status line, naming this note.

## Where the reader should live

**Proposed: a repository of its own**, `OpenAEC-Foundation/rvt-reader` (or a
`rvt-convert` binary in the rvt-dll workspace beside its `rvt-cli`), not this
repository.

- The maintainer's constraint is that the Rust build files stay intact: the
  application's build is DynLex and C and gains no Cargo step, and rvt-dll's
  workspace is not copied here.
- `CLAUDE.md`: a spike never becomes product code by staying where it is.
- The reader's licence (rvt-dll is LGPL-3.0-or-later since `d0555264`)
  stays apart from the application's (MPL-2.0) when the two are separate
  programs with a file between them.
- The contract is the only coupling. It is versioned, and the importer
  refuses a version it does not know, so the two can be released apart.

What moves there: `src/convert.rs` and the parts of `src/main.rs` it uses
(`typed`, `grids`, `params`). The port (`--port`) may move with it for the
automation side or stay a spike; the application does not use it.

What that repository then needs, none of which exists yet:

1. A release per platform (Linux x86-64, Windows x86-64) built in CI, with
   rvt-dll's `NOTICE.md` and licence beside the binary.
2. The installer of Open BIM Studio taking that binary as an optional part,
   placed beside the application.
3. A test set of its own Revit files (rvt-dll's rules forbid committing
   third-party files), so that the reader is tested on real input there.

Until then the code stays in the spike, marked as such.

## What is verified and what is not

Verified here, without any Revit file:

- The reader's `convert` mode on a compound file without streams: it writes
  a valid, empty version 1 document; its refusals exit with one line
  (`spikes/rvt-port/client.py --self-test`).
- The importer against hand-written documents that follow the contract and
  the library's record definitions (`exchange/ifcx/tests/`): every element
  kind, the unit conversion, the report, the refusals.
- The application's path from a `.rvt` name to a native model through a
  stand-in reader (a script that writes a fixture): `revit_open`, and a run
  of the built application through File > Open and through the command
  line. Not on Windows: the command line there is written and not run.

**Not verified: anything on a real Revit file.** No `.rvt` exists on the
machines this was built on, and none may be downloaded without the
maintainer's word. In particular nobody has yet seen:

- whether the reader's document for a real file is what the contract and the
  fixtures say (member names follow the library's source, read, not run);
- whether a wall's stored location line is its centreline, and on which side
  its exterior lies;
- whether a door's insertion point projects onto its host wall where Revit
  shows it, and how close the bounding box is to the door's real size;
- whether floors' curves arrive loop by loop and in order;
- whether the scene's meshes, turned back from view metres to feet, land on
  the typed elements;
- how large the document is for a real project, and how long the reader, the
  JSON parser and the model's reader take on it.

## Checklist for the first real file

Use a model the maintainers may use. Keep the file and everything derived
from it out of this repository.

1. `rvt-port --version`, then
   `time rvt-port convert model.rvt /tmp/model.json`. Note the time, the
   peak memory and the size of the JSON. A crash or an error line is the
   first finding.
2. Look at the document: `python3 -m json.tool /tmp/model.json | head -100`.
   Are `levels` named and at the right elevations (feet)? Does `walls[0]`
   have `p0`, `p1`, `type`, `base_level` as the contract says? Does a floor
   have `curves` with `p0` and `p1`? Does `elements[0]` have `bbox`, `props`
   and a `mesh`? Write down every member that differs from
   `revit-convert-contract.md`: that is a contract bug or a reader bug.
3. Open the `.rvt` with File > Open. Note the status line and read the
   report it names (`open-bim-studio-rvt-<process-id>-report.txt` in the temporary
   folder): counts per kind, native, mesh and left out, with reasons.
4. In plan on the lowest level, compare with a plan from Revit (a PDF or a
   screenshot): do the walls stand where Revit draws them, at the right
   thickness, joined at the corners? An offset of half a wall's thickness
   means the location line is not the centreline (see above).
5. Doors and windows: on the right wall, at the right place along it, about
   the right size? Compare three by measuring.
6. In 3D: do the meshes (furniture, stairs kept as meshes, roofs) sit on the
   native walls and floors, at the right height and scale? A model that is
   3.28 times too large or small is a unit fault; one lying on its side is
   an axis fault.
7. Floors and roofs: right outline, right level, top at the right height?
   Any floor reported as "not a simple outline"?
8. Select a wall and a mesh: are the Revit id, type and parameters in the
   properties (set "Revit")?
9. Change something (move a wall, change a type's layer), save as `.ifcxb`,
   open it again: the same model? The `.rvt` file's size and date unchanged?
10. Export IFC and open it in a viewer: the same building?

Each "no" goes into an issue with the report, not into a fix by guesswork.
