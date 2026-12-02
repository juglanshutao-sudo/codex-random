# History Witness · 并发历史证词

**A small, auditable linearizability checker with evidence you can reopen.**
Record concurrent calls, search for a legal sequential order, independently replay
its certificate, or reduce a proven failure and inspect an SVG interval sheet.
Python 3.12+, standard library only. This is the V1 implementation, pending
independent V2 review; no independent approval is claimed.

![Pending write observed by a completed read](artifacts/pending-observed.preview.png)

The image is an actual SVG rasterization. The timed-out write remains open, is
completed in witness position 1, and explains the read of 7. The unrelated pending
write is deleted. No browser screenshot or distributed-system test is implied.

## Try the complete workflow

From this directory, no installation is necessary:

```bash
python3 -m history_witness check examples/pending-observed.jsonl \
  --model cas-register --output artifacts/result.json \
  --witness artifacts/witness.json --svg artifacts/history.svg
python3 -m history_witness replay artifacts/witness.json
```

The first command finds `uncertain-write → observed`, infers the write's successful
null response and deletes `irrelevant-pending`. The second reopens the complete
certificate and checks it without running the search. Only builtin replay reports
`independent_builtin_evaluator:true`.

Now record two real threads running a broken CAS implementation:

```bash
python3 -m history_witness record --kind cas --implementation racy --output artifacts/race.jsonl
python3 -m history_witness check artifacts/race.jsonl --output artifacts/race.json --svg artifacts/race.svg
# Expected exit code 1: both overlapping compare-and-set calls returned true.
python3 -m history_witness minimize artifacts/race.jsonl \
  --output artifacts/minimal.jsonl --report artifacts/reduction.json
```

Change `racy` to `locked` for a legal history. The recorder also has `--kind queue`
and `--kind set`, producing repeatable duplicate-dequeue and lost-update failures
with real scheduled Python threads. Timing and which thread wins vary between runs;
the expected pass/fail outcome does not. `scripts/run_demo.py` executes 28 real CLI
commands and preserves their outputs, including saved-file reopens.

## What it checks

| Capability | Concrete behavior |
| --- | --- |
| JSONL events | Complete parser for invocation, `ok`, guaranteed-no-effect `fail`, uncertain `info`, and pending calls |
| Sequential contracts | CAS register, keyed registers, atomic multi-key reads/writes, FIFO queue, set |
| Exact question | Does some completion and ordering respect every real-time edge and the selected sequential specification? |
| Search | Iterative DFS; exact `(selected operations, complete state)` failed-node cache |
| Legal partitioning | Keyed register footprint components; atomic multi-key calls join their keys |
| Result | `linearizable`, `nonlinearizable` only after exhaustion, or `unknown` on a budget |
| Evidence | Self-contained successful certificate, independent built-in replay, bounded failure diagnostics |
| Reduction | Deletion-only formal failing subhistory; fixed initial state; preserved event order and real-time relations; qualified 1-minimality |
| Export | Accessible SVG with invocation/response caps, unresolved intervals, info markers and witness order |
| Extension | Trusted Python factory; finite pure transitions and optional nondeterminism; explicit CLI opt-in |

A timeout never means the write did not happen. Pending/`info` calls may need to be
completed to explain a later read. A CAS result `false` is `ok`, while transport
`fail` asserts no effect. [The format contract](docs/format.md) explains every field,
model operation, clock assumption, budget and exit code. [The correctness guide](docs/correctness.md)
explains the search, partition proof and evidence limits.

## Why this tool exists

Executable history checking is a real engineering workflow: Porcupine documents its
use in etcd robustness tests and other distributed stores; etcd's API documentation
makes atomicity and real-time consistency promises that such tests must respect.
This project focuses on a portable JSONL capture → check → certificate → independent
replay loop, with little environment setup. It does not replace Porcupine's mature
Go engine, Knossos's analysis ecosystem or an implementation proof. The original
Herlihy–Wing definition supplies the semantic foundation; pending calls and locality
are central, not optional optimizations. [Actual reference readings and demand evidence](docs/references.md)
record exact sources, scope, licenses and gaps.

## Useful commands

