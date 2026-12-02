# P13 · Trace Lantern · Independent product review

Task 20261201-55f5acddbf-P13. Reviewer /root/systemsqa, responsible for the ordinary project review. I did not author the implementation or its tests. I reviewed the git archive of commit 1c7fd651058b0112422feaf1b4ac692c76e7a6d7, project tree f1c7825b21fcb90ab7c8cded54e25abc949f8748, under Linux and CPython 3.12.14 on 2026-12-02.

## Operator replay and independent checks

- Ran `python3 -B lantern.py 'G (request -> F ack)' examples/retry.json` and obtained exit 0 and PASS. Substituting `'G (request -> (pending U ack))' --table --proof` with the same file produced exit 1, first violation at 2, and failed guard at 3. A one-event stdin run for X true returned 1. A duplicate holds field returned 2 with a duplicate-field diagnostic.
- `python3 -B -m unittest -v` passed all 7 tests. The original experiment reproduced 1,252 position checks and 224 divergences for the deliberate mutant. `python3 -B verify.py` produced the archived 136 formulas, 340 traces, 170,272 direct comparisons and 4,896 proof replays.
- I separately enumerated all 512 three-event traces over req, ack, hold and all 3 starting positions. For each request at or after the start, a direct nested quantifier required an ack at some later-or-equal position with hold at every intervening event. All 1,536 truth results agreed. For each proof I enumerated the 512 possible alternate traces and retained every completion satisfying all its atomic leaves. All 198,496 compatible completions kept the stated verdict. The hand-composed property and direct predicate were independent of the project's verification script.
- The NASA description identifies offline JPL log checking with data parameters. The project openly limits inputs to projected Booleans. Spot's finite-semantics tutorial uses X[!] for strong next, whereas this CLI documents X. Neither comparison implies an automaton output or deployment result. [NASA LogScope](https://ntrs.nasa.gov/citations/20120013237) · [Spot finite semantics](https://spot.lre.epita.fr/tut12.html)

## Finding and verdict

Low, explanation scope, owner P13. For G p over two events [p,empty], the complete proof contains just p absent at 1 and calls the focus at 1 first-violation. Changing the first event to empty keeps all those atomic facts yet moves the first violation to 0. F p over [empty,p] gives the analogous first-witness counterexample. The verdict is fully justified and the displayed focus is correct for the original input. Clarify whether the proof certifies just the verdict, or provide prefix evidence if earliest-position provenance is a requirement. Reproduce with `printf '%s\n' '[{"holds":["p"]},{"holds":[]}]' | python3 -B lantern.py 'G p' - --proof`.

The finite-trace semantics and witnessed workflow passed these bounds. Earliest-focus evidence remains the documentation or implementation item for the owner. I did not measure peak memory, production adoption or formulas outside the tested corpus.
