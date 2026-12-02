# P06 independent final operations review — V3

**Verdict: pass.** No open defect found. The new eligibility/day-capacity convex relaxation preserves the strict lexicographic objective and proves harder published-roster repairs within the fixed budget. Finite budget exhaustion remains `unknown`, including with an apparently optimal incumbent.

## Reviewer and binding

Reviewer `/root/review_ops` is an ordinary independent reviewer with **no implementation participation**. Reviewed immutable local commit: `41def9adb283d26b043b7d760696a442818f4b72`; complete project tree: `8713012cc16a4f5bb132baf51188ee16d37bf72f`; canonical source SHA-256: `06534168c6ebfb16a1df730895c9c35ddba3756a359ddb6f02cc03160f7306b9`, **77 bound files**. The batch helper and every working file were actually checked. A final remote equivalent has not yet been independently verified in this report; local immutable-source verification is complete.

Read actual P06/common/review briefs, relevant user specification, previous independent report, complete parser/search/relaxation/CLI/audit implementation, frozen V3 protocol and test/benchmark code. V1 had no required finding; this review reruns affected V1 behavior and supplies fresh independent V3 evidence.

## Independent all-prefix oracle

The newly written `ops-v3-evidence/review.py` uses no production input parser or schedule audit for truth. It separately parses dates, tests qualification, availability, fixed identities, all pairs of same-worker intervals, one seat per start day and explicit consecutive-date sets. It computes changed baseline seats and squared workload directly.

Across **149 independent inputs**, it enumerated **80,991 complete assignments**, including **9,795 feasible assignments**. Every unbounded production answer matched exact enumeration: **100 optimal** and **49 infeasible** instances. Inputs include 2–4 workers, 3–6 seats, two qualifications, partial and duplicate published promises, pins, missing availability, same-day conflicts, overnight and 30-hour duties, exact 480-minute rest boundaries, and several consecutive-day limits. Engineered cases include a locked absent employee and same-day oversubscribed skill domains.

More importantly, it enumerated **all 16,076 legal chronological prefixes** of these inputs, including terminal prefixes and prefixes the production search would prune without visiting. For each prefix it called the actual production bound with the reconstructed history, and independently found all exact legal completions. Every reported bound was no greater than both component-wise minima and the best lexicographic completion. No claimed conflict had a feasible completion. **485 impossible prefixes** were detected by the relaxation; **62 impossible prefixes** were deliberately not recognized and still require search. That is evidence of an incomplete safe relaxation, not a completeness claim. Raw per-prefix inputs, actual bounds, conflict witnesses, exact component minima, optimum and completion counts are retained.

**745 separate low-node-budget runs** (0/1/2/7/12 per input) were checked. Every returned incumbent is independently feasible with correct arithmetic; every concluded optimal/infeasible status agrees with enumeration. **111** cutoff runs carried an incumbent but remained `unknown`. A zero-second run also remained unknown. The strict priority witness retains four A promises at **[0,16]**, although a feasible reassignment has **[2,6]**; fairness never buys an additional change.

## Why the pruning is admissible

Eligibility of each future seat is computed against the fixed valid prefix. Qualifications, absence and pins cannot be repaired by future assignments. A previously occupied start date, insufficient gap after the last duty, or a saturated streak on the immediately following day likewise cannot become legal by inserting more duties. Thus every real completion uses only edges present in the lookahead domains.

On each date, distinct employees are necessary; an eligible union smaller than the number of seats proves impossibility. A worker can take no more additional seats than the number of remaining dates on which that worker has an eligible edge. Relaxing actual seat matching and temporal constraints to these upper capacities enlarges the set of possible workload vectors. Minimizing squared workload in that relaxed set is equivalent to selecting cheapest increasing marginal costs `2k+1` from each worker's capped list; the heap merge is exact for this relaxation. Daily capacity checks also ensure the total relaxed capacity is sufficient before heap allocation.

At most one baseline promise per `(date, original employee)` can survive. Counting eligible distinct pairs therefore upper-bounds retained promises and lower-bounds changes. Both components lower-bound every real completion, so their pair is a valid lexicographic lower bound even if the two relaxed minima cannot be jointly attained. The implementation does not replace the primary objective with a weighted sum. This reasoning supports admissibility generally; the finite all-prefix oracle supplies an independent implementation check.

## Complete local workflow and recovery

**16 actual CLI invocations** ran from a separate directory containing only the four runtime modules. They generated the five-day schedule, edited it through a recorded absence and two locked commitments, independently audited the result, and re-solved the saved effective session in another process. All six output files—session, result, next session, schedule CSV, change-impact CSV and brief—were byte-identical on reopening. I read the CSV and brief: the illness repair changes only `tech-4` from Jo to Kai, keeps the two locked first-day duties, and reports **[1,28]**.

The locked absent case returns exit 3 with the unavailable employee and excluded alternatives. A 12-node run returns exit 4 with a verified **[0,26]** incumbent; zero seconds returns unknown. The 20-seat ten-day case reaches **optimal [1,100]** in **51 nodes** under the 12,000-node limit. Existing output refusal preserves every existing file. Negative budgets, NaN seconds, an unknown lock and an unknown absence return exit 2 with no new output directory. A forged objective is rejected by the standalone verifier.

The actual declared test command runs **9 tests**, all passing, including the original constraints/oracle/overnight tests. CLI text, JSON and CSV are the intended outputs; no GUI testing is claimed.

## Fresh comparative result, including regressions

The frozen benchmark was rerun with both archived V1 and current V3, three ordinary timed repeats per case, the same 12,000-node budget and no wall cutoff. Node outcomes reproduce the author numbers: week **8,753 → 26**, illness **61 → 23**, partial published **1,548 → 23**, ten-day **12,000/unknown → 51/optimal**. Both ten-day incumbents have [1,100]; only V3 proves completion under the budget.

The new lookahead has a real cost: illness median wall time increased **0.178 ms → 0.622 ms** in this fresh run, despite fewer nodes. Single-seat median increased **0.019 ms → 0.025 ms**. Week decreased **21.012 ms → 0.659 ms**, partial-published **3.890 ms → 0.569 ms**, and ten-day **30.960 ms → 2.326 ms**. These six synthetic cases support the particular improvement and disclose negative cases; they do not justify general scaling or hardware-independent time claims. All individual timings are retained in `fresh-benchmark.json`.

## Findings and scope

No open findings and no original V1 finding to close. The model is exact only within the supplied horizon and its documented start-day rules. Fairness counts shifts without duration weighting; input times share one fixed local offset. The verifier establishes assignment feasibility/arithmetic, not optimality by itself. A local `dead_end` witness identifies one obstruction, while global infeasibility depends on exhausted safe search. Search state is not resumable; reopening re-solves the saved session as documented.

## Fresh evidence

`ops-v3-evidence/source-binding.json`, `environment.json`, `review.py`, `cases.json`, `prefixes.json`, `budget-results.json`, `commands.json`, `run.log`, `summary.json`, `fresh-benchmark.json`, and the actual `week/illness/reopened/conflict/cutoff/zero-seconds/ten-day` export folders. Commands retain actual UTC starts/ends, exit codes and complete stdout/stderr. No production files were changed by this reviewer.
