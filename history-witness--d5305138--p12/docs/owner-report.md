# P12 owner report — V2 correction and V3 implementation ready for recheck

Owner `/root/p12`; current package version **1.1.0**; category **G**;
status **implemented_pending_review**. Only this project directory was modified;
no Git operations, sibling/shared-index edits or subagent dispatch occurred.
The same independent reviewer must close the finding after the root binds a new
source target. No independent pass or remote-save claim is made by the author.

## V2: actual independent finding corrected

Read `docs/reviews/systems-v1.md`, `.json` and the original mutation probe. The
review found Important **P12-SYS-001**: mutable initial/argument/result references
could rewrite completed recorded events and flip a valid execution to an apparent
failure. Original independent report/probe/evidence files remain untouched.

Fix in `history_witness/history.py` and `record.py`: strict JSON snapshot copies at
construction/invocation/response boundaries; private event storage; history and
event-list views copied under the recorder lock. The measured function still runs
only after invocation capture. Return values retain normal identity outside the
recorder. Invalid response JSON cannot falsely assert no effect; it records info
and raises a capture error.

Six targeted regressions were first run against V1 and all failed, then all passed.
They cover the reviewer's actual request-reuse sequence, nested initial/result
payloads, mutation inside the function after invocation, separate history/event-view
isolation and concurrent capture prefixes, plus invalid result data. Evidence:
`artifacts/v2/recorder-red.txt` and `recorder-green.txt`.

The **original independent probe was run unchanged** to two new directories. Before
the fix: legal→illegal and changed digest, reproducing the finding. After: identical
records/digests and legal→legal, original register still 1, nested captured initial
and response unchanged. Its post-fix exit 1 is the original final assertion expecting
the now-absent defect; the complete logs and a separate explicit fixed-invariant
assertion summary explain this without rewriting the probe:
`artifacts/v2/original-probe-before-fix/`, `original-probe-after-fix/`, and
`probe-recheck-summary.json`. This is author reproduction, not independent closure.

## V3: substantive dependency closure reduction

Added `history_witness/dependencies.py`, extended `reduce.py`/CLI, original example
declaration, independent graph tests and reproducible demo/matrix scripts. Explicit
`requires` declarations bind to the original history SHA. IDs and relations are
validated; transitive dependents are removed together, cycles form inseparable
retention groups, and no time/model edge is added. The original formal mode remains.

Reports use separate `one_minimal` and `dependency_closed_one_minimal` labels. They
retain exact initial state and event subsequence, distinguish unknown/incomplete,
record final root-closure trials, and export a declaration bound to the reduced
history. `verify-reduction` checks hashes/subsequence/constraints and actually reruns
the failed result and all advertised final candidates, including rejection of a
syntactically valid report with deliberately false minimality verdicts. Output
collision checks and no-result markers prevent stale files masquerading as a new
unknown result. Full contract: `docs/dependencies.md`.

### Concrete prior-gap comparison

Used the unchanged V1 real threaded set recording, SHA-256
`fdae11f88462985a1f5294899e1a9a08d30825d7ba4244c7c23915426ab9cd09`.
Formal mode still reduces three operations to the orphan `op2` snapshot. An
investigator-supplied declaration that `op2` requires both adds (`op0`, `op1`)
keeps all three. Removing either add removes its dependent snapshot; each remaining
history is legal. Removing the snapshot is legal too. No unique read-from or physical
causal replay is claimed. Saved projected constraints allow a repeat run with exactly
the same reduced digest. Evidence: `artifacts/v3/demo/comparison.json` and the saved
histories/reports/verifications beside it.

## Current validation and exact outputs

