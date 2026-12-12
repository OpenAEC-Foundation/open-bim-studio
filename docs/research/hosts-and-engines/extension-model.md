# Extension model for a compiled DynLex application

**Decision question:** How does Open BIM Studio, a compiled DynLex program with no scripting
runtime inside it, take third-party extensions that add ribbon buttons, commands and content,
without giving a third party the power to crash the application, corrupt a model half way
through an edit, or break on every release?

**Status:** draft
**Author:** the maintainers, with an AI assistant
**Last updated:** 2026-12-05

---

## Summary

Extensions run as **separate processes that speak the automation API**, declared by a
`manifest.json` that names their commands and their ribbon space; **declarative content**
(types, components, title blocks, drawing rules, catalogues) is the second kind, as data in the
same manifest folder, and is not built yet. Dynamic libraries and an embedded interpreter are
rejected for third parties: both put foreign code in the application's process, and DynLex has
no stable record layout to offer them. The fact that drives the verdict: the application already
has the API, the undo grouping and the ribbon records, so the out-of-process route costs a
manifest reader and a process supervisor, where every in-process route costs a new public ABI.

## What it is

Four ways a compiled application can be extended were compared:

- **(a) Out-of-process extensions.** The application starts the extension's program when its
  ribbon button is pressed; the program drives the application through the automation API
  (`automation/README.md`, the request/response folder today) and exits. A manifest declares
  name, version, the API version it was written against, its commands and where their buttons
  stand.
- **(b) Declarative extensions.** A manifest plus data only: type libraries, components, title
  blocks, drawing rules, profile catalogues, translations. No code runs.
- **(c) Dynamic libraries with a C ABI.** The application loads a shared library and calls
  entry points in it; the library calls back into exported application functions. The compile
  units already cross such a seam (ADR-0008).
- **(d) An embedded scripting language.** An interpreter (Lua, Python, a WebAssembly runtime,
  or DynLex itself through a JIT) linked into the application, with bindings to the model.

The four are not exclusive. The question is which carries third-party *code*, and in which
order they are built.

## Evaluation

Criteria: what a fault in the extension can do to the application and the model (safety), what
breaks when the application or the extension is upgraded (versioning), what extension authors
need to know and install, fit with what exists in this tree, fit with the sister applications,
and effort to a first working version.

### What other BIM and 3D applications do

