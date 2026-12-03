# Development evidence

## V0 · Choose the merge model

Goal: determine whether a generic JSON merge with one treatment of empty arrays could reconstruct the standard's example releases. Inspected 1.1 reference inputs and independent expected outputs, pinned the 1.1.5 schema, and processed the three smallest discriminating reference cases. Run `python tools/probe.py`. Replacing all arrays lost an award. Ignoring all empty arrays retained an obsolete additional identifier. An input containing only an empty child object produced no planning block. [Raw probe](v0-probe.txt)

V0 left time ordering, release identity, complete conformance against compiled fixtures, and an editor-readable change ledger for V1.

## V1 · Reconstruct and attribute

Implemented offline package ingestion, OCID selection, exact offset/fraction ordering and an inclusive cutoff. Recursive schema-directed writes produce stable typed object-array paths; repeated release IDs and competing writes at the same instant receive explicit diagnostics. Field history exports CSV or JSON Lines. The official five-package example produces two award objects and the price trail 1000 → 2000, with the latter value attributable to the February 5 notice.

Ran the README test commands on Python 3.12.14. All 17 upstream compiled fixtures and the complete five-release tutorial oracle matched. All four example exports reproduced byte for byte. CSV and JSON Lines were reopened, and source references resolved back into the original packages. Nine test methods cover these cases plus timezone offsets, fractional instants, null subtree removal/restoration, anonymous items, decimal precision, duplicate IDs, package reversal and conflicting writes. [Raw results](v1-results.txt)

A separate authored synthetic package contains two price changes at the same instant expressed in different offsets. This command exits 2 and prints both release IDs plus the exact disputed path. Adding `--ties id` explicitly permits the alternative and reports how the tie was resolved.

```sh
python rewind.py snapshot examples/conflict/simultaneous.json --ocid ocds-example-tie
python rewind.py history examples/conflict/simultaneous.json --ocid ocds-example-tie --ties id --path /tender/value/amount
```

[Captured conflict and override](conflict.txt)

Scope remaining at V1: core-only release packages, in-memory replay, historical state at publication times. The examples establish interoperability on the pinned fixtures and documented tutorial. They do not constitute an audit of every publisher's data. Independent review is pending.

## V2 · Product review P06-1

Reproduced the reviewer's modification of the first official tender package. In V1, both snapshot and history returned exit 0 and included a null element in the array of submission methods. Changed the type checker used **inside whole-list values** to inspect the declared type of each member and nested field. Field-level null still deletes a merged field. Nullable nested fields inside a replaced list retain a literal null.

The original failure now exits 2 with the exact element path in both commands. An online schema service is unnecessary. Two CLI regression tests cover the original trigger, legal field deletion, nullable former_value, and nonnullable changes/property. All 17 upstream compiled fixtures and all V1 examples still match. [Original independent finding](../reviews/product.md) · [Pre-fix observations](v2-before.txt) · [Post-fix results](v2-results.txt)

## V3 · Compare publication-time states

Users can now select two inclusive cutoffs plus an optional field path. Snapshot, history and diff share a single release replay routine. Diff loads one immutable set of input documents, captures the start state, and preserves typed array identities and release chronology across the interval. Item removals, additions, changed fields, order-only changes and temporarily restored values are explicit. Rows cite baseline contributions and interval release IDs. Reports are available as JSON or reader-facing Markdown.

The official Zambia guidance case supplies two input packages and a separately published compiled release. Its award value changes from 13,363.23 to 13,452.00 ZMW. Two keyed items enter the award. Six fields of another item are removed; its ID survives. A new amendment record supplies the tenth changed row. A verifier reads the generated report, resolves every row against the original first release and the official compiled release, and follows each cited source pointer into the original package. Both report formats reproduce byte for byte.

The test suite additionally uses unsorted notices from two processes sharing a release ID, a retracted array rebuilt with a surviving, removed and new ID, a restored value, an order-only change, equal cutoffs in different zones, an empty baseline and reversed bounds. Reproduction: run all commands in the README validation section. [Raw V3 results](v3-results.txt) · [Generated report](../examples/output/zambia-diff.md)

Comparison reports are bounded by the known packages and the pinned core schema. Markdown shows package positions. JSON retains the publisher's URI and diagnostics. Memory use includes eligible releases, the baseline and effective changes. The two report examples and fixture suite establish tested cases; schema validation outside replay semantics and extensions remain outside the supported profile.