| Actual command | Result / retained evidence |
| --- | --- |
| `python3 -B -m unittest discover -s tests -v` | **47 tests pass / 5.073s**, `artifacts/v3/all-tests.txt`; includes original 31 methods and the new capture/dependency suite |
| `python3 -B scripts/run_dependency_demo.py` | **15 real CLI commands**, all expected exit codes; full stdout/stderr and command list in `artifacts/v3/demo/` |
| `python3 -B scripts/verify_dependency_matrix.py` | **64 directed graphs**, **224 closed subsets**, **336 root-closure comparisons**, all agree; full `artifacts/v3/dependency-matrix.json` |
| Independent finite oracle within matrix | Expected closures come from exhaustive allowed-subset truth tables, not graph traversal; every operation subset is checked by the separate permutations oracle; all 64 completed reduction reports reverified |
| `python3 -m pip wheel . --no-deps --no-build-isolation --wheel-dir artifacts/v3/package` | Built version 1.1.0, `artifacts/v3/package-build.txt`; original 1.0.0 wheel retained |
| `python3 -B scripts/verify_package.py` | Offline isolated installation; capture regression, check/replay and minimize/verify-reduction all pass outside source cwd; 12 packaged source files match current source bytes; `artifacts/v3/package-verify.json` |
| SVG rasterization and `view_image` | Formal one-row and closed three-row PNGs actually opened; `artifacts/v3/formal.preview.png`, `closed.preview.png`; author observation only |

Current wheel: `artifacts/v3/package/history_witness-1.1.0-py3-none-any.whl`.
SHA-256: `a417e18afbe23c89d39182632e982f5fa81b433c97598541ca81e210c0d8ed5e`.
Source manifest: `artifacts/v3/source-manifest.json` (the V1 source manifest remains).

## Limits, next gate and preservation

The declared dependency relation is user-supplied retention knowledge. The tool
proves conformance to those constraints, not their truth, a causal replay, a global
minimum or a unique write source. Completed local minimality requires every final
single-root closure trial to be legal; unknown never authorizes deletion or closure.
The verifier can separately confirm an incomplete report's failing closed subhistory
without upgrading its minimality label. Arbitrary trusted plugins retain existing
specification and direct-API cooperative timing limits; CLI checker/replay calls
remain process isolated. No distributed-clock, hardware or hard-RSS proof is added.
Returned histories are detached caller-owned JSON values, not deeply read-only
objects. Application code must not concurrently mutate a payload during its capture.

All V1 experimental outputs, wheel, original failure trace and independent reviewer
files were preserved. The bounded local/global probe that found no example in a
small overlapping-register family is retained without claiming a general minimum.
The only modified review-directory file is the author's status README, directing
readers to the unchanged independent report and pending recheck.

Ready for root's new source freeze and `/root/review_systems` independent recheck.
The author ledger `docs/v2-v3-fixes.md` records **implemented, awaiting recheck** and
does not self-close P12-SYS-001. The historical V1 report follows for traceability.

---

# Historical V1 owner report — preserved below

Owner `/root/p12`; batch `20261202-d5305138`; project `20261202-d5305138-P12`.
Only `history-witness--d5305138--p12/` was modified. No Git operation, sibling edit,
subagent dispatch, external publishing or independent self-approval occurred.
The batch root owns source checkpoint commits and remote verification. This report
is **not** an independent review or a remote-save receipt.

## Delivered scope and files

| Area | Concrete files / outcome |
| --- | --- |
| Strict history format | `history_witness/history.py`; event pairing, clock order, unknown/failed/pending conventions, input limits and duplicate-key rejection |
| Specifications | `history_witness/models.py`; CAS register, keyed register with atomic multi-key operations, FIFO queue, set, pure finite extension API |
| Core search | `history_witness/search.py`; iterative DFS, full-state memoization, footprint component proof, global witness merge, three independent budget kinds |
| Replay | `history_witness/replay.py`; separate builtin sequential evaluator, complete coverage/order/digest/result/final-state checks; precise plugin post-state replay |
| CLI / outputs | `history_witness/cli.py`, `io.py`; check/replay/minimize/render/record, hard wall-deadline child isolation, atomic files, path collision errors, stale witness replacement |
| Real capture | `history_witness/record.py`; one-process monotonic thread recorder; locked/racy CAS, queue and set implementations |
| Reduction | `history_witness/reduce.py`; remove full operation event groups, retain original state/events/order, accept only exhausted failures, report incomplete versus 1-minimal |
| Diagrams | `history_witness/render.py`; original accessible SVG intervals, pending dashed extensions, timeout/info diamonds and witness-order labels |
| Independent oracle | `tests/oracle.py`; independent parse + unresolved subset selection + exhaustive permutations + separate contracts; no checker imports |
| Examples and reproducibility | 12 original synthetic JSONL histories plus a working plugin example; scripts for example generation, CLI demo, fair algorithm comparison, PNG rendering and isolated wheel verification |
| Packaging | `pyproject.toml`, MIT license; `artifacts/package/history_witness-1.0.0-py3-none-any.whl` |
| Design / references | `docs/design.md`, `references.md`, `format.md`, `correctness.md`, `extensions.md`, `visual-check.md`, `iterations.md` |

