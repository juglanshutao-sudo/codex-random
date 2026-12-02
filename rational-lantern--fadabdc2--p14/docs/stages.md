# Stage record

## V0 · Lower-bound spike

The initial uncertainty was an arbitrarily narrow interval whose excluded endpoint takes a huge number of ordinary mediant steps to reach. The executable spike constructs (0,1/10^100), advances the upper bracket to its excluded endpoint in one quotient run, and checks that the resulting mediant has denominator 10^100+1. It also checks every smaller denominator in 230 signed determinant-one brackets. Run `python3 -B evidence/spike.py`; the captured output is in [spike.txt](../evidence/spike.txt). At this stage there was no general interval search, CLI, or saved certificate checker.

## V1 · Solve, export and independently check

Implemented exact signed endpoints, four boundary conventions, closed and empty singletons, complete integer ties, an iterative quotient search, portable JSON output, and an independent proof/trace checker. The CLI supports a replay against the caller's own interval. Added a proof, provenance for ten examples, and recorded certificates including the positive Racket example, open Farey neighbors, and a tied integer range.

Run `python3 -B verify.py` in this directory. On Python 3.12.14 the independent denominator scan matched all 10,804 intervals on the 73-point signed grid. Both mirrored windows at 1/10^200 used one jump. Consecutive Fibonacci endpoints exercised 1,251 alternating runs; the result has 262 denominator digits. Seven ordinary ties and the large 2×10^200+1 tie case are encoded without expanding a list. The checker rejected 15 modified proofs; the parser rejected six invalid intervals. Ten examples passed across separate solve/check processes, and three saved proofs reproduced identically as parsed JSON. [Raw terminal output](../evidence/acceptance.txt)

The evidence covers synthetic arithmetic challenges and published educational examples. No external user study was conducted. Independent review and any subsequent reference-led development are pending.

## V2 · reconstruct the non-unit teaching example

The independent reviewer verified the solver and checker, and identified a gap in the teaching workflow. The primary agent added the executable `explain` command, which checks the portable proof and then displays the first and last excluded mediant for each compressed run. For the rounded π input the two jumps skip 6 and 15 mediants. The final bracket 333/106 and 22/7 has determinant 1 and certifies denominator 113. [Replay transcript](../evidence/pi-trace.txt) · [Initial review](reviews/P14-epsilon.md)

## V3 · Determine when a second rational enters the measurement window

The owner replayed the V2 `explain` command against the saved transcript byte for byte and reran V2 acceptance. The two jumps and the determinant 1 matched. The Python fractions reference gives a denominator-budget perspective that a minimum-denominator answer alone cannot settle. V3 computes the first budget at which another denominator layer becomes available. For the π bin that threshold is 15375. A reduced-fraction scan through 15375 found the same unique alternative.

Added the `next` CLI, signed open split intervals, paired Farey certificates, completeness checks for equal-denominator branch ties, and a compact parity proof for intervals containing multiple integers. The original checker and stored minimum certificates remain supported. The second result can be absent only for a degenerate interval. The CLI distinguishes a closed singleton from an empty window.

Run `python3 -B verify.py`. The independent new oracle checks coprimality before collecting either of the first two distinct denominator layers. It matched all 10,804 signed windows, the narrow π input, and all runner-up numerators. An independent arithmetic calculation checked the Fibonacci children and ±1/(N+2) for N = 10^1000−1. A wide integer interval with the same N retained every half-integer via two bounds. Eleven changes to result completeness, branch binding, and exhaustion were rejected. Three V3 example certificates replayed in separate CLI processes, and all prior acceptance checks passed. [Acceptance output](../evidence/v3-acceptance.txt)

The added capability covers two denominator layers. More general enumeration of many layers lies outside this problem. The paired certificate intentionally stores full branch proofs; deep paths can contain common prefixes. The published educational use and synthetic boundary tests carry the same limits on claims about real users as V1. The implementation owner has not issued an independent V3 verdict.
