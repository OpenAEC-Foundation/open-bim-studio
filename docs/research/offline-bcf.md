# Offline coordination feedback

Decision for [#164](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/164) — **defer the product feature**. Keep the structural-plan milestone first. Before a pilot, obtain a partner's exported topic and accepted response, agree how to retain the source model and revision for each import, and demonstrate a georeferenced viewpoint against a known control point. A wall survived this experiment. Its parent project identifier changed.

## Reproduce the trace

Run the headless test and the standard-library script from the repository root with a configured Studio test environment.

```sh
./build.sh test bcf_identity
python3 ifc/tests/trace_bcf.py build
```

[The DynLex test](../../ifc/tests/bcf_identity.dl) writes a synthetic IFC4 file, the editable walls' native IDs and coordinates, and a fresh IFC export. [The Python fixture](../../ifc/tests/trace_bcf.py) creates and reads only its own `review.bcf`. The test writes to the working directory's `build` folder. With a staged test runner, pass that folder instead.

| Demonstrated | Result |
|---|---|
| Source | `review.ifc`, project `0aaaaaaaaaaaaaaaaaaaaa`, one local coordinate frame, millimetres |
| Feedback | Topic `c098ea0f-3199-4eff-ba61-25e5fd66a460`, Open, one comment linked to one orthographic viewpoint |
| Selected wall | IFC #37, `0ddddddddddddddddddddd`, became editable wall 3 in this run. Re-export retained its GlobalId. The native number is session-specific. |
| Missing component | `1zzzzzzzzzzzzzzzzzzzzz` resolved to zero walls and stayed unresolved. |
| Project | Re-export produced `014SRIKo2KkG0000000001`. Record source provenance separately. |
| Coordinates | The wall axis runs from (1, 2) to (6, 2) m after import. A camera at (3.5, −3, 1.4) m facing +Y with +Z up reaches its midpoint in plan after 5 m. Height 4 m and aspect 1.6 give a 6.4 m width. |

The version, extensions, markup and viewpoint XML passed the [buildingSMART 3.0 schemas](https://github.com/buildingSMART/BCF-XML/tree/release_3_0/Schemas) locally. This checks file structure and coordinate arithmetic. Studio has no topic UI in this experiment. Camera activation, partner round trips, linked models, map transforms and Undo behavior remain untested.

## Proposed pilot contract

Choose [BCF-XML 3.0](https://github.com/buildingSMART/BCF-XML/blob/release_3_0/Documentation/README.md) for a partner able to round-trip it. It carries an explicit aspect ratio and project extensions. [2.1](https://github.com/buildingSMART/BCF-XML/blob/release_2_1/Documentation/README.md) can convey the same core issue and selection but uses a different markup structure and lacks that camera ratio. Report 2.1 as unsupported until a partner fixture establishes the conversion rules.

- Match source project and revision first. Resolve each IfcGuid uniquely in that import. Label missing, duplicate and stale matches. Block activation on a wrong project or unconfirmed revision. Never guess from a name or local number.
- Preserve topic, comment and viewpoint GUIDs, authors, timestamps, status, selection and unknown content. Write a new archive with one newly identified, dated reply. Only change status on explicit request to an allowed value. Refuse a rewrite that would lose data.
- Support orthographic vertical span in metres and perspective vertical field of view in degrees, with aspect, eye, direction and up. Convert IFC coordinates to metres once. Apply the agreed source-to-model transform to points, rotate and normalize vectors. Disable activation when the frame is unknown. Reject invalid or degenerate cameras.
- Require no clipping, visibility overrides, colouring or snapshots for the first slice. Preserve these and warn about approximate views. Keep selection and camera temporary, restore on exit and check geometry, settings, dirty flag and Undo depth before and after viewing. Reject corrupt XML, external entities, unsafe archive paths and oversized packages before activation.

## Integration and acceptance

A native adapter keeps packaging simple but needs maintained ZIP, XML and both schema and preservation tests in Studio. Prefer a prototype in a separate process following [ADR-0017](../architecture/decisions/0017-scripting-bridge-is-a-separate-process.md), using batched JSON-RPC on standard streams. [IfcOpenShell BCF](https://docs.ifcopenshell.org/bcf.html) supports both XML versions. Its [package metadata](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bcf/pyproject.toml) on v0.9.0 declares LGPL-3.0-or-later. The [v0.8.0 metadata](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.8.0/src/bcf/pyproject.toml) lists GPLv3 instead. Review the exact version, transitive licences and distribution obligations before bundling. This investigation adds no runtime dependency.

Coordinate source IDs with the IFC owner, payload validation and reply writing with exchange, protocol with automation and temporary camera state with viewer/editor. Estimate 5–8 developer days for a single-model prototype after provenance is available. Partner testing and georeferencing effort are unknown. Require the partner to reopen the new reply with all original topics intact. Test both cameras, the missing and ambiguous cases, a wrong revision, invalid files, and unchanged model and Undo state.
