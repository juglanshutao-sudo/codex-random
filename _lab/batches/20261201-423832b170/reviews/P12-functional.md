# Combinator Lantern independent functional review

Reviewer /root/p09, V1 snapshot 119b060. I ran the CLI through separate Python subprocesses, wrote its certificates to a temporary directory and invoked its checker independently. The checker replayed every valid case below.

- Grouping changed the output as expected. `K a b c` yielded `a c`; `K a (b c)` yielded `a`. The open context `a (I b) (I c)` yielded `a b c`.
- For `K a (S I I (S I I))`, normal order returned `a` in one step. Applicative order selected S at R, then I at RL and RR, and returned to step zero after three steps.
- For `S x y (a b c)`, zero steps reported step-limit. An 11-node budget reported that the next term needed 15 nodes. A left spine of 4,096 atoms at the 8,191-node boundary verified; the next atom was rejected. Ten thousand balanced nested parentheses around `K a b` also parsed and reduced to `a`.
- Invalid parentheses, an unsupported atom, malformed JSON, a wrong move path, a different final term, a boolean cycle index, and a changed reduction strategy all exited 2.

A conflict remained at the JSON handoff. I inserted a second `strategy` member set to `normal` before the existing `applicative` member in the genuine cyclic certificate. V1 exited 0 and printed “Verified applicative cycle after 3 step(s).” A reader retaining the first member instead would read an invalid normal-order claim from exactly the same bytes. Asked the author to reject duplicate object members during JSON loading and to test a nested conflict as well as a top-level conflict.

I also constructed an independent nested-tuple oracle that flattens each possible rule head into an argument spine and traverses applications in preorder or postorder. On 400 generated expressions of 1–13 atoms (seed 9211), both strategies agreed with the production reducer on all 800 final terms, redex-path sequences and halt kinds, with budgets of 16 steps and 127 nodes.

## V2 recheck

The same conflicting strategy file now exits 2 with a duplicate-member diagnostic. A nested conflict on stop.kind also exits 2. Valid replay still succeeds. The new optional expression binding accepted the original term and rejected a different one. A tampered terminal claim under --replay failed without emitting any replay lines. The 800 differential traces also pass against V2.