## Actual validation, not plans

Commands were run from this project's directory using Python 3.12.16. `unittest`
was used; pytest was unavailable and not required.

| Command | Actual result | Retained evidence |
| --- | --- | --- |
| Initial V0 unittest discovery before implementation | Import failure, as expected for unimplemented core | `artifacts/v0-red.txt` |
| V0 after core | 6/6 known-answer probes passed | `artifacts/v0-green.txt` |
| `python3 -m unittest discover -s tests -v` | 31 test methods passed; 3.861 seconds in retained run | `artifacts/v1-tests.txt` |
| `python3 scripts/run_demo.py` | 28 actual CLI commands; all expected exit codes; outputs saved and reopened | `artifacts/demo-run.txt`, `artifacts/demo/run-log.json` |
| `python3 scripts/benchmark.py` | All six rows exhausted the same intended failure; counts/memory/time retained | `artifacts/benchmark.csv`, `.json`, `benchmark-run.txt` |
| `node scripts/render_previews.cjs` | Four actual SVG→PNG renderings; all opened with image viewer | `artifacts/*.preview.png`, `preview-render.txt`, `docs/visual-check.md` |
| `python3 -m pip wheel . --no-deps --no-build-isolation --wheel-dir artifacts/package` | Pure Python wheel built | `artifacts/package-build.txt` |
| `python3 scripts/verify_package.py` | Wheel installed into temporary isolated target; check and replay ran outside source cwd, all exit 0 | `artifacts/package-verify.json` |
| Wheel/source comparison | All 11 packaged Python files equal current source, no mismatch | Wheel SHA below |

Wheel SHA-256: `7ec5b1e08a3e22e6669e46d6b0607807ebff047cd518cae15fc7c832d1b282fa`.
No paid services or downloaded runtime dependency was used. PNG previews use the
host's existing sharp; core runtime and SVG export use only Python standard library.

### Semantic evidence

- 128 seeded histories across four models, 48 exhaustive read-result combinations
  across three real-time overlap patterns and 12 original known-answer histories:
  188 cases compared against independent all-permutations oracle in three modes
  (plain DFS, memoized DFS, safe component partitioning). Sixteen seeded histories
  contain eight operations. Every successful result is independently replayed.
- V0 includes pending write observed by a completed read, deletable pending call,
  stale read rejection, double-success CAS rejection, equal-timestamp event ordering
  and atomic two-key torn snapshot rejection. Further tests include unresolved
  dequeue, successful/failed CAS, queue duplicate values/null/empty, boolean versus
  number, complete memo state identity and exact nondeterministic plugin branch.
- Naive projection of the atomic torn-read history onto each key passes; keeping
  its atomic footprint as a single component fails. The explicit test demonstrates
  the unsound partition, not just a comment saying not to do it.
- Actual threads: locked CAS/queue/set each produce linearizable histories; racy
  CAS/queue/set each produce nonlinearizable histories. These are local intentionally
  buggy implementations, not captured production incidents or network experiments.
- State, transition and time caps independently return unknown. A deliberately
  infinite plugin transition is stopped by CLI worker termination. Zero/NaN budgets,
  stale output collision, witness tampering, JSON/XML edge cases and 1,100 sequential
  operations are exercised.
- Every saved success includes the entire history, declared model, hash, exact order,
  completion/deletion choices and final state. Reopening does not need the original
  history path. Plugin examples require the separately available same plugin code.

