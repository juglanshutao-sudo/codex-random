# Declared-dependency reduction

V3 adds an explicit constrained mode alongside the original formal mode. It does
not change linearizability, the model's initial state, or real-time ordering.

## One useful distinction

The retained real recording `artifacts/demo/set-racy.jsonl` has two successful adds
and a later snapshot that loses one value. Formal one-operation deletion can leave
only the nonempty snapshot, which is itself impossible from the empty initial set.
That formally failing subhistory no longer explains the original lost update.

If the investigator declares that retaining the snapshot requires retaining **both**
adds, the new reducer respects that retention constraint. In the actual V3 run it
keeps all three operations; deleting either add's dependent closure removes the
snapshot too and becomes legal. This declaration is workload knowledge supplied by
the investigator. It is not an inference that the observed value uniquely came from
one write, and the result is not a claim of physical causal replay.

| Mode | Removal unit | Completed minimality label | Exact claim |
| --- | --- | --- | --- |
| No dependency file: `formal` | One operation and its response/info event | `one_minimal` | Every single-operation deletion from the final failed subhistory is linearizable |
| `--dependencies`: `declared_dependencies` | One operation and all its transitive retained dependents | `dependency_closed_one_minimal` | Every single-root dependency-closure deletion from the final failed closed subhistory is linearizable |

Both labels describe a **local** deletion condition. Neither means smallest
cardinality, all-proper-subset minimality, unique cause, or implementation replay.
The failure predicate is not assumed monotone under deletion. The reducer restarts
its search after every accepted deletion, and explicitly refuses global claims.

## Declaration format

A dependency document is separate from the history and bound to its exact canonical
SHA-256. Runnable example: `examples/set-lost-update.dependencies.json`.

```json
{
  "format": "history-witness-dependencies/v1",
  "history_sha256": "the 64-character digest of the complete original history",
  "requires": {
    "snapshot": ["add-a", "add-b"]
  },
  "description": "Investigator-supplied retention constraints for this workload"
}
```

`requires[B]` lists operations A that must be retained whenever B is retained.
Unlisted operation IDs have no prerequisites. In this example, deleting `add-a`
also deletes `snapshot`. Deleting `snapshot` alone does not delete either add.
Transitive requirements are honored, including chains and diamonds.

Cycles are accepted as inseparable retention groups. They do not assert a cycle in
physical causality: these declarations are retention constraints, **not ordering
constraints**. No prerequisite needs to have an earlier recorded timestamp; a
reviewer can request retaining a later diagnostic alongside an earlier operation.
This does not create a linearization edge. Unknown IDs, self-edges, duplicate edges,
non-string IDs, non-array prerequisite lists, duplicate JSON keys, extra top-level
fields, and history-hash mismatches are errors. Input is limited to 2 MiB and 20,000
edges; history's existing 2,000-operation limit remains.

All ID references are checked against the original history. The normalized
declaration is embedded in the report with its own SHA-256. Description text is
included in that binding. The digest identifies the declaration; it is not an
authenticity signature and cannot prove the user's dependencies true.

For a new history, obtain its digest without executing a plugin:

```python
from history_witness.history import read_history
print(read_history("my-history.jsonl").digest)
```

## Full CLI workflow

```bash
# Retain the original formal mode for comparison.
python3 -m history_witness minimize examples/set-lost-update.jsonl \
  --output artifacts/formal.jsonl --report artifacts/formal.report.json

# Supply explicit constraints and persist a reusable reduced declaration.
python3 -m history_witness minimize examples/set-lost-update.jsonl \
  --dependencies examples/set-lost-update.dependencies.json \
  --output artifacts/closed.jsonl --report artifacts/closed.report.json \
  --output-dependencies artifacts/closed.dependencies.json

# Reopen original, reduced history and report. Recheck every claimed final trial.
python3 -m history_witness verify-reduction examples/set-lost-update.jsonl \
  artifacts/closed.jsonl artifacts/closed.report.json \
  --dependencies examples/set-lost-update.dependencies.json \
  --output artifacts/verified.json

# The projected declaration is bound to the reduced history, allowing another run.
python3 -m history_witness minimize artifacts/closed.jsonl \
  --dependencies artifacts/closed.dependencies.json \
  --output artifacts/again.jsonl --report artifacts/again.report.json
```

The original dependency file is intentionally not silently reused for a differently
hashed reduced history. `--output-dependencies` writes its validated projection,
keeping exactly the original declared prerequisites among retained operations.
Closedness guarantees that no retained operation has a missing prerequisite.

