# Issue Clock independent methods review · V1

**Verdict — pass for the frozen model and existence claim.** Reviewer beta, agent /root/audit_beta, 2026-12-01. Linux x86_64, CPython 3.12.14. I reviewed a clean archive of issue-clock--fadabdc2--p03 at 49f8ab344a167d87fcdf8bc2fb99b00b9b8d9ee0. I reviewed the charter, frozen protocol, scheduler, exact oracle, replay, generator, acceptance tests, raw and paired tables. Source, test and inputs were unchanged.

## End-to-end and independent reproduction

From the archive root of the project, these commands exited zero. REVIEW points to this report's sibling P03-beta directory.

```sh
python3 -B verify.py
python3 -B issue_clock.py examples/tradeoff.json --budget 2 --exact
python3 -B experiment.py --out ../p03-export
python3 -B "$REVIEW/p03-check.py" .
```

Ten acceptance tests passed, including a byte-for-byte corpus and results regeneration. On the witness the public command gave source (10,4), ready (9,4), critical (9,4) and pressure (11,3). It visited 38 orders with exactly (9,4) and (11,3) nondominated. The first pair gives makespan and peak live values, respectively. The supplied replay independently verifies unsigned 32-bit sink values, order legality, completion and pressure.

My supplemental program imports no project modules. It enumerates all 8! permutations for each of the 90 eight-node graphs, rejects those reversing an edge, reconstructs one-cycle issue slots and precedence release times, then recomputes live count as the number of intervals from an issued value to its last consumer that cover each cut. This gives 14,172 legal orderings per model and the same 180 nondominated frontiers with the same order counts. I verified all 180 input SHA-256 values, the complete 2,880-row matched design, all 720 pair differences, the makespan accounting and excess/peak identity, plus the 24-node and 8-node unit-latency controls. The strict primary result occurs on random.8.{2,4,5,8,12,16,25}, as published. All seven witnesses share the same graph family, a material limit on extrapolation that the README discloses. No independent native benchmark population was tested.

## Methods and limits

The critical and pressure priorities use the identical ready set, weighted path heights, original-index tie break and machine constraints. The budget changes candidate ranking by projected excess. The fixed-order baseline intentionally waits for its next source node. Counting each duplicate operand as one dependency permits correct retirement on its final consumer. A given issue order fixes every pressure cut, while moving an instruction to its earliest feasible issue slot weakly improves its completion along that order. Exhaustive orders therefore suffice for the Pareto frontier despite possible idle choices. Multi-resource conflicts and physical registers are outside this model. Fixed seeds and shared original order control the comparisons, but generated graph counts cannot establish real-code prevalence. The preregistered prediction is existential, so the lack of a population confidence interval is appropriate. I found no defect that invalidates the promised outputs. A future validation on extracted program kernels would address external validity if the authors broaden the claim.

LLVM's scheduler interface tracks pressure while updating a scheduling DAG. OptSched establishes combinatorial optimization under explicit machine configurations as an appropriate comparator. Wilken et al. compare exact issue scheduling with critical-path list scheduling for single-issue models. I inspected these primary references and compared their abstraction to the experiment. I did not run their compiler backends. [LLVM](https://llvm.org/docs/doxygen/MachineScheduler_8h_source.html) · [OptSched](https://github.com/CSUS-LLVM/OptSched) · [Wilken et al.](https://web.cs.ucla.edu/~palsberg/course/cs239/S04/papers/WilkenLiuHeffernan00.pdf)

Evidence SHA-256 values are b5081dc817e1b032f18682b1759572be348443885487776fb9ed49389628d436 for summary.json, 21273d2214c1c7f1dc249306dfc9553494cb2ceeb544b2621712c96b5a3dfde5 for graphs.jsonl and 3d7b6552b1265cb91642761eb36b45e41e7e224e74ab318866b997684081db4a for frontiers.jsonl.
