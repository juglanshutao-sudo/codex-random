# Iterations and evidence

## V0 — order-dependence probe

An exact-rational probe enumerated all six permutations of [2^54,1,−2^54]. The sequential sum was 1 in two orders (the large opposite operands are adjacent at the beginning) and 0 in the other four. The exact sum is 1 in all six. The fixture survives as test_permutation_counterexample. Remaining question: how many orders fail across longer vectors, different exponents and two scales of cancellation?

## V1 — matched sweep

The five reducers, oracle, all operand orders, three scales, inspect CLI, 2,700 raw rows and summary implement the prespecified design. Seven tests passed. H1 and H3 were supported in scope, H2 was refuted. The pre-sweep protocol SHA-256 was 519d56f863bb2bcc8d6e4725dc1b2a71798f18f58de9b12c117b2e9966ee3342. The V1 raw CSV SHA-256 is 5ba83d8276d492a0e48b2d00de1625602b49991355f0c87f181a586fecd8e0e4. The principal remaining question is how to locate the mechanism of the nested cancellation failure and help readers reproduce the exact failing order.

## V2 — completeness of the registered grid

Independent method review showed that removing both nonzero scales left H3 labelled supported with zero comparisons. Batch integrator /root added a complete unique-key check. Regression tests remove a scale or replace a final key with a duplicate. The unchanged full run reproduced both original output files byte-for-byte. Source revision 8143245.

## V3 — distribution over every distinct nested order

All three independent reviewers examined the five-term family. The new nested-orders entry point enumerates all 120 permutations, supplementing the repeated orders in the original finite protocol. Its CSV provides replayable operand indices and hexadecimal outputs; the trace identifies rounding in the correction accumulator. Final coverage includes the exact enumeration and the registered-grid checks. Outcome counts apply to these operands and methods only.