The same workflow using the retained V1 **real thread recording**, with full command
stdout/stderr, is reproducible through `python3 scripts/run_dependency_demo.py`.
Its 15 CLI commands exercise both modes, independent rechecking, rerun, failure
rendering, budget unknown/incomplete, stale/invalid declarations and tampered reports.

## Reports and verification

New reports use `history-witness-reduction/v2`. They include:

- Explicit `mode`, `minimality_scope` and `minimality`, plus original/reduced hashes
  and exact retained operation IDs.
- Normalized original `dependencies`, their hash and `projected_dependencies` when
  a declaration is supplied. `closure_preserved` is true only in that mode.
- `trials` with root IDs, all removed IDs, source/candidate hashes and observed
  search results. Roots yielding the same removal closure, as in a cycle, share
  one trial but all their IDs are listed.
- `final_trials` containing each distinct single-root removal closure from the
  final result. Only a complete final pass of linearizable candidates supports a
  completed minimality label.
- `claims_causal_replay:false` and `claims_global_minimum:false` in all modes.

`verify-reduction` checks the report binding, exact original event subsequence and
initial state, declared closure and projected declaration. It reconstructs every
final candidate from the original events and reruns the checker to establish the
failed final history and each successful deletion trial; it does not trust the
report's verdicts as an oracle. `--dependencies` optionally compares the embedded
constraints against a separately supplied original declaration. Omitting it verifies
the embedded declaration's claim, not who authored it.

A completed report that lies about a trial is rejected with exit 3. Verification of
an `incomplete` report checks only its preserved failing (and, when applicable,
closed) subhistory; it does not upgrade or claim its minimality. V1 reduction reports
remain historical evidence; regenerate a V2-format report to use this verifier.
Builtin search itself still has its independent witness replay; this reduction
verifier reuses the checker, parser and constraint implementation. The separate
finite graph/subhistory oracle below is the additional independent test layer.

## Budgets and output behavior

`minimize` and `verify-reduction` support `--max-checks`, `--total-seconds` and the
per-search `--max-states`, `--max-steps`, `--max-seconds`. Limits apply to both
modes. Closure generation checks the reduction deadline; every checker call is
capped by the remaining total time and the per-search cap. CLI checker calls retain
the subprocess wall-time protection. Input loading, declaration validation and
output persistence have their own bounded inputs and are not hard real-time I/O.
Direct Python calls retain the documented cooperative-plugin limitation.

Unknown candidate trials are never accepted as deletions. If the original history
cannot be proved failing, no reduced history is claimed (`not_attempted`). If any
final trial is undecided, the latest proved failing closed result is returned with
`minimality:incomplete`. Exhausting a cap **after the last required trial succeeds**
does not invalidate that already completed proof. Verification similarly returns
`status:unknown, valid:null` rather than a false acceptance when its cap expires.

CLI exit 0 means a completed appropriate minimality claim for `minimize`, or a
verified advertised claim for `verify-reduction`; exit 2 means unknown/incomplete;
exit 3 means invalid input or a disproved report. Reusing an output path when no
reduced failure was established replaces the prior file with an explicit
`history-witness-no-reduced-history/v1` marker; a requested projected declaration
similarly becomes `history-witness-no-dependencies/v1`. An old successful result
cannot silently masquerade as the new unknown run. Input/output collisions are
rejected. The original source history and declaration are never rewritten.

## Independent finite validation

`tests/test_dependencies.py` and `scripts/verify_dependency_matrix.py` enumerate all
64 directed graphs on three IDs, including cycles. For every closed retained subset,
the expected deletion is computed by enumerating all allowed smaller subsets and
choosing their union; it does not traverse the production dependency graph. The
matrix covers 224 closed subsets across graphs and 336 root-removal comparisons.
The eight possible operation subhistories are classified by the independently
written all-permutations oracle. Every final result is closed and failing; every
claimed single-root deletion is independently legal. All 64 reports are reverified.
Full raw matrix: `artifacts/v3/dependency-matrix.json`.

Additional tests cover chains, diamonds, disconnected components, declaration
errors, exact budget boundaries, no-dependency equivalence, unchanged initial state
and surviving real-time relations, persisted projection/reopen/rerun and report
tampering. This is bounded evidence for the implementation and precise local claim;
it is not a theorem that arbitrary user declarations reflect actual causality.
