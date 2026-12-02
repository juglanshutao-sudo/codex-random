# A first-round certificate of unilateral access

Fix all other reports in Boston immediate acceptance. For student i and any school s, let h(i,s) count the other students who put s first and outrank i under s's fixed priority. Let q(s) denote its seats. Then s is attainable under some strict report exactly when h(i,s) < q(s).

**Sufficiency.** Put s first. The school's first-round pool includes i and exactly h(i,s) higher-priority other first applicants, so i fits and the offer is irrevocable.

**Necessity.** If h(i,s) is at least q(s), at least q(s) higher-priority applicants apply in round one regardless of i's report. If i is present, they take every seat ahead of i. If i applies later, those seats have already closed. This also handles zero capacity.

Walk down i's true acceptable list to the first attainable school. That school is their best achievable assignment. If none is attainable, their best outcome is unmatched. This gives a polynomial diagnostic of the full set of individual opportunities even though full permutations of a long list are numerous. Allowing truncation or insertion of unacceptable schools cannot improve on the best attainable acceptable school. All other reports and priorities remain fixed throughout.

The observed difference between this diagnostic and the adjacent-swap diagnostic measures how many opportunities depend on a change outside the specified local report set. The cutoff need not correspond to a blocking pair at the truthful outcome. A student might improve by applying earlier than a higher-priority eventual incumbent. Only first-round applications enter the cutoff.

## Computation and validation

The implementation sorts each school's first-choice priority ranks. Binary search counts strictly better ranks, so it automatically excludes the focal student's own first choice. For N students and S schools, constructing these pools takes O(N log N) time and querying all school/student pairs takes O(NS log(N+1)) time. The complete matrix output has O(NS) entries. The accompanying adjacent audit separately reruns Boston for each adjacent report. No factorial enumeration is used by the user-facing frontier.

The exhaustive validator uses a different, edge-ordered greedy IA simulator. It enumerates every ordered subset of *all* schools, including the empty report, and checks all achievable outcomes against the cutoff formula. It compares the predicted best acceptable choice and the outcome obtained by its supplied certificate. The V1 panel is checked by replaying all 2,880 individual witnesses. The small-market corpus and seeded panel retain individual rows and failures in compressed JSON Lines.
