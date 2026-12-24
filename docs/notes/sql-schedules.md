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
The engine may still traverse the model, so request one table when known.

The engine accepts one source and an optional ID-based inner join,
projection, WHERE, GROUP BY,
HAVING, ORDER BY, LIMIT and DISTINCT. It supports COUNT, SUM, AVG, MIN and
MAX, arithmetic, comparisons, LIKE, IN, BETWEEN, NULL checks and the scalar
functions listed at the top of its source. Errors return a message and a
character position. ORDER BY accepts a source expression, an output alias or
an output ordinal; an alias takes precedence over a source column with the
same name. Aliases are not available to WHERE.

This is a restricted dialect. All numbers use floating-point arithmetic,
including division. A plain column in an aggregate group reads the first
row. A single `JOIN` or `INNER JOIN` accepts equality between qualified ID
columns of two different tables. One operand must be the primary `id`.
The adapter indexes the right table and compares complete decimal IDs as
text. Duplicate matches retain source order. Null keys yield no matches.
Ambiguous columns require qualification. Table aliases, outer joins and
chained joins are outside this subset.

## Validation

`views/schedules/tests/schedule_query_engine.dl` exercises 27 queries,
including invalid input, and CSV quoting. Its expected output includes the
result tables and positioned error messages. Fifteen successful query
results were also compared with SQLite on the same five-wall input, using
floating-point division for the integer-literal division example. This
checks those examples, not general SQL compatibility or model integration.

The recursive expression parser has an early error return so the pinned
compiler can infer its integer return type before descending. Without it,
the Linux compilation exhausted a bounded memory allocation before emitting
a diagnostic. The fixture also keeps an invalid query in a local variable
before taking its address.

`automation/tests/api_schedule.dl` exercises the editor adapter with
live geometry, group membership, typed properties, joins, invalid input
and checks on model identity and history.

Remaining work for #129 includes persistent query definitions, an editor
with column hints and inline errors, and placement on sheets.
