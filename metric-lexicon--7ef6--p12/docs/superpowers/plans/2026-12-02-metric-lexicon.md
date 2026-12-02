# Metric Lexicon implementation plan

**Goal.** Return a complete, inspectable word neighborhood under Unicode grapheme Levenshtein distance.

**Architecture.** The offline Node CLI parses strict UTF-8 TSV and can write flat, validated snapshots. The engine uses NFC alias aggregation, a stable traversal, an exact BK-tree search, and a witness for each displayed match. The snapshot persists canonical entries in insertion order. Loading validates the entries and reconstructs edges from the active metric.

**Contract.** P12 Lexeme Radius design in the accepted registry. Decisions delegated to the owner include flags, snapshot schema and input format.

- [x] Pre-register V0 pruning falsifiers, then record their results.
- [x] Create CLI and library tests for validation, canonical equivalence, both inclusive edges, tie-safe limits, traversal order and snapshot integrity.
- [x] Build `metric-lexicon.mjs` for parsing, grapheme distance, BK insert/query, ranking and deterministic scripts.
- [x] Build `lexicon.mjs` for direct querying, snapshot build, repeat queries and UTF-8 errors.
- [x] Exercise real CLI subprocesses and compare every fixture search to a separately implemented full-matrix exhaustive scan.
- [x] Document versions, provenance, use, measured behavior, limits and a clean-room demo.
