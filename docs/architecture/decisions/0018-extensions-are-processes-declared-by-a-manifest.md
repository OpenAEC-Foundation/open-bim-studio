# ADR-0018 — Extensions are separate processes declared by a manifest

**Status:** proposed
**Date:** 2026-12-05
**Deciders:** the maintainer

## Context

The maintainer asked for an extension system. The application is a compiled DynLex program
without a scripting runtime; it has an automation API, a ribbon built from button records and
an undo stack of model snapshots. [ADR-0017](0017-scripting-bridge-is-a-separate-process.md)
already keeps other languages outside the application's process. The research note
[`extension-model.md`](../../research/hosts-and-engines/extension-model.md) compared four ways
of taking third-party extensions.

## Decision

- An extension is a folder with a **`manifest.json`** in the user's extensions folder
  (`~/.config/open-bim-studio/extensions/<id>/` on Linux, `%APPDATA%\Open BIM Studio\extensions\<id>\`
  on Windows). The manifest states `id`, `name`, `version`, `author`, `description`,
  `apiVersion`, the program to run and the commands with their ribbon place.
- Extension **code runs as a separate process**, started per command, and reaches the
  application only through the automation API. The application supervises it: a timeout, and
  an open edit group rolled back when the process fails.
- Extension **content** (types, components, title blocks, drawing rules, catalogues) is data in
  the same folder, read by the application; no code runs for it.
- An extension does nothing until the user **enables** it in the Extensions manager. Nothing in
  a model file can name, enable or start an extension.
- The application loads no third-party dynamic libraries and embeds no interpreter for
  extensions.

## Options considered

### Out-of-process over the automation API (chosen for code)
A fault is an error message; any language; one protocol for extensions, the MCP server and
tests. Slow per call, no user interface of its own beyond buttons and the status line, and the
process has the user's rights.

### Declarative extensions (chosen for content)
Cannot crash, hang or leak. Covers what offices share most. Needs a reader per kind of content.

### Dynamic libraries with a C ABI
Fast and able to draw in the window. Lost because the seams of ADR-0008 are generated per build
and carry no promised record layout, a fault is the application's fault, and authors would
build per platform.

### An embedded scripting language
Convenient for authors of that one language. Lost for extensions on the grounds of ADR-0017;
stays open for recipes evaluated inside the model, which is a different question.

## Evidence

| Claim | Where shown | Evidence type |
|---|---|---|
| Applications that are not a runtime for their extension language start a process per command | `docs/research/hosts-and-engines/extension-model.md` § What other BIM and 3D applications do | claimed |
| The sister applications declare extensions by `manifest.json` with own ribbon tabs and buttons in host tabs | `docs/research/hosts-and-engines/extension-model.md` § The Blueprint and the sister applications | claimed |
| A failing or hanging extension leaves the application running and the model as it was | `automation/tests/extensions_run.dl` | measured |
| An extension's edits are one undo step | `automation/tests/api_group.dl` | measured |
| It works on Windows | | |
| The API is fast enough for bulk edits on a large model | | |

The two empty cells are why this stays proposed: the experiments are named in the note's
verdict.

## Consequences

**What this makes easier:** extensions in any language; isolation; developing an extension by
running it against `--api`.

**What this makes harder:** extensions with their own panels; bulk work without batch verbs.

**What this commits us to:** the manifest format and the environment variables an extension is
started with as a public interface; a versioned automation API (issue #130); saying plainly
that an extension is a program the user chose to trust.

**What we would have to change to reverse it:** a new ADR; installed extensions would be
rewritten against whatever replaces the API.

## Sources

- [`docs/research/hosts-and-engines/extension-model.md`](../../research/hosts-and-engines/extension-model.md) and the sources it cites
- [ADR-0008](0008-compile-units-with-c-abi-seams.md), [ADR-0017](0017-scripting-bridge-is-a-separate-process.md)