### Fair local benchmark

Both cases have eight operations and use exactly the same history/model/limits in
all modes (200,000 states, 1,000,000 transitions, 30 seconds). `tracemalloc` measures
Python allocation peak, not full process RSS. Times are one local run, not stable
performance promises.

| Case / mode | Expanded states | Cache hits | Transitions | Peak traced bytes | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeated writes / plain | 13,700 | 0 | 37,478 | 13,756 | 0.735632 |
| Repeated writes / memo | 128 | 321 | 898 | 21,885 | 0.019291 |
| Repeated writes / memo+components | 128 | 321 | 898 | 17,861 | 0.017071 |
| Independent keys / plain | 13,700 | 0 | 37,478 | 18,124 | 1.282183 |
| Independent keys / memo | 128 | 321 | 898 | 29,028 | 0.035650 |
| Independent keys / memo+components | 8 | 0 | 16 | 15,940 | 0.000924 |

The cache memory cost is visible and retained. The results support useful pruning
on these deliberately repeated-path examples only. No Go/Knossos binary was run,
and no performance comparison against those mature tools is claimed. This is an
ordinary systems-tool project (`research:false`), not a new algorithm or a claimed
research quota contribution.

## References and design actually consulted

Read Herlihy/Wing author-hosted paper pages 1–9, especially §2.2 pending completion
and §3.1 locality proof; Porcupine README and model.go's pure model/partition/state
contracts; Knossos README Concepts, crashed-write example, three result statuses,
failure diagnosis and project.clj's EPL license declaration. Also read etcd's v3.7
KV/transaction/Watch API guarantee documentation. Exact links, scope, failed endpoint
attempts and non-reuse of licensed source are in `docs/references.md`.

Read root instructions 0–15, COMMON, P12, S8 and runtime design. Read the original
`codex-designer/SKILL.md` and `references/design-methodology.md`, chose one of four
materially different diagram directions, generated and opened actual previews.
Using-superpowers explicitly directs dispatched subagents to skip its orchestration;
grill-me directs clear authorized work to execute rather than restart an interview.
No browser validation is claimed; the product is CLI plus SVG.

## Material limitation discovered and V3 proposal

**Reduction can erase causal support.** Its exact V1 promise is formal
nonlinearizability of a deletion-only subhistory with identical initial state and
unchanged surviving real-time relations, not a reproducer of the same physical
race. In the captured set lost-update case, the final nonempty snapshot alone is
formally invalid from an empty initial set. The reducer therefore finds that
single-operation subhistory. It preserves timing but loses the explanation for
how values were inserted. This is openly retained in the artifact and prominent
documentation; it is not labeled a causally complete minimal bug.

The strongest V3 next step is dependency-aware reduction: explicit dependencies or
a conservative model-supplied dependency relation, validated transitively; deletion
of dependency closures; a distinct dependency-closed minimality claim; comparisons
against the observed orphan snapshot. Ambiguous concurrent read-from relationships
must not be presented as uniquely inferred. Owner remains responsible for this
change after independent review and for any V2 findings. A second measured direction
is replacing quadratic precedence construction/merge for long histories; do not add
this optimization without equivalence tests and workload evidence.

Other remaining bounds: one trustworthy event order, no automatic distributed
clock reconciliation; worst-case exponential search; input cap of 2,000 operations;
no hard RSS cap; trusted plugin specification correctness; cooperative direct API
versus subprocess CLI wall-time; successful certificate authenticity not signed;
failure rejection samples are not an independently replayable exhaustive proof.
These limits are technical contracts rather than unimplemented promised stubs.

## Handoff

Ready for a V1 source checkpoint and independent review. Recommended review entry:
`README.md`, then pending/partition/reducer semantics and actual CLI commands; inspect
`artifacts/pending-observed.preview.png` and `atomic-torn-read.preview.png` for render
observation. `docs/reviews/README.md` explicitly remains pending. I have not created
or claimed a reviewer identity, review approval, source commit or remote SHA.
