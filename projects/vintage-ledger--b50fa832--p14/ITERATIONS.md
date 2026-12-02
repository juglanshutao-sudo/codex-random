# Iteration log

## V0 · Can a late patch and a later complete file coexist?

Hypothesis: replaying immutable releases sorted by their declared vintage should handle keys introduced by a patch that arrives after a later full release. Hand targets for the synthetic receipts series were 219.35 (February), 118.35 (March) and 206.10 (April). The stall exists in March and has disappeared by April.

Changed: implemented a small in-memory Decimal replay of April, February, March in that import order. Ran `python3 evidence/spike.py`. All three totals and the implicit removal matched; raw stdout is in `evidence/v0.txt`. A one-time set of deletion markers frozen when April was imported would miss a stall learned afterward. Residual: spike had no durable provenance, conflict handling, or observable distinction between omission and an explicit delete.

## V1 · Can a second analyst verify the report offline?

Changed: introduced immutable SQLite source editions with atomic guarded replacement and sequence pinning, fixed-point integer arithmetic, explicit observation states, physical provenance and a self-contained replayable export. Added the 32-cell genuine ROUTPUT excerpt, a workbook verifier and an original receipts walkthrough.

Observed: all six import permutations matched the three hand totals. Four row contributions exactly explain April's +87.75. Eight unit tests passed, including simultaneous retries, >28-digit arithmetic, a stale replacement, failed imports leaving no editions, and a rehashed manipulated artifact detected by replay. The four Fed vintages gave a +294.7 revision to the level for 2024 Q1. Independently rebuilding both ZIPs reproduced all derived files. Commands and raw output are in `evidence/v1-tests.txt`, `evidence/v1-demo.txt` and `evidence/source-cells.txt`; instructions are in README.

Residual: a report compares endpoints, includes historical source files outside the selected window, and cannot independently establish the identity of its sender. Single-unit SUM and release-grain constraints are explicit.

## V2 · Preserve independent recovery cases and validate the edition chain

The V1 acceptance review exercised reverse-ordered releases, a failed replacement, a null removed by omission and a rehashed source edit. Recreated its three source vintages and the corrected edition in `test_revisions.py`. The regression asserts both pinned differences (−8.13 and 0.00), physical source line on failure, unchanged ledger length, stale-head rejection, idempotent retry and rejection of a rehashed one-cent edit.

Two new probes exposed gaps. A truncated quoted CSV record beginning on line 3 surfaced only “unexpected end of data”. The archive verifier accepted JSON `true` in place of revision 1 and `1.0` as a supersession pointer. CSV syntax errors now retain their starting physical line, and revision fields require integer types. All 11 tests at this stage passed. Reproduce with `python3 -m unittest -v test_ledger test_revisions`. Raw output is in `evidence/v2-tests.txt`.

## V3 · Distinguish published revisions from local corrections

Added a replayable `trace` command for one observation at a publication cutoff and a local revision pin. One table reconstructs successive published states under the selected local knowledge. Another follows the fixed cutoff after every import, including superseded editions, late backfills and out-of-cutoff imports. Explicit and implicit withdrawals use the snapshot transition rules. Repeated values retain provenance changes. Every numeric revision carries the statistic's original unit.

Rechecked 32 cells against the pinned Philadelphia Fed workbook. The early 2024 Q1 level rose 294.7 billion real dollars between the Q3 and Q4 vintages. A separate original local-transcription exercise with those cells yielded an 18.0 local correction and preserved the earlier mistaken value in the revision-4 trace. The full run and both CSVs are in `evidence/v3-workbook-audit.txt`. The revision-5 archive is `evidence/philly-trace.zip`. Replay with `python3 vintage.py verify evidence/philly-trace.zip`. Recreate both bundles with `python3 examples/philly/correction.py ./new-run --workbook /path/to/ROUTPUTQvQd.xlsx`.

The 14-test suite compares both axes to independent as-of snapshot queries at all nine pins of an eight-edition sequence. It checks canceled revisions, restatements, a corrected real-file example through the CLI, and rehashed edits to either history or an intermediate source that leave the final observation intact. Run `python3 -m unittest -v`; raw output is in `evidence/v3-tests.txt`. This audit follows one observation per query. The historical local axis can replay the active vintage chain repeatedly for out-of-order imports. The bundle is unsigned and includes all the input history through its pin.
