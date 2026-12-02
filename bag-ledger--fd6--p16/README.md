# Bag Ledger

Explain where duplicate query results come from. A typed JSON workbook holds input tables and named relational expressions. Bag Ledger reports a multiplicity for each output tuple, counts intermediate rows and can trace one tuple back to its contributing source groups.

## Try it

From this directory with Python 3.10+ and its standard library:

```sh
python3 bagledger.py examples/transit.json --list
python3 bagledger.py examples/transit.json -q zone_load --why '["North"]'
python3 bagledger.py examples/pickups.json -q outstanding --why '["Alder","produce"]'
python3 bagledger.py examples/transit.json -q shared --json --groups
```

At Oak, two copies of a paid A1 boarding match three identical zone tags, contributing six rows. A B7 boarding matches the same tags, contributing three more. Projecting onto the zone merges both groups. The resulting nine North rows reveal the duplicate lookup entries before someone interprets nine as the number of boardings. [Full transcript](evidence/zone-load.txt)

The crate reconciliation example illustrates a different composition error. Alder is missing three produce crates and has one extra dry crate. Subtracting after dropping the crate type hides one missing produce crate. Run `-q premature_projection --why '["Alder"]'` on the same workbook to see the two-copy result. [Typed reconciliation](evidence/outstanding.txt) · [Early projection](evidence/premature-projection.txt)

## Compare two query results

To check a rewrite against a reference on the same data, give the candidate with `-q` and the reference with `--against`. Both queries must produce identical ordered column names and types.

```sh
python3 bagledger.py examples/pickups.json -q premature_projection --against correct_by_depot
```

This example exits 1 and identifies the sole differing tuple, `["Alder"]`. The candidate finds two outstanding crates and the reference finds three. Both explanations are printed together. A matching result exits 0. Invalid input exits 2. Equality applies to the supplied workbook. Assessing algebraic equivalence over every possible input would require a different method. [Comparison transcript](evidence/query-comparison.txt)

The comparison reports all extra and missing copies, with signed delta computed as candidate minus reference. It shows the first ten differing tuples in typed lexicographic order. Choose a positive display bound with `--difference-limit N`. Both sides explain the first displayed difference by default. Use `--why '[...]'` to inspect any chosen tuple, including one that agrees. Each side has its own `--why-limit` budget. Use `--groups` for both complete plans, `--json` for a structured diff, or `--check` to validate both schemas without running either query.

## Write a workbook

```json
{
  "tables": {
    "requests": {"schema": [["item", "text"], ["kg", "int"]],
                 "rows": [["pear", 5], ["pear", 8], ["pear", 5]]}
  },
  "queries": {
    "items": {"op": "project", "columns": ["item"],
              "input": {"op": "scan", "table": "requests"}}
  }
}
```

Save as `demo.json` and run `python3 bagledger.py demo.json --why '["pear"]'`. The output tuple has multiplicity three. Use `-` as the filename to read a workbook from stdin. A workbook with multiple queries needs `--query NAME`. Use `--check` for a query's typed output schema and `--json` for machine-readable output. Input failures report the relevant query or table path on stderr and return exit code 2.

Each table declares an ordered list of unique column names and types. Supply either expanded `rows` or compressed `groups` such as `[{"row":["pear",5],"count":2}]`. Counts must be positive integers. Integers, case-sensitive Unicode text and booleans are distinct types. Null, floats and implicit conversions are unsupported. Table names, base column names and aliases use ASCII identifiers beginning with a letter or underscore. Bags have no order. Display sorts lexicographically by the typed values in schema order. Empty schemas are allowed, including a nonempty bag of empty tuples.

