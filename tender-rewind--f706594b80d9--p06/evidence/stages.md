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
