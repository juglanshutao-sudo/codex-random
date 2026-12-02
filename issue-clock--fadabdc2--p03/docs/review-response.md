# V2 · Interpreting the seven matched comparisons

Three independent reviewers reconstructed the finite-corpus result. Alpha also showed that a difference between two policy scores can include avoidable idle cycles. We recomputed the optimum for the pressure actually achieved in each qualifying case from the original exact frontiers. This is a secondary analysis after review. The original finite-corpus prediction and six V1 evidence files are preserved. The pre-implementation registration identifies the scheduling question and validation approach. The exact generators are documented in the project, and their publication followed registration.

Each score is (completion cycles, peak live values). For a cap P, let T(P) be the minimum makespan over all schedules with peak at most P. The necessary penalty is T(P) minus the fastest unconstrained time. The pressure policy's regret is its makespan minus T(P). P here is the peak the pressure heuristic achieved, which may exceed its soft setting of two. The critical policy attains the unconstrained fastest time in all seven rows.

| Random seed | Critical | Pressure | T(achieved peak) | Necessary cycles | Avoidable cycles | Both scores on frontier |
| ---: | --- | --- | ---: | ---: | ---: | --- |
| 2 | (9,4) | (11,3) | 11 | 2 | 0 | yes |
| 4 | (12,3) | (13,2) | 13 | 1 | 0 | yes |
| 5 | (9,5) | (10,4) | 10 | 1 | 0 | yes |
| 8 | (11,4) | (12,3) | 11 | 0 | 1 | no |
| 12 | (9,4) | (11,2) | 10 | 1 | 1 | no |
| 16 | (10,4) | (11,2) | 11 | 1 | 0 | yes |
| 25 | (8,3) | (11,2) | 11 | 3 | 0 | yes |

**Revised conclusion.** Seven of 90 graphs exhibited the policy difference. Lowering pressure to the achieved peak required a longer schedule in six. In five, the entirety of the observed time increase was necessary and both policies landed on the frontier. In seed 8, the (11,3) optimum dominates both chosen schedules. In seed 12 the (10,2) optimum eliminates one of the two extra cycles. Summing the differences over these seven gives nine necessary cycles and two avoidable cycles. All seven were from the random family. These counts characterize this fixed synthetic corpus.

Alpha, beta and gamma independently confirmed the scores and legal-order counts. Beta's check verifies the complete paired matrix, gamma's boundary case exercises a million-cycle latency and zero budget, and alpha's negative control checks eight independent sinks. The fork/join family reuses a regular topology, so distinct seeds need not represent unrelated structures. Native code prevalence remains unmeasured. [Alpha](reviews/P03-alpha.md) · [Beta](reviews/P03-beta.md) · [Gamma](reviews/P03-gamma.md)

Run `python3 -B frontier_audit.py` to reconstruct the seven rows directly from the stored V1 measurement and frontier files. [Seven-row machine-readable decomposition](../evidence/penalties.csv)
