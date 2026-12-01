# Iteration and review record

| Stage | Goal and change | Verification | Remaining question |
|---|---|---|---|
| V0 · core probe | Freeze six graph fixtures, budgets and three refutation rules. Implement a circular-word and bottleneck arithmetic probe independent of the main walk. | `python3 probe.py` and [stdout](evidence/v0.txt). First six endpoints agree with hand counts. Exact gate probability of zero completions is 0.39480136 after 16 moves. Preregistration SHA-256 b4393b40fa5e6929265e6e38243c2b5595c237602a24801d429d2b5891a10d70. | Would finite phase and seed panels corroborate each prediction? |
| V1 · complete experiment | Add rational harmonic solver, per-edge simulation, CLI replay, mass export, figure and data dictionary. | All 16,182 raw records and 162 condition summaries saved. Two full rebuilds on CPython 3.12.14 produced byte-identical graphs, rows, summaries and findings. All [nine tests](evidence/tests-v1.txt) passed, including a published drift chain, full-period enumeration, missing denominator, reinjection and seed replay. [File hashes](evidence/v1-sha256.txt). | Independent literature, implementation and counterexample/reproduction reviews outstanding. |

Prospective V3 improvement: Turn the graph-dependent discrepancy bound into a checkable order-sensitive certificate. At a vertex v, tabulate cumulative sums of h(w)−h(v) along its ordered edges; the total is zero. Any partial lap contributes at most the range of these prefix sums in absolute value. Summing ranges across vertices bounds the absolute completed-chip discrepancy |hits−n·p|. Derive the scope for completed particles, compare clustered and alternating orders, check exact identities and exercise adversarial starting offsets. This is a prospective test, separate from the registered H1–H3.

V1 review bindings use content hashes; source commit and final delivery are tracked by the batch maintainer. V2 independent decisions are pending.
