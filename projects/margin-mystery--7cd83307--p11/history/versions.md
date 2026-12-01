# Development record

## V0 — exact budget spike

Goal: find whether the comparison tree can identify every order at the binary information lower bound. Change: wrote an isolated pair-test model before the game. Check: `python3 history/v0.py` reproduces [the frozen result](v0-result.json), including source digest. Four folios need at most five questions (8 orders at depth four, 16 at five); five need seven (8 at depth six, 112 at seven). One fewer worst-case interview fails in each mode. The spike had no player input, testimony or replay.

## V1 — commissioned cases and playable desk

Goal: make the proof system available to a player through encounters and a recoverable case record. Change: three original commissions, three witness predicates, adaptive guaranteed hints, uncertainty count, atomic saves, deterministic replay and a minimum-cardinality evidence certificate. Code identifiers are frozen in [v1.sha256](v1.sha256). Check: six [regression suites](../evidence/v1-tests.txt) including all 144 mode/order combinations. The full five-folio tree reaches 112 leaves at seven interviews and eight at six. Independently played `plum`, stopped and resumed a saved ledger, filed ADBC, read back a one-world certificate using entries 1, 2 and 3. Re-runnable moves and transcript are included. Remaining issue: a wrong yet compatible reading currently gets a counterexample without an explanatory separating question.
