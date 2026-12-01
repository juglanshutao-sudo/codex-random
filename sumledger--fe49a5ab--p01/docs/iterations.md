# Iterations and evidence

## V0 — order-dependence probe

An exact-rational probe enumerated all six permutations of [2^54,1,−2^54]. The sequential sum was 1 in two orders (the large opposite operands are adjacent at the beginning) and 0 in the other four. The exact sum is 1 in all six. The fixture survives as test_permutation_counterexample. Remaining question: how many orders fail across longer vectors, different exponents and two scales of cancellation?

## V1 — matched sweep

The five reducers, oracle, all operand orders, three scales, inspect CLI, 2,700 raw rows and summary implement the prespecified design. Seven tests passed. H1 and H3 were supported in scope, H2 was refuted. The pre-sweep protocol SHA-256 was 519d56f863bb2bcc8d6e4725dc1b2a71798f18f58de9b12c117b2e9966ee3342. The V1 raw CSV SHA-256 is 5ba83d8276d492a0e48b2d00de1625602b49991355f0c87f181a586fecd8e0e4. The principal remaining question is how to locate the mechanism of the nested cancellation failure and help readers reproduce the exact failing order.
