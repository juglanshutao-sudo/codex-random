# 标本附表对账 · DwC Link

A local relationship audit for biodiversity publishers preparing a Darwin Core Archive. Follow a core identifier to the actual rows that claim it, then give the data steward a reproducible worklist with source file, physical line spans, declared field terms and candidate parents.

Requires Python 3.10+ and the standard library. Run from this directory. The small estuary exercise contains deliberate issues.

```sh
python dwc_link.py audit examples/estuary -o audit.json
python dwc_link.py trace audit.json E07
python dwc_link.py review audit.json -o review.json
# Edit decision and note in review.json, keeping the evidence columns intact.
python dwc_link.py handoff audit.json review.json -o handoff.json
python dwc_link.py audit examples/plazi-draposa.zip --check -o draposa.json
python -m unittest discover -s tests -v
```

In the exercise, E07 appears in two core rows and one extension row. The trace identifies both candidate parents. Each finding can remain open or receive a documented `investigate` or `accept` decision. The handoff binds the worklist to hashes of the descriptor and declared data files. Fix the source and rerun the audit to establish new findings. An accepted issue remains visible. Exit codes are 0 for successful execution, 1 for completed `audit --check` with issues and 2 for input or output errors.

## Supported records

Read an unpacked directory or ZIP with one local meta.xml, one core and zero or more extensions. Locations resolve relative to the descriptor. UTF-8 with optional BOM, UTF-16 with declared encoding, Latin-1 and other Python text codecs are supported. Each table has its own separator, quote, physical header-line count and positional fields. LF, CRLF and CR are read using universal line recognition. Exact case-sensitive keys preserve whitespace and leading zeros. Rows retain all mapped values, with field defaults for missing values; undeclared columns remain in the original archive. A core without extensions may omit its id. A missing or ambiguous association remains open for review.

The report contains all mapped data in memory. Use local, moderate-sized archives. The audit covers star-schema relationships and short records. Taxonomic judgments, EML validity, extension vocabulary validation and publication are outside its scope. Local-only data paths avoid external lookups. A repeated field URI in the same table or a nonstandard row separator is rejected.

## Evidence and sources

See [design and source notes](docs/design.md), [iteration evidence](docs/iterations.md) and the [V0 fixture oracle](evidence/probe.py).

## Finding a spelling mismatch

In the estuary archive, the raw extension identifier `e01 ` contains a trailing space. Its exact join is an orphan. The trace and issue handoff also show the nearby core spelling `E01` with its source row. Inspect the notebook before changing the data. Hints use Unicode case folding, canonical composition and trimmed outer whitespace. They preserve all candidate spellings in case of collisions. [Example trace](evidence/spelling-trace.json) · [Saved issue handoff](evidence/estuary-handoff.json)

Choose an output outside the unpacked archive for repeated runs. Existing files inside that archive are protected, including EML and other ancillary members. To check the seeded 20,000-row example run `python -B evidence/check_hints.py`.
