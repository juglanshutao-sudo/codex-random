# Independent review of P13

Reviewer: /root/p14. V1 source digests (SHA-256) were:

| File | SHA-256 |
| --- | --- |
| divvy.py | 5c68d09626eb26a46c699c9a0c503bb7e6d97879b9cda6e81f7d23e5ef741da0 |
| model.py | 9174ce316c6c7c51b347331d166a887c448132b116b395cb8632bb669b54aca4 |
| allocate.py | e3b38656d881bb75bd1de01c4b62f4f8f04e8a050a6fb7e977d602f4987e9641 |
| verify.py | ae774ab13b3ea98289e4c4dc94764f29fea0950cf3a8d41de48b7fe952e8f0c5 |
| expedition.cert.json | 4768abdc8ed0abbfdbe76c396c34b9a5812b6c7bf088800ce07ae10466eb57d6 |

## Independently exercised

- All eight shipped tests passed. Regenerating the expedition certificate through the public stdin CLI was byte-identical to the fixture. Verifying it reported 12 goods, 15 steps and 20 ordered pairs.
- The outside oracle imported none of the project's modules. It generated 60 cases with Python Random(1987), 1–5 agents, 0–12 goods, and scores drawn as Fraction(randrange(21), randrange(1,11)). Each input was submitted through the allocate CLI. The oracle recomputed every observer’s totals from actual assigned goods after every event. Enumerating simple cycles by permutations independently confirmed the earliest-root, shortest-length, lexicographic tie rule and full-bundle transfers. Direct single-good removals confirmed the witness and residual in every certificate. Results: 427 steps, 57 rotations, and 484 ordered EF1 pairs, all correct.
- Nine alterations of the expedition certificate (schema, digest, recipient, event type, missing last event, final bundle, witness score, removed good and missing pair) each exited 1 in the verifier. Checks used the public verify command reading the modified certificate from stdin.
- The fairness guarantee is stated in the proper domain of nonnegative additive scores. The expedition fixture provides an inspectable genuine multi-agent rotation.

## Required fixes

1. A valid valuation can produce an exact rational whose numerator or denominator exceeds Python 3.11's 4,300-digit integer-to-string ceiling. A 45-good example with two agents, each rating good i as `"1/"+str(10**275+2*i+1)` (i=0..44), exits 2 during allocation despite every token satisfying the documented limit. Support exact witness rendering for valid inputs, and cover allocation plus verification.
2. Raw decimal-token length is checked after JSON decoding into Decimal. Both unquoted `1e` followed by 305 zeros and `0.` followed by 305 zeros and `e305` are accepted in a one-good case. Enforce the documented maximum on raw numeric lexemes using parsing hooks, and verify ordinary decimals and fractions still round-trip.

The reproducible defects were sent directly to the owner. A final external recheck is pending.
