# Opening IFCX directly in the editor

Design proposal for [#161](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/161).
The current reader still generates BIM-SLICE text in memory. A saved IFCX
project contains nodes and attributes. An IFCX document that has only
contributions from other tools may lack a model Studio can edit.

## Reader boundaries

1. Keep file size limits, gzip and file access in the existing transport
   code. Keep the existing JSON and CBOR decoders. Both already provide a
   value tree. No format version or schema change is needed for this work.
2. In [the IFCX reader](../../exchange/ifcx/bim_ifcx_read.dl), introduce
   `the bim file result of ifcx`. Read the Studio project attributes and
   their legacy aliases into a candidate model. Collect units and view
   rules for the existing `bim file result record`. Check required fields,
   defaults and types at this boundary. Resolve forward references after
   collecting records. Preserve the opened IFCX bytes separately for
   [lossless saving](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/181).
3. Share `the bim reference fault of` and final type naming with the
   [legacy parser](../../exchange/ifcx/bim_file.dl). Both readers must
   validate ID ranges, uniqueness, references, connection membership and
   dimension features. Keep the current checks for section and elevation
   points, element heights and wall centres when reconciling
   [the earlier proposal](https://github.com/OpenAEC-Foundation/open-bim-studio/pull/166).
   Move the required feature identifiers to a model-accessible layer before
   extracting validation. The model must stay independent of the scene
   unit and the codecs. Submit that model API separately under the
   [module ownership rules](../OWNERS.md).
4. In [the editor](../../ui/editor/bim_editor.dl), split candidate
   installation from text parsing. Check for a level and wall, window
   and door types before replacing the document. Install the candidate,
   settings, history and source snapshot only after success. Keep the
   current project active if the incoming document has no editable model.

## Acceptance

- Compare model identities, parameters, units and view settings using
  `file`, `ifcx_native`, `ifcx_binary` and `view_dimension_strings`.
- `ifcx_validation` requires the same missing wall type to fail through
  all three readers while the document, revision, settings and path stay
  intact. Add duplicate IDs, missing fields and broken dimension references
  to the parity checks when introducing the shared validator.
- `ifcx_contributions` checks an unknown node, a foreign attribute and an
  exact decimal on the edited wall. `ifcx_lossless` covers an old schema
  and a concurrent conflict. Keep unsupported documents intact.
- Trace IFCX and IFCXB opening to verify neither calls the text generator
  nor the legacy parser. The regression tests alone cannot prove this.
  Removing the JSON text step from binary writing is a separate change.
