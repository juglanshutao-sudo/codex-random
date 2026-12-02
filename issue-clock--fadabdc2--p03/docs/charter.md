# Issue Clock · research charter

**Audience and decision.** A compiler researcher wants to see exactly when scheduling for virtual register pressure postpones output on a pipelined single-issue machine. Given an arithmetic dependency graph, latency table and pressure budget, produce a reproducible issue trace and score two competing objectives.

**Ambitious target.** Exhaust all legal orders on 90 eight-node graphs, compare four policies under two latency models and two budgets, and expose a complete witness or a falsified prediction. Evaluate the same heuristics on 90 larger graphs. Independent replay, reproducible raw inputs, and the full two-objective frontier make individual decisions auditable.

V0 tests whether a small exact enumerator distinguishes retirement latency from issue count and permits waiting for a preferred operation. V1 delivers the analysis CLI and the frozen experiment in docs/protocol.md. Generated graphs and abstract machine cycles define the scope.
