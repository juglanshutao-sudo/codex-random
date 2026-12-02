# V3 · Exact scheduling with a hard resource budget

A compiler researcher can ask how soon a small graph can finish if no more than P intermediate values may be live, optionally restricting when shared units accept operations. The solver minimizes makespan among plans with peak ≤ P. Among makespan ties it minimizes peak, then returns a representative trace. If every legal order exceeds P, it reports the minimum achievable peak and an infeasibility certificate.

## Resource file

```json
{
  "arithmetic": {"ops": ["add", "xor", "mul"], "gap": 3}
}
```

Operations sharing this unit must issue at least three cycles apart. A second group may overlap the first. An operation requiring both groups waits until both can accept it and reserves both. All schedules retain the global single-issue limit. Operation latency controls data readiness and is independently adjustable. A unit's gap controls admission, including intervals between different member operations. A missing resource file means all operations use only the global issue slot.

Run from the project root. The optional `--model unit` and `--latencies` switches match the comparison CLI.

```sh
python3 -B issue_clock.py query examples/tradeoff.json --cap 2 --json
python3 -B issue_clock.py query examples/tradeoff.json --cap 3 --resources examples/shared-unit.json --json
python3 -B issue_clock.py check examples/tradeoff.json evidence/shared-unit-cap3.json --cap 3 --resources examples/shared-unit.json
python3 -B issue_clock.py check examples/tradeoff.json evidence/infeasible-cap2.json --cap 2
```

The shared-unit example's issue cycles are 0, 1, 2, 5, 8, 11, 15 and 18. The last result becomes available at cycle 19. It delivers the same two sink values as the unconstrained machine. [Shared-unit certificate](../evidence/shared-unit-cap3.json) · [Infeasible-cap certificate](../evidence/infeasible-cap2.json)

## How to verify the certificate

The certificate records the normalized graph's SHA-256, exact latency and issue-unit rules, pressure cap, number of legal orders and minimum achievable peak. A feasible answer includes the complete event sequence, pressure after each issue, final arithmetic outputs and timing. An infeasible answer has a null schedule. An infeasible query is a valid research result with exit status zero. A failed verification or malformed problem returns an error status.

The primary solver recursively explores topological prefixes. For a chosen order it issues each operation at the earliest cycle permitted by its predecessors, the preceding issue and the next admission time of every unit it needs. Delaying an operation cannot lower the readiness or resource release bound of a later operation in that order. Pressure depends on order cuts, so one timing realization per order suffices.

The verifier reconstructs the expected query from the supplied graph, cap and machine files, then rejects mismatches. It generates permutations independently of the recursive solver and filters those that reverse dependencies. It computes time from all earlier operations sharing a unit and pressure from independent crossing-edge counts. This checks the claimed minimum over all legal orders, including instances where a superficially plausible schedule is suboptimal. It separately compares all certificate event and output values to chronological replay and checks adjacent issues on each shared unit. The short certificate is accompanied by exhaustive rechecking, which costs up to 8! candidate permutations.

Shobaki, Shawabkeh and Abu Rmaileh use branch-and-bound for an objective combining time and register pressure. Issue Clock gives a different research control for the same tension. The user fixes a hard capacity, and the queried delay is the constrained minimum under explicit issue rules. [Primary publication record and abstract](https://scholars.csus.edu/esploro/outputs/journalArticle/Preallocation-instruction-scheduling-with-register-pressure/99257888392901671?institution=01CALS_USL)
