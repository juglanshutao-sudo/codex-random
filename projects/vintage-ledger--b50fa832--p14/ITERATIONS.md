# Iteration log

## V0 · Can a late patch and a later complete file coexist?

Hypothesis: replaying immutable releases sorted by their declared vintage should handle keys introduced by a patch that arrives after a later full release. Hand targets for the synthetic receipts series were 219.35 (February), 118.35 (March) and 206.10 (April). The stall exists in March and has disappeared by April.

Changed: implemented a small in-memory Decimal replay of April, February, March in that import order. Ran `python3 evidence/spike.py`. All three totals and the implicit removal matched; raw stdout is in `evidence/v0.txt`. A one-time set of deletion markers frozen when April was imported would miss a stall learned afterward. Residual: spike had no durable provenance, conflict handling, or observable distinction between omission and an explicit delete.

## V1 · Can a second analyst verify the report offline?

Changed: introduced immutable SQLite source editions with atomic guarded replacement and sequence pinning, fixed-point integer arithmetic, explicit observation states, physical provenance and a self-contained replayable export. Added the 32-cell genuine ROUTPUT excerpt, a workbook verifier and an original receipts walkthrough.

Observed: all six import permutations matched the three hand totals. Four row contributions exactly explain April's +87.75. Eight unit tests passed, including simultaneous retries, >28-digit arithmetic, a stale replacement, failed imports leaving no editions, and a rehashed manipulated artifact detected by replay. The four Fed vintages gave a +294.7 revision to the level for 2024 Q1. Independently rebuilding both ZIPs reproduced all derived files. Commands and raw output are in `evidence/v1-tests.txt`, `evidence/v1-demo.txt` and `evidence/source-cells.txt`; instructions are in README.

Residual: a report compares endpoints, includes historical source files outside the selected window, and cannot independently establish the identity of its sender. Single-unit SUM and release-grain constraints are explicit.
