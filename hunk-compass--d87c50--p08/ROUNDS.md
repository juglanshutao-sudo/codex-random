# Iteration record

## V0 · Exact full-context location

The executable spike returns every contiguous occurrence of the complete old-side line sequence in the original source. The test cases cover a shift of two, overlapping repeated context, changed context and an empty anchor. All four passed. Run `python3 -B -m unittest -v test_locator`. The captured run is in [evidence/v0.txt](evidence/v0.txt).

## V1 · Complete two-hunk maintenance workflow

Added strict single-file unified parsing, declared-range validation, whole-plan ordering and overlap checks, byte-exact reconstruction, JSON diagnostics with SHA-256 attribution, and atomic publication to a fresh path. The fixture has both drift between hunks and an insertion in the first change. The CLI reports full-source matches at 4 and 13 with offsets +2 and +3. Its output matches the separately authored expected file. A mismatch confined to the final hunk blocks both edits. Existing files, symlink aliases, ambiguous repeats, CRLF and unterminated data are exercised through the CLI. The suite passed 15 tests in the V1 run. Independent review is pending at this stage.

Sources, fixtures and commands are listed in [README.md](README.md). The recorded dry run, reconstruction, baseline and test run are in [evidence](evidence/).

## V2 · GNU blank context and ambiguity inspection

The independent peer's P08-P1 found that GNU diff 3.10 can encode an unchanged empty line as bare LF with `--suppress-blank-empty`. On V1, GNU patch's zero-fuzz dry run succeeded and Compass returned exit 2 on patch line 5. The parser now treats that one record as an empty context line while reading a counted body. The generated four-line fixture reconstructs byte-for-byte. Removing the blank from the source produces exit 1 with no output, and an extra blank following the hunk remains a format error. [Original peer review](../_lab/batches/20261201-d87c50/reviews/P08_peer.md) · [GNU fixture](fixtures/gnu-blank.patch) · [Reconstruction](evidence/gnu-blank-plan.json)

The batch lead's V1 review found that candidate numbers alone make repeated choices difficult to inspect. The ambiguity report now includes the first six spans with numbered excerpts from immediately before and after each span. The complete candidate list remains available. Tests check both file boundaries, truncation at 80 Unicode characters, and 11 candidates with five omitted previews. The V2 suite passed 18 tests. Independent release checks are tracked via [REVIEW.md](REVIEW.md). [Original lead review](../_lab/batches/20261201-d87c50/reviews/P08_root.md) · [Example ambiguity report](evidence/ambiguity.json) · [V2 tests](evidence/v2-tests.txt)

## V3 · Search with long repeated context

V1 checked each potential start by slicing and comparing up to the entire anchor. The lead flagged this repeated work. V3 builds a Knuth–Morris–Pratt prefix table and scans each source once per hunk, retaining the longest matching suffix after each mismatch or match. For an anchor of M lines in a source of N lines, search uses O(N + M) line comparisons and O(M) working storage plus the matches. Equality of two lines still depends on their byte lengths.

The deterministic benchmark doubles both source and anchor length at each step. Every source line except the last shares the same content; a distinct final line closes the only match. It runs the unchanged V1 matcher and production V3 matcher on identical inputs, times five ordinary byte-string runs and separately counts equality calls using distinct wrapper objects. Both match lists must equal the known final location.

| Source / anchor lines | One matching start | V1 / V3 line equalities | V1 / V3 median ms |
| --- | ---: | ---: | ---: |
| 4,096 / 128 | 3,969 | 512,001 / 12,537 | 1.319 / 0.358 |
| 8,192 / 256 | 7,937 | 2,039,809 / 25,081 | 4.643 / 0.661 |
| 16,384 / 512 | 15,873 | 8,142,849 / 50,169 | 16.940 / 1.755 |

A separate differential test enumerates 16,065 pairs of binary-alphabet sources and anchors (source lengths 0–7, anchor lengths 0–5), including overlapping matches, against V1. At V3 all 20 tests pass. The timing table measures this repeated-prefix workload on Python 3.12.14 and excludes parsing, JSON serialization and disk I/O. Run `python3 -B bench_locator.py` for full samples and comparison counts. [Benchmark source](bench_locator.py) · [Raw benchmark](evidence/v3-search.json) · [V3 tests](evidence/v3-tests.txt)