```bash
# Exhausted failure: atomic write cannot explain a torn snapshot.
python3 -m history_witness check examples/atomic-torn-read.jsonl --svg artifacts/torn.svg

# Unknown, never a pass (exit 2).
python3 -m history_witness check examples/double-cas.jsonl --max-states 0

# Disable optimization for comparison.
python3 -m history_witness check examples/independent-keys.jsonl --no-memo --partition off

# Re-render saved results with matching history SHA-256.
python3 -m history_witness render examples/overlap-register.jsonl \
  --analysis artifacts/demo/overlap-register.analysis.json --output artifacts/overlap.svg

# Real, validated plugin example; execution requires deliberate opt-in.
python3 -m history_witness check examples/custom-counter.jsonl --allow-plugin \
  --witness artifacts/counter.json
python3 -m history_witness replay artifacts/counter.json --allow-plugin

# Rebuild original examples, run verification and reproduce evidence.
python3 scripts/make_examples.py
python3 -m unittest discover -s tests -v
python3 scripts/run_demo.py
python3 scripts/benchmark.py
```

Optional installation: `python3 -m pip install .` exposes `history-witness` with the
same commands. No network dependency is required at runtime. Optional PNG rendering
uses Node + `sharp`: `node scripts/render_previews.cjs`. SVG export itself needs no
third-party packages and can be opened by an SVG viewer.

## Measured V1 evidence

The retained [test log](artifacts/v1-tests.txt) contains 31 passing test methods,
including 188 histories compared with an independently coded all-permutations
oracle in plain DFS, memo DFS and safe partition modes. Sixteen seeded histories
have eight operations. Every accepted oracle case's witness is replayed. Tests also
cover malformed records, equal timestamps, unknown-effect writes, queue null/empty,
JSON boolean/number distinction, output collisions, witness tampering, a blocked
plugin killed by the CLI's wall budget, and a 1,100-operation sequential history.

The [CLI log](artifacts/demo/run-log.json) records 28 expected exit codes. All three
locked workloads pass and all three intentional races fail. [Benchmark data](artifacts/benchmark.csv)
uses exactly the same eight-operation input, model and budgets across modes:

| Synthetic case | Plain DFS expanded states | Memo DFS | Memo + legal components |
| --- | ---: | ---: | ---: |
| Seven repeated writes then impossible read | 13,700 | 128 | 128 (one object) |
| Seven independent keyed writes then impossible read | 13,700 | 128 | 8 (seven components) |

Peak allocations and elapsed seconds are included in the raw JSON/CSV. Memoization
uses extra memory in the first case; state reduction is not free. These are local
synthetic algorithm comparisons, not a throughput comparison against external
checkers or a universal performance claim.

## Limits that matter

Histories need one trustworthy event order; independent machine wall clocks are not
accepted as a substitute. The parser bounds input to 2,000 operations and 16 MiB.
Search is exponential in the worst case and can legitimately return unknown.
Default caps are 200,000 states, 1,000,000 transition work units and 10 seconds;
the CLI isolates search/replay in a subprocess to stop blocked plugins. Input
reading and SVG/output writing are outside the search deadline. This is not a
hard memory-byte limit.

A formal reduced subhistory can lose the producer of an observed value; it is not
guaranteed to replay as the same implementation bug. Keep the full original trace.
The real set example exposes this limitation, documented with a concrete V3 proposal
in [the correctness guide](docs/correctness.md). Reduction returns `incomplete` when
its trials run out of budget and never claims global shortestness.

Plugins are trusted Python and must correctly expose all finite alternatives; their
replay reuses plugin semantics. The tool proves a property only of the captured
finite history and chosen model. It does not verify server internals, distributed
clock correctness, crash durability or every possible implementation execution.

## Project record

- [Design and frozen verification matrix](docs/design.md)
- [Format/API contract](docs/format.md) · [Model extension and recorder API](docs/extensions.md)
- [Correctness and partition argument](docs/correctness.md)
- [Iterations](docs/iterations.md) · [Owner report](docs/owner-report.md)
- [Independent review status](docs/reviews/README.md)
- [MIT license](LICENSE)

Owner: `/root/p12`; batch `20261202-d5305138`; project `20261202-d5305138-P12`.
All code and generated diagrams are original. External references were read, not
vendored or executed. Repository commits and independent reviews are handled by
the batch maintainer; this directory makes no claim about remote saving.