| Operator and fields | Result and multiplicity |
| --- | --- |
| `scan` · `table`, optional `as` | Read declared counts. Supplying `"as":"b"` qualifies all column names as `b.column`. |
| `filter` · `input`, `where` | Use `{"left":{"col":"kg"},"cmp":">=","right":{"lit":5}}`. Either operand can reference a column or literal. Equal types required. Integers and text support `=`, `!=`, `<`, `<=`, `>`, `>=`. Booleans support equality and inequality. |
| `project` · `input`, `columns` | Retain columns in the given order. An entry like `["b.stop","origin"]` renames a column. Sum counts when projected rows coincide. An empty list projects onto the empty tuple. |
| `join` · `left`, `right`, `on` | Inner equijoin. Supply one or more pairs of left/right columns, e.g. `[["b.stop","t.stop"]]`. All pairs must match. Concatenate both schemas in order and multiply counts. Use scan aliases or projections to resolve overlapping names. |
| `union_all`, `intersect_all`, `except_all` · `left`, `right` | Require exactly matching ordered names and types. Respectively add counts, take their minimum, or compute max(left − right, 0). Omit zero-count groups. |
| `distinct` · `input` | Set every positive count to one. |

## Inspect a plan

Every node reports its typed schema, total count of row copies and count of distinct groups. `--groups` exposes the tuples and multiplicities at every node. Actual logical counts are exact and are computed after schema checking, including when inputs are empty.

`--why` takes a tuple in output schema order. It can also ask about an absent tuple such as `--why '["West"]'`. A projection enumerates the existing input groups which project to the target. An empty contributor list therefore says only that no existing input group projects there. A binary set operation examines that tuple on both sides. A join splits the complete output tuple, checks the keys and shows both factors. Explanations default to a global budget of 64 visited nodes, adjustable with `--why-limit N`. A truncation marker identifies omitted branches. Exact counts are independent of this display budget.

The evaluator stores groups for each plan node, builds a hash index over the right join input, and never expands a count into physical rows. Every distinct output combination still needs memory. Sorting and enumerating groups for explanations can be expensive. Input integer tokens are subject to the active interpreter's decimal parsing limit. Computed counts can exceed that limit and export as exact decimal integers in both text and JSON. A consuming JSON library may need arbitrary-precision numeric parsing for extremely large tokens. Inputs, plan and results reside in memory. There is a depth limit of 64 edges. There is no query optimizer, SQL parser, concurrent storage or general Boolean expression language.

## Reproduce the checks

```sh
python3 -B probe.py
python3 -B -m unittest -v
python3 -B compare.py --seeds 256 > /tmp/bag-comparison.tsv
diff evidence/differential.tsv /tmp/bag-comparison.tsv
```

The comparison executes SQLite SELECTs at each node of composed projection, filter, equijoin, union and distinct expressions. An expanded-list oracle physically consumes one matching row at a time for intersection and difference, also checking their descendants and enclosing union and projection. The corpus varies input sizes, duplicates, conditions, composite keys, projection order and final operator within two fixed plan shapes. Python's unbounded integers, empty schemas and large compressed counts have dedicated engine tests. [Raw seed results](evidence/differential.tsv) · [Tests](test_ledger.py) · [Final test run](evidence/final-tests.txt) · [Iteration record](ITERATIONS.md)

## Design and provenance

A learner investigating duplicate-preserving operations needs a way to see intermediate duplicates and trace unexpected output counts. This use case is inferred from common relational teaching and plan-inspection tasks. No learner study has been performed.

- RelaX documents typed schema checking and relational teaching exercises. Its documented deduplication differs from this project's explicit bag semantics. RelaX offers interactive query entry and wider operator coverage. [RelaX help](https://relax.mad.uom.gr/help.htm)
- DuckDB describes ALL variants of union, intersection and difference. Bag Ledger makes their per-tuple arithmetic visible, with a smaller type system and stricter alignment of column names. [DuckDB set operations](https://duckdb.org/docs/current/sql/query_syntax/setops)
- PostgreSQL shows how to read execution-plan nodes and actual row counts. Bag Ledger reports the cardinalities of logical operators without cost or physical planning estimates. [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html)

All source, synthetic workbooks and generated transcripts in this directory were authored for Bag Ledger. The transit and crate data represent illustrative situations. Python, SQLite and their documentation retain their respective licenses. The project uses Python, SQLite, a command shell and seeded differential testing. [MIT license](LICENSE) · [Project charter](DESIGN.md)
