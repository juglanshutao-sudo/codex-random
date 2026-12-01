# Iteration record

## V0 · Exact full-context location

The executable spike returns every contiguous occurrence of the complete old-side line sequence in the original source. The test cases cover a shift of two, overlapping repeated context, changed context and an empty anchor. All four passed. Run `python3 -B -m unittest -v test_locator`. The captured run is in [evidence/v0.txt](evidence/v0.txt).

## V1 · Complete two-hunk maintenance workflow

Added strict single-file unified parsing, declared-range validation, whole-plan ordering and overlap checks, byte-exact reconstruction, JSON diagnostics with SHA-256 attribution, and atomic publication to a fresh path. The fixture has both drift between hunks and an insertion in the first change. The CLI reports full-source matches at 4 and 13 with offsets +2 and +3. Its output matches the separately authored expected file. A mismatch confined to the final hunk blocks both edits. Existing files, symlink aliases, ambiguous repeats, CRLF and unterminated data are exercised through the CLI. The suite passed 15 tests in the V1 run. Independent review is pending at this stage.

Sources, fixtures and commands are listed in [README.md](README.md). The recorded dry run, reconstruction, baseline and test run are in [evidence](evidence/).
