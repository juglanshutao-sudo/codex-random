# Final independent acceptance — P07

Reviewer: batch coordinator (independent of implementation). Frozen revision a5d62a72bf4282acccb141add07ec9118be26af1. Tested a clean git archive of the project in a temporary directory.

- `python -B -m unittest discover -s tests -q` passed 11 tests. The V1 ferry calls, trace and frames remained reproducible.
- Replayed a two-column CSV with duplicate time_ms labels. The command returned 2, identified the invalid column, and emitted no trace on stdout. This closes the input ambiguity reported by the V1 reviewer.
- `python -B evidence/v3/compare.py` checked 15 instants. The shared fade baseline missed 13 blue levels. The discrete color duration and delay matched all 15. At 5000 ms the emitted value was 120 against the baseline's 240.

Accept the offline rehearsal compiler. The evidence measures programmed cue semantics and excludes live fixture or console interoperability.
