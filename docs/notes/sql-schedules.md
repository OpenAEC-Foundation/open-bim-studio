# SQL schedule engine

Issue [#129](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/129)
is **not complete**. `views/schedules/bim_query.dl` implements a SELECT engine
over columns and cells supplied by its caller. The
[automation command](../../automation/README.md) runs read-only queries
against the live editor and returns CSV with a row count. The adapter in
`automation/bim_schedule_query.dl` supplies the model tables.

The CLI, MCP and versioned HTTP service expose `schedule.schema` for
column hints. Its optional `table` parameter accepts a name from the
shared command catalogue. The adapter issues `SELECT * FROM ... LIMIT 0`
for each requested table and reads only the native CSV header. A response
with data rows or malformed or duplicate column names fails the request.
For `LIMIT 0` the adapter defines the columns without reading model rows.
The engine still checks expressions, column references and join keys.

The engine accepts one source and an optional ID-based inner join,
projection, WHERE, GROUP BY, HAVING, ORDER BY, LIMIT and DISTINCT.
It supports COUNT, SUM, AVG, MIN and MAX, arithmetic, comparisons,
LIKE, IN, BETWEEN, NULL checks and the scalar functions listed at the
top of its source. ORDER BY accepts a source
expression, an output alias or an output ordinal. An alias takes precedence
over a source column with the same name. WHERE uses the original columns.

Error positions start at 1 and count Unicode code points, as do
`LENGTH` and the single-character wildcard `_` in `LIKE`. Case folding
uses ASCII. The parser rejects aggregates inside WHERE, GROUP BY or
another aggregate, even when the source has no rows. Use HAVING to
filter groups by a total.

SQL comparisons with a missing value yield NULL. For example, a wall
without a fire rating matches neither a rating range nor its negation.
Use `IS NULL` to include unrecorded ratings explicitly.

This is a restricted dialect. All numbers use floating-point arithmetic,
including division. A plain column in an aggregate group reads the first
row. A single `JOIN` or `INNER JOIN` accepts equality between qualified ID
columns of two different tables. One operand must be the primary `id`.
The adapter indexes the right table and compares complete decimal IDs as
text. Duplicate matches retain source order. Null keys yield no matches.
Table aliases, outer joins and chained joins are outside this subset.

## Element data

The six element tables expose `ifc_class`, `level_id` and `level` directly.
Walls, slabs, columns, beams and openings also carry the type name. This
leaves the join available for a property set. For example, the following
query counts doors with an explicit fire rating per storey.

```sql
SELECT openings.level, properties.value AS rating, COUNT(*) AS doors FROM openings JOIN properties ON openings.id = properties.element_id WHERE openings.ifc_class = 'IfcDoor' AND properties.set_name = 'Pset_DoorCommon' AND properties.name = 'FireRating' GROUP BY openings.level, properties.value
```

Doors and windows inherit the storey of their wall or curtain wall. A
missing host leaves both storey fields NULL. Untyped slabs have NULL
`type` and `type_id`. An unassigned column or beam material is NULL.
Wall thickness is the sum of the layer thicknesses. Profile widths,
profile depths and frame thicknesses are in metres. A slab's `area`
and `net_area` describe the plate before and after deducting holes.
Storey-wide area drawings use separate boundaries and rules.

Use qualified names in joins, such as `walls.ifc_class` and
`levels.ifc_class`. When a newly added field shares a name with an
existing field, the bare name keeps its original meaning. For example,
`ifc_class` in a join of `walls` with `types` still means
`types.ifc_class`. When both tables gained the name or both already had
it, qualification is required.

## Validation

`views/schedules/tests/schedule_query_engine.dl` exercises projection,
filtering, grouped totals, Unicode text, invalid input and CSV quoting.
Its expected output includes result tables and error positions.
Fifteen successful query
results were also compared with SQLite on the same five-wall input, using
floating-point division for the integer-literal division example. This
comparison covers only those examples.

The recursive expression parser has an early error return so the pinned
compiler can infer its integer return type before descending. Without it,
the Linux compilation exhausted a bounded memory allocation before emitting
a diagnostic. The fixture also keeps an invalid query in a local variable
before taking its address.

`automation/tests/api_schedule.dl` exercises the editor adapter with
live geometry, group membership, typed properties, joins and invalid
input. It checks model identity and history after the queries.
`automation/mcp/test_model_session.py` compares the schema hints with
the native CSV headers and verifies that the queries preserve undo.

Remaining work for #129 includes persistent query definitions, an editor
with column hints and inline errors, and placement on sheets.
