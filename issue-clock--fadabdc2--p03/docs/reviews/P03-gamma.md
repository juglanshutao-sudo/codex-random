# P03 · Independent research reproduction, exact objectives and graph sources · gamma

**Verdict: pass for the stated machine and corpus.** I reproduced the seven witnesses and checked the exhaustive search independently for every registered small graph and both latency models.

On 2026-12-01 I used Linux x86_64, CPython 3.12.14 and a fresh archive of `342aaea6b1f7657dcc4d50d043e001e3a237d301:issue-clock--fadabdc2--p03`, excluding docs/reviews. I inspected the protocol, machine and scheduling priorities, oracle, chronological checker, corpus generator and documentation. SHA-256 of evidence/witness.json is `1573e504d267df1c187914cd4fbb75de694b502149d9cfc0f1fc93a30c7ad805`.

## Use case and independent checks

`python3 -B issue_clock.py examples/tradeoff.json --budget 2 --exact` returned source (10 cycles, 4 live), earliest-ready (9,4), critical (9,4) and pressure (11,3). Its frontier was (9,4) and (11,3) over 38 orders. `python3 -B experiment.py --out /tmp/fad-gamma/p03-rerun` reconstructed the 180 graphs and 2,880 policy evaluations. `python3 -B verify.py` passed ten tests including complete byte-for-byte evidence regeneration.

I independently hashed each canonical input and filtered all 8! permutations of instruction IDs for graph dependency order. For each legal permutation I used predecessor finish times to determine earliest issue and used crossing dependency edges at each cut to count distinct live definitions. I collected all score pairs then removed dominated points. All 180 model-specific frontiers and order counts agreed, for 28,344 legal-order scores. I derived the primary sign counts directly from measurements.csv and got 55 equal/equal, 21 equal cycles/lower peak, 7 higher cycles/equal peak and 7 higher cycles/lower peak. The last group comprises random.8 seeds 2, 4, 5, 8, 12, 16 and 25.

As a boundary challenge I used a negative constant −1 with a repeated-operand square taking 1,000,000 cycles and an independent constant 2^40, with a zero budget. The exact frontier was (1,000,001 cycles, 1 live definition) over three orders. The fastest schedule had 999,998 trailing cycles. All four policies agreed on sinks {1:1, 2:0} under 32-bit arithmetic. The pressure policy cost a cycle, consistent with a soft selection preference. Tests cover invalid dependency direction and explicit exact-mode size rejection.

## Interpretation and literature

The 90 cases per size consist of graph families sampled under fixed seeds, including common fixed structural patterns in the fork/join design. The raw records and evidence support existence on this abstract machine. Counts of the random witnesses do not establish compiler performance, native register spills, or a representative prevalence for programs.

LLVM documents separate DAG/list strategy and register-pressure tracking. OptSched describes branch-and-bound as an LLVM scheduling option. Wilken, Liu and Heffernan distinguish dependence and issue constraints in optimal scheduling. These three source checks justify the model comparisons. The corpus, frontier and pressure counts were generated within the project. [LLVM MachineScheduler](https://llvm.org/docs/doxygen/MachineScheduler_8h_source.html) · [OptSched](https://github.com/CSUS-LLVM/OptSched) · [Wilken et al.](https://web.cs.ucla.edu/~palsberg/course/cs239/S04/papers/WilkenLiuHeffernan00.pdf)
