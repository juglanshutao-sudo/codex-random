# Issue Clock

Issue Clock schedules arithmetic dependency graphs one instruction per cycle. For each graph it reports when instructions issue and finish, how many intermediate values stay live, and when pressure-aware scheduling costs cycles. For up to eight instructions, it also computes the exact set of achievable tradeoffs.

In the registered experiment, a pressure-aware scheduler reduced peak live values at the cost of more cycles on **7 of 90** small mixed-latency graphs with a pressure budget of two. All seven came from the random-DAG family. Checking each graph's exact frontier showed that six genuinely required extra time at the peak achieved by the pressure policy. Five had both heuristic scores on the frontier. On seed 8 the entire extra cycle was avoidable. On seed 12 one of the two extra cycles was avoidable. On the first witness, the best completion time was 9 cycles with 4 live values. Bringing the peak down to 3 required at least 11 cycles. A budget of 2 was unattainable for this graph. [Witness graph and traces](evidence/witness.json)

## Query a hard budget

For graphs with up to eight nodes, query the fastest schedule satisfying a hard live-value cap. You can also supply shared execution units with minimum issue gaps. The command returns a checkable certificate for an optimum or an infeasible cap.

```sh
python3 -B issue_clock.py query examples/tradeoff.json --cap 2
python3 -B issue_clock.py query examples/tradeoff.json --cap 3 --resources examples/shared-unit.json
python3 -B issue_clock.py query examples/tradeoff.json --cap 3 --resources examples/shared-unit.json --json > /tmp/issue-clock-cert.json
python3 -B issue_clock.py check examples/tradeoff.json /tmp/issue-clock-cert.json --cap 3 --resources examples/shared-unit.json
```

The first query establishes a minimum possible peak of 3. At cap 3, fully pipelined units can finish in 11 cycles. With a shared arithmetic unit admitting one issue every three cycles, the optimum is 19 cycles. The verifier checks the trace and independently enumerates all 38 legal orders under the supplied resource model. The hard-cap query is a post-review extension. The original experiment used fully pipelined units and a soft budget. [Query format, checker and scope](docs/hard-budget.md) · [Seven-case penalty decomposition](docs/review-response.md)

## Reproduce or inspect a graph

Run from this directory with Python 3.12 (tested on 3.12.14). Everything uses the standard library.

```sh
python3 -B issue_clock.py examples/tradeoff.json --budget 2 --exact
python3 -B issue_clock.py examples/tradeoff.json --model unit --json
python3 -B issue_clock.py examples/tradeoff.json --latencies '{"const":1,"add":2,"xor":1,"mul":6}' --json
python3 -B experiment.py --out /tmp/issue-clock-results
python3 -B verify.py
```

The first command reports the following scores and also prints each issue cycle and node ID.

| Policy | Completion cycles | Peak live | Internal idle cycles | Pipeline drain |
| --- | ---: | ---: | ---: | ---: |
| Fixed source order | 10 | 4 | 2 | 0 |
| Earliest-ready source ID | 9 | 4 | 1 | 0 |
| Critical path | 9 | 4 | 1 | 0 |
| Pressure aware | 11 | 3 | 3 | 0 |

All four agree on the two unsigned 32-bit sink values, 3733698982 and 2070898428. At cycle 3, the critical-path policy launches four-cycle multiply 3. Issuing addition 4 first consumes the last use of node 1 and delays the multiply. Node 6 can then consume the last use of node 0. The exact oracle visited 38 legal orders and established that (9, 4) and (11, 3) are the only nondominated (cycles, peak) pairs.

## Input and machine model

Supply a JSON object with a nonempty `nodes` array. Array indices are original instruction IDs. Each node is either `{"op":"const","args":[],"value":7}` or a binary `add`, `xor` or `mul` with two earlier indices in `args`. A repeated operand is a single dependency. The input order must already be topological, because it also defines the source-order baseline. Every unused result is an observable sink.

Issue width and initiation interval are both one. All arithmetic units are fully pipelined. A result issued at t becomes available at t + latency. Constants, adds and XORs take one cycle in the mixed model and multiplication takes four. Unit mode assigns one cycle to every operation. Sinks are captured at completion. Makespan includes any drain cycles after the final issue. Idle cycles before or between issues are reported separately.

Pressure is the count of issued definitions that have at least one unissued user, measured after each issue. An in-flight destination can therefore count toward pressure. A value retires from this measure when its last consumer issues. The budget is a priority threshold. An individual schedule can exceed it. The JSON report contains each issue/finish pair, the live count after that issue, budget excess, sink values, and, when requested, exact-frontier traces.

## Experiment and evidence

The primary test required a strictly smaller peak and a strictly larger makespan on at least one of the 90 registered eight-node graphs, with mixed latency and budget 2. Fifty-five pairs tied on both scores, 21 lowered pressure at equal makespan, 7 cost cycles at equal pressure, and 7 met the prediction. At budget 4, only one small mixed-latency graph met it. On all 180 graphs unit latency produced makespan equal to graph size across policies and budgets. These fixed synthetic cases establish an existence result under the stated machine model. They do not estimate prevalence in native code.

The source and earliest-ready baselines isolate mandatory source-order stalls. The critical and pressure policies use the same descending latency-weighted path height and source-ID tie break. Pressure preference first minimizes projected excess over budget. Exact enumeration assigns the earliest legal issue time for each possible topological order, allowing deliberate stalls. Earlier issue along the same order weakly improves completion time and leaves the pressure sequence fixed. The replay independently models retirement and recomputes liveness from lifetime cuts.

- [Frozen protocol](docs/protocol.md) and [charter](docs/charter.md)
- [Full generated graphs with SHA-256 and seed IDs](evidence/graphs.jsonl)
- [All 2,880 policy measurements](evidence/measurements.csv) and [720 paired deltas](evidence/paired.csv)
- [180 exact frontiers and representative issue traces](evidence/frontiers.jsonl), [primary sign table](evidence/summary.json), and [first witness](evidence/witness.json)
- [Development stages, checks and open gaps](docs/stages.md)

Version 1 of the generator uses Python's seeded Random class and a family/size-specific seed offset. Each family has seeds 0–29, each at 8 and 24 instructions. Generated sources and operation latency assumptions are original experimental material. No external benchmark code, data, images or runtime dependencies are embedded. Exact enumeration is intentionally capped at eight instructions. In the registered experiment, only the global issue slot is shared. The separate exact query supports shared-unit issue gaps. Control flow, memory aliasing, physical register allocation and native hardware execution remain outside both models.

## Research sources and tools

The protocol records specific comparisons with LLVM's machine scheduler, GCC's Haifa scheduler, CSU Sacramento's OptSched and Wilken et al.'s single-issue scheduling work. Project source and paper text were inspected through web search. Python provided the generator, independent reference interpreter and test harness. A verification-before-completion workflow checked the user-facing CLI and regenerated the evidence. [Source comparisons and links](docs/protocol.md)

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
