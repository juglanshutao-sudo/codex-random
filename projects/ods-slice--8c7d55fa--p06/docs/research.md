# ODS Sheet Slicer · P06

## Workflow and evidence

A data migration reviewer needs to reconcile a small part of a supplied Calc workbook with an export. An A1-addressed, typed record of the source window lets them tell whether an unexpected null came from a skipped cell, a blank, a merge, or an unavailable formula cache. This is a proposed workflow. Evidence for its cost comes from Docling issue 4659. The reporter measured 96.9 seconds for a small converted ODS workbook and described exported styled columns extending a three-row sheet to row 1,048,576. The issue is closed. The grid shape is useful for a fixture independent of Docling's current implementation. [Docling issue 4659](https://github.com/docling-project/docling/issues/4659)

## References inspected

1. **OASIS OpenDocument 1.3 Part 3.** Sections 9.1.3–9.1.5, 19.389 and 19.679–19.682 define rows, cells, covered cells, typed value attributes, repetition and span dimensions. Covered cells occupy a coordinate and can retain their own content. Use this to distinguish a cell's physical representation from its value, keep span dimensions on the origin, and count every covered cell exactly once. [ODF schema](https://docs.oasis-open.org/office/OpenDocument/v1.3/os/part3-schema/OpenDocument-v1.3-os-part3-schema.html)
2. **pandas ODFReader.** get_sheet_data queues trailing empties, treats covered cells specially, and expands cell repetitions when building a tabular result. Useful comparative baseline for avoiding work on trailing empties. An address-preserving audit also needs the interiors of both empty and populated runs that intersect the requested coordinates. [Reader source](https://github.com/pandas-dev/pandas/blob/main/pandas/io/excel/_odfreader.py)
3. **pandas read_excel.** The published API exposes inclusive column selection, row limits, type inference and configurable missing-value conversion. These are deliberately flexible for DataFrame ingestion. In this proposed audit, the source lexical numeric value, specified empty string and literal “NA” must survive without inference. [API reference](https://pandas.pydata.org/docs/reference/api/pandas.read_excel.html)
4. **stream-read-ods.** The project exposes a sequence of sheets, rows and values over a stream, with resource limits and typed exceptions. Its interface is a useful model for separating file IO from logical grid traversal. The proposed CLI takes a sheet name and a bounded A1 rectangle and returns provenance for each address. [Project documentation](https://github.com/oeklo/stream-read-ods)

## Technical design and acceptance

* Intersect row and column runs with the requested window before emitting coordinates. Arithmetic skip is essential for nonempty runs too. Check a window at the far end of 1,048,576 identical rows and 16,384 identical columns. Assert exact output values, coordinates and count in a time-bounded subprocess.
* Separate stored kind, type/value, formula expression, cache availability, display text and merged coverage. Test zero, false, explicitly empty typed string, implicit missing address, present blank, uncached formula, numeric cached formula and covered cell with stored content. Preserve lexical numbers and date/time strings. Detect a merge whose origin is above/left of the requested window.
* Use actual ZIP-packaged local fixtures, two named sheets, nested row grouping, at least one fixture with a far-right repeated nonempty cell run. Check deterministic JSON, exact sheet selection, invalid/reversed windows, unknown sheet and malformed XML. Confirm source hash remains stable after success and failure.
* Limitations: no formula recalculation, rendered style reproduction or external links. A cached result can be stale. Restrict output rectangle size and state behavior for nested tables and other unsupported features.

## Rejected candidate

EPUB Spine Walk was already in the registry. W3C EPUB 3.3 sections 4.2, 5 and 7, EPUBCheck's message catalog, DAISY's Reading Order guidance and Crosspoint Reader issue 383 support that workflow, but the original proposal would repeat the registered combination of manifest links, spine entries and TOC locators.
