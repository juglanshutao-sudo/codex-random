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

## Frozen V3 retest · 2026-12-02

I independently exported commit d09256a8e25e74fcc7b1a4f44d4123454ff70ec6, tree 46988a496d034cdde025d3ae969441c35b3212fa. In CPython 3.12.14, all 10 tests passed and verify.py again reported 170,272 verdict comparisons, 4,896 replays and zero mismatches. My direct three-event request/ack/hold check retained all 1,536 verdicts. The stronger proof leaves permitted 181,536 alternative event completions, all of which preserved the verdict.

To test the reported focus itself, I enumerated all 64 three-event p/q traces and all three starting positions for F p, G p and p U q. For every trace compatible with the returned atom leaves, I independently computed the first matching position, first violation or earliest until witness/blocker, with end of trace as fallback. The emitted focus was invariant for all 4,992, 4,992 and 4,551 compatible alternatives respectively. This closes the V1 earliest-focus issue within the tested bounds.

The real partition CLI with the archived interleaved input returned 1 and reproduced the tracked JSON. A second stdin stream used a/b/a/c/b as its keys with acknowledgments at source rows 2 and 4 (zero-based). The command returned 1 with a passing at [0,2], b passing at [1,4] and c failing at [3]. Every proof's source_focus mapped back through its own partition. No outstanding product issue from this review.
