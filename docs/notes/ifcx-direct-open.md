# Opening IFCX directly in the editor

[Issue #161](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/161)
separates model construction from file decoding. The editor, library loader
and IFC export command now use `the bim file result of ifcx`. An IFCX file
can contain contributions from many tools. Editing a project requires
Studio project records. The document inspector can read other IFCX nodes.

## Reader boundaries

1. File access and decompression remain at the storage boundary. The JSON
   and CBOR decoders supply the same value tree.
2. [The IFCX reader](../../exchange/ifcx/bim_ifcx_read.dl) maps the current
   Studio attributes and their legacy aliases into ordered records. Each
   field stays separate. Numbers keep their original spelling until their
   integer or real validation. IDs are sorted as signed 64-bit integers.
   Layers, component parts and constraints follow their owning record.
   Existing V1 payloads and property strings already contain packed values
   on disk. The reader decodes these fields without writing a native file.
3. [The shared constructor](../../exchange/ifcx/bim_file.dl),
   `the bim candidate from`, checks each record, resolves relationships,
   checks ID ranges, uniqueness, connections and dimension features, and
   applies type naming. It returns a `bim file result record` with the
   candidate model, units and view rules. The legacy reader splits text
   at its own boundary and calls this same constructor. The compatibility
   text export is only for callers that explicitly request text.
4. [The editor](../../ui/editor/bim_editor.dl) checks for a level and wall,
   window and door types before replacing the document. Only successful
   installation replaces history and the save destination. For text IFCX,
   the original bytes and the editable projection stay separate for
   [lossless saving](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/181).

The constructor is shared inside the files unit. Changing the public model
API requires separate coordination under the [module rules](../OWNERS.md).
Writing binary files still goes through JSON text. A direct CBOR writer is
a follow-up and does not change the read contract.

## Regression checks

- `ifcx_direct` covers adjacent IDs beyond exact binary64 precision, reversed
  input order, spaces in names, duplicate IDs and missing fields. A minimal
  model loads without the editor catalogue.
- `ifcx_native`, `ifcx_binary`, `view_dimension_strings` and
  `connection_gallery_binary` check model content, settings and references.
- `ifcx_validation` checks the same missing wall type in all three formats.
  An invalid project leaves the active document, revision, view settings
  and path intact.
- `ifcx_contributions` checks a foreign node, attribute and precise decimal
  on the edited wall. `ifcx_lossless` covers schema migration and conflicts.
- `tools/tests/test_ifcx_boundaries.py` checks that the reader paths use
  shared construction and records for every Studio attribute the writer emits.