| Application | Model | Evidence type | Source |
|---|---|---|---|
| Revit | .NET assemblies loaded into the Revit process, registered by an `.addin` XML manifest in an `Addins/<year>` folder; entry points `IExternalCommand` and `IExternalApplication`; the application adds its ribbon panels at start-up; every model change runs inside a `Transaction`, one undo step; calls from outside the API context go through `ExternalEvent`. The API follows the yearly release and add-ins are rebuilt for it. | claimed | [Add-in Registration](https://help.autodesk.com/view/RVT/2025/ENU/?guid=Revit_API_Revit_API_Developers_Guide_Introduction_Add_In_Integration_Add_in_Registration_html), [External Events](https://help.autodesk.com/view/RVT/2025/ENU/?guid=Revit_API_Revit_API_Developers_Guide_Introduction_Getting_Started_Using_the_Autodesk_Revit_API_External_Events_html) |
| Blender | Python modules run in the embedded interpreter, in process, with the whole `bpy` API and no sandbox; since 4.2 packaged as *extensions* with a `blender_manifest.toml` (id, version, maintainer, minimum Blender version, declared permissions); an add-on does nothing until it is enabled in the Preferences; scripts inside a `.blend` file do not run unless the user allows it. | claimed | [Extensions: getting started](https://docs.blender.org/manual/en/latest/advanced/extensions/getting_started.html), [Add-ons preferences](https://docs.blender.org/manual/en/latest/editors/preferences/addons.html), [Scripting and security](https://docs.blender.org/manual/en/latest/advanced/scripting/security.html) |
| FreeCAD | Workbenches and macros in Python (or C++), in process; the Addon Manager installs them into the user's `Mod` folder; a `package.xml` declares name, version, maintainer and content. | claimed | [Addon Manager](https://wiki.freecad.org/Std_AddonMgr), [Package Metadata](https://wiki.freecad.org/Package_Metadata), [Macros](https://wiki.freecad.org/Macros) |
| Rhino, Grasshopper | `.rhp` plug-ins (.NET through RhinoCommon, or C++), in process; distributed as Yak packages with a `manifest.yml` through the Package Manager; the move of Rhino 8 to .NET Core changed which plug-ins load. Rhino.Inside turns the relation round and loads Rhino into another application's process. | claimed | [The anatomy of a package](https://developer.rhino3d.com/guides/yak/the-anatomy-of-a-package/), [Moving to .NET Core](https://developer.rhino3d.com/guides/rhinocommon/moving-to-dotnet-core/), [Rhino.Inside.Revit](https://github.com/mcneel/rhino.inside-revit) |
| Inkscape | An `.inx` XML descriptor per extension plus a script the application runs **as a child process** per command: the document goes in, the changed document comes back. | claimed | [Inkscape extensions: authors' documentation](https://inkscape.gitlab.io/extensions/documentation/authors/index.html) |
| Visual Studio Code | Extensions declared by a manifest (`package.json` with `contributes`, activation events and the engine version) and run in a separate *extension host* process, so that an extension cannot stall the window. | claimed | [Extension Host](https://code.visualstudio.com/api/advanced-topics/extension-host), [Extension Manifest](https://code.visualstudio.com/api/references/extension-manifest) |
| Language servers, MCP servers | A separate process per tool, a JSON-RPC protocol, a protocol version agreed at start. | claimed | [Language Server Protocol](https://microsoft.github.io/language-server-protocol/), [MCP lifecycle](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle) |

**Inferred from that table.** The four BIM and CAD applications all load foreign code in
process, because each *is* a managed or interpreted runtime already (.NET, Python): the
extension language is the application's own. All four pay for it the same way: an add-in fault
is an application crash, and a runtime change (Revit to .NET 8, Rhino to .NET Core) breaks the
installed base at once. The applications that are *not* a runtime for their extension language
(Inkscape for Python, an editor for a language server) start a process. Open BIM Studio is in
the second group: nothing a third party writes in is the language the application runs.

Every one of them, in process or not, has the same four parts round the code: a **manifest**
with an identity and a host version, a **per-user folder** the application scans, an explicit
**enable** step, and a **transaction** that makes one command one undo step. Those are taken
over whatever carries the code.

### The Blueprint and the sister applications

The OpenAEC Blueprint defines no extension system for the standard application: its empty
Extensions placeholder was removed and extensions are listed as not yet taken over
(**claimed**: [`NOTES.md`](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint/blob/main/NOTES.md),
[`docs/instellingen.md`](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint/blob/main/docs/instellingen.md)).
What it records is how the sister applications do it
(**claimed**, read on 2026-12-03):

- An extension is a folder or archive with a **`manifest.json`** beside its code (Open Planner
  Studio; catalogue keys `id`, `name`, `version`, `author`, `description`, `category`,
  `minAppVersion`:
  [`harmonization/references/open-planner-studio-extensions/README.md`](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint/blob/main/harmonization/references/open-planner-studio-extensions/README.md)).
  The native sister declares `api_version` in its manifest
  ([`harmonization/references/OpenCADStudio/plugins/README.md`](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint/blob/main/harmonization/references/OpenCADStudio/plugins/README.md)).
- Ribbon space: an extension gets **its own tabs** and may add **buttons to a group of a host
  tab**; a contribution names `tab`, `group`, `label`, `size` (`large` or `small`), `icon` and
  `tooltip`, and tabs carry a numeric `order`
  ([`design/2d-extension-ribbon.js`](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint/blob/main/design/2d-extension-ribbon.js):
  the AEC extension's own tabs "AEC" and "Pile Plan", and two buttons in the host's IFC tab).
  There is no shared tab that all extensions' tools are swept into.
- Managing: an "Extensions" entry (Dutch "Extensies") with install, reload and uninstall
  ([`design/assessment.md`](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint/blob/main/design/assessment.md));
  the icon id `extensions.manage` and a puzzle piece as the Extensions icon
  ([`assets/icons/extensions.svg`](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint/blob/main/assets/icons/extensions.svg)).
- Security: only one statement, from the native sister: installing a plug-in runs its code at
  the user's own risk.

The sister applications run extension code in process (JavaScript in a web view, a native
library in the Rust application). That part cannot be taken over: this application is neither.
The concept and the names can: `manifest.json`, `id`, `name`, `version`, `author`,
`description`, `apiVersion`, ribbon contributions by `tab`, `group`, `label`, `size`, `icon`
and `tooltip`, own tabs beside buttons in host tabs, and an Extensions manager with enable,
disable and reload.

### The four options against the criteria

| Criterion | (a) process + API | (b) declarative | (c) C-ABI library | (d) embedded interpreter | Evidence type |
|---|---|---|---|---|---|
| A fault in the extension | the process dies; the application reports it and rolls the open edit group back | bad data is refused when read | a crash, or silent memory damage, in the application's process | an interpreter error is caught; a fault in a native module of the interpreter is a crash | inferred; (a) measured below |
| A hanging extension | killed after a timeout | cannot hang | hangs the window: the frame loop is one thread | hangs the window unless every binding checks a budget | inferred; (a) measured below |
| What an extension can reach | what the API offers, plus whatever the user's account can do on the computer | nothing | everything in the process | everything bound, plus the interpreter's own library (files, network) unless removed | inferred |
| Versioning | one text protocol with a version (`open-bim-studio-api 1`); verbs are added, not changed | a schema per kind of content | every exported function and every record layout is frozen; DynLex records have no promised layout and the seam is generated per build (`tools/unit_seam.py`) | the binding surface is frozen, and the interpreter's version becomes the application's | inferred from ADR-0008 and the units specification |
| Author's language | any that can write a file | none | C, or anything with a C ABI; compiled per platform | the one embedded | inferred |
| Speed per call | one request per window frame through the folder transport: milliseconds each | not applicable | nanoseconds | microseconds | inferred; (a) measured below |
| Fit with this tree | uses the API, the MCP adapter's transport, the ribbon records and the document's undo stack as they are | needs readers per kind; the `.bim` library import exists for types | no dynamic loading anywhere; the application is linked statically from unit archives | no interpreter in the tree; the JIT of `spikes/dynlex-jit` is an experiment | measured (reading the tree) |
| Effort to a first cut | a manifest reader, a process supervisor, a manager window, two API verbs | a reader and a merge rule per kind of content | an exported C API designed and kept; a loader per platform | an interpreter vendored, bound and sandboxed | inferred |

**On (c).** ADR-0008's seams carry scalars and pointers between units compiled *from the same
tree by the same compiler in one build*. That is a build-time seam, not an interface: the
generated facades change whenever a pattern does. Promising it to third parties would freeze
the internal structure the units specification is still moving. C itself has a stable calling
convention per platform; the layouts behind the pointers are what is missing. A native
extension would also have to be built per platform by its author, which is the experience the
native sister application documents (its manifest carries the compiler version).

**On (d).** ADR-0017 already decided that other languages reach the application through a
separate process and not through an embedded interpreter. An interpreter remains the right
answer for one thing this note does not cover: *recipes* that must run inside an evaluation
(a parametric component computing its own geometry many times a second). ADR-0017 gives that
to DynLex itself; if a JIT comes (`spikes/dynlex-jit`), sentences starting with `>` on the
command line are where it plugs in (`automation/README.md`). That is scripting inside the
model, not the extension system.

**On (a), its real costs.** It is slow per call, so the API has to offer verbs at the size of a
user's intention (tag this element, set this property) and a way to group them
into one undo step, and bulk reads (`elements` returns the model in one answer). An extension
cannot draw its own panel in the window: it gets buttons, the status line, and whatever the
API can show. And it is not a sandbox: the process runs with the user's rights.

**On (b).** Most of what offices want to share is content, not code: their types, title block,
drawing rules, catalogue. Content cannot crash, hang or exfiltrate, and it can be allowed from
places code never should be (a project folder, a shared drive). It belongs in the same
manifest and the same manager, so that "an extension" is one thing to the user.

## Measurements

The first cut of (a) was built on this branch and measured on it.

- **Hardware:** the development computer of `docs/notes/build-times.md`; software Vulkan
  (lavapipe) on a private Xvfb display.
- **Versions:** this branch on `a4a478c1`; Python 3 for the example extension.
- **Benchmark model:** the built-in example (`--example`) with columns added; no model from
  `reference/` was used, so nothing here says anything about large models.
- **Method:** the tests `extensions_manifest`, `extensions_run` and `api_group`
  (`automation/tests/`), and the example extension run from its ribbon button in the
  development build.

| Test | Result |
|---|---|
| A stand-in extension (a shell script) draws two walls in an edit group and commits (`extensions_run`) | both walls in the model, the undo stack one step deeper, its message on the status line |
| The same exits with code 3 with a group open (`extensions_run`) | reported with the code and its last printed line; the wall of the open group is gone, the undo stack as before, the editor answers |
| The same never exits, timeout 1 s (`extensions_run`) | stopped, reported as "no end after 1 s", its wall gone |
| A manifest naming a program that is not there (`extensions_run`) | reported, nothing else happens |
| Thirty walls in one group on an undo stack 95 deep (`api_group`) | one Undo takes all thirty back |
| The example in the window: six columns tagged from the ribbon button | six tags, undo steps 7 to 8, one Undo removes all six; status line "Tagged 6 of 6 columns" |
| An extension that raises an error after drawing a wall, in the window | walls 11 to 11, undo steps unchanged, status line names the error |
| An extension that sleeps, timeout 3 s, in the window | the window answered `ping` meanwhile; stopped after 3.7 s, its wall gone |

Not measured: Windows (the process calls in `platform/obs_platform.c` are written for it and
not run), throughput on a large model, and the cost of many requests per second on a real GPU.

## Strengths

- A crash or a hang in an extension is an error message, not a lost session.
- One protocol for extensions, the MCP server and tests: an extension is developed by running
  its script against an application started with `--api`.
- The manifest and the manager do not depend on the transport. When ADR-0017's JSON-RPC over
  standard input and output replaces the folder, the manifest's `apiVersion` rises and the
  client library changes; extensions that use the client library do not.

## Weaknesses

- One request per frame: an extension that touches ten thousand elements one at a time is
  slow. The API needs batch verbs (ADR-0017 says so already).
- No user interface of its own beyond buttons and the status line. Panels need either
  declarative forms in the manifest or a second window owned by the extension's process.
- A process has the user's rights. The manifest can state what an extension intends, but
  nothing enforces it on Linux or Windows without an operating-system sandbox.

## Risks

- **The API becomes a public interface by accident.** Today's verbs follow the window (key
  codes, button labels). Extensions written against `key 2030` break when a code moves.
  Issue #130 (a documented, versioned interface) becomes urgent once extensions exist.
- **Two clients at once.** An extension and an MCP client share one editor: one selection, one
  undo stack. The first cut refuses a second edit group while one is open and gives each
  extension run a folder of its own; it does not arbitrate selection.
- **A false sense of safety.** "It cannot crash the application" is true; "it cannot harm the
  user" is not. The manager and the documentation have to say so in plain words.

## Verdict

**Recommend (a) for code and (b) for content, in one manifest; reject (c) and (d) for third
parties.** Build (a) first, small and end to end: a per-user extensions folder, `manifest.json`,
explicit enabling, own ribbon tabs and buttons in host tabs, a process per command with a
timeout, edit groups that are one undo step and are rolled back when the extension fails, and
never anything started from a model file. Then (b), one kind of content at a time, starting
with type libraries because the reader exists.

This needs an ADR, because it fixes a public file format and a security stance:
[ADR-0018](../../architecture/decisions/0018-extensions-are-processes-declared-by-a-manifest.md),
proposed. It builds on ADR-0017 and contradicts none of it: ADR-0017 chose the separate process
and names JSON-RPC over standard input and output as the protocol; the folder transport is what
exists today, and the extension contract (manifest, environment variables, client library) is
written so that the transport can change under it.

Evidence still missing, each a named experiment:

1. **Windows.** Run `extensions_run` and the example on Windows; the process supervisor there
   is unrun code.
2. **Throughput.** Tag 10,000 columns on a model from `reference/` and record requests per
   second; decide from that number whether batch verbs or the JSON-RPC pipe come first.
3. **Sandbox.** Start the extension process under `bwrap` (Linux) and an AppContainer or job
   object (Windows) with only its own folder and the API folder writable, and see what real
   extensions need beyond that.

## Sources

- [Revit API Developer's Guide: Add-in Registration](https://help.autodesk.com/view/RVT/2025/ENU/?guid=Revit_API_Revit_API_Developers_Guide_Introduction_Add_In_Integration_Add_in_Registration_html)
- [Revit API Developer's Guide: External Events](https://help.autodesk.com/view/RVT/2025/ENU/?guid=Revit_API_Revit_API_Developers_Guide_Introduction_Getting_Started_Using_the_Autodesk_Revit_API_External_Events_html)
- [Blender manual: Extensions, getting started](https://docs.blender.org/manual/en/latest/advanced/extensions/getting_started.html)
- [Blender manual: Add-ons preferences](https://docs.blender.org/manual/en/latest/editors/preferences/addons.html)
- [Blender manual: Scripting and security](https://docs.blender.org/manual/en/latest/advanced/scripting/security.html)
- [FreeCAD wiki: Addon Manager](https://wiki.freecad.org/Std_AddonMgr)
- [FreeCAD wiki: Package Metadata](https://wiki.freecad.org/Package_Metadata)
- [FreeCAD wiki: Macros](https://wiki.freecad.org/Macros)
- [Rhino developer guides: The anatomy of a package](https://developer.rhino3d.com/guides/yak/the-anatomy-of-a-package/)
- [Rhino developer guides: Moving to .NET Core](https://developer.rhino3d.com/guides/rhinocommon/moving-to-dotnet-core/)
- [Rhino.Inside.Revit](https://github.com/mcneel/rhino.inside-revit)
- [Inkscape extensions: authors' documentation](https://inkscape.gitlab.io/extensions/documentation/authors/index.html)
- [Visual Studio Code: Extension Host](https://code.visualstudio.com/api/advanced-topics/extension-host)
- [Visual Studio Code: Extension Manifest](https://code.visualstudio.com/api/references/extension-manifest)
- [Language Server Protocol](https://microsoft.github.io/language-server-protocol/)
- [Model Context Protocol: lifecycle](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle)
- [JSON-RPC 2.0 specification](https://www.jsonrpc.org/specification)
- [The Rust Reference: application binary interface](https://doc.rust-lang.org/reference/abi.html)
- [Lua 5.4 reference manual](https://www.lua.org/manual/5.4/manual.html) (an interpreter designed to be embedded, for option (d))
- [OpenAEC Blueprint](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint), the files linked above
- In this repository: `automation/README.md`, `docs/architecture/decisions/0008-compile-units-with-c-abi-seams.md`,
  `docs/architecture/decisions/0017-scripting-bridge-is-a-separate-process.md`,
  `docs/superpowers/specs/2026-11-30-ui-compile-units-design.md`

The external pages were checked to load on 2026-12-05; what the table says of them is the
documentation's own statement (**claimed**), not something run here.
