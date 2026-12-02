# Cache Estuary research brief

An operator deciding whether to filter cache admissions needs to know how much protection against one-time scans costs after a hot-set change. Replay the same equal-sized requests through LRU and a bounded two-touch admission gate. Report the difference in **percentage points of request hits** separately for each phase. A single aggregate can hide a reversal. This is a systems experiment with a trace-file entry point.

## Design pinned before the main run

The control admits on every miss. The treatment replaces resident objects by LRU, admits a missed key on its second appearance in a bounded FIFO of rejected keys, and forgets evicted residents. The gate initially bypasses first touches even when resident space is free. Its ghost holds one key per resident slot by default. Equal resident capacity leaves the treatment with extra key metadata. All requests carry equal weight. Eviction and admission have no modeled I/O cost.

Generate ordered phases with seeded draws. Warm two policies on the same hot keys, perturb them with unique scans, measure returning demand, switch to disjoint hot keys, then measure stable demand again. Keep policy state across boundaries. The primary comparison uses 64 resident slots, 40 hot keys, 128 unique keys per scan, and seeds 0 through 29. Replay exactly the same generated trace at alternative capacities. H1 predicts at least a +10.0 percentage-point mean two-touch advantage on returning demand. H2 predicts at least a 5.0 percentage-point loss on the first 128 requests following replacement of the hot set. H3 predicts stable final hit rates will be within ±2.0 percentage points. Equality counts at each threshold. Score these three claims separately, even if any fails. Use paired seed deltas, bootstrap seed-level means at 95%, and publish the underlying integer outcomes. These are generator-specific tests.

## Engineering gates and scope

The entry point must run offline with Python's standard library. Users may replay their own phase/key CSV. A finite per-request comparison to a separate list-based policy and a distinct LRU reuse-distance oracle should catch recency, bypass, and warm-up errors. Include accounting, invalid-input, and repeatability checks. Failing any oracle blocks policy conclusions. Report metadata separately. This experiment cannot infer CPU, bandwidth, or deployment latency from simulated request hits.

This batch's project compares stateful cache policies through counterfactual replay. That core behavior differs from the historical arts/game catalog described in the project assignment. As a narrow teaching benchmark it can expose admission tradeoffs without installing an industry simulator.
