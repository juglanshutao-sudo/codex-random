# Author correction / deepening ledger

## P12-SYS-001 — correction implemented, independent recheck pending

- Source finding: `docs/reviews/systems-v1.md` and `.json`, reviewer
  `/root/review_systems`, severity Important, original status open. Those files and
  every original independent evidence file are unchanged.
- Root cause: mutable caller containers were stored directly in meta/invoke/ok
  records, and a returned History referenced the same events.
- Change: `history.snapshot_json` validates strict JSON then makes a detached JSON
  value copy; Recorder uses it at initial/event boundaries, stores private events,
  and copies under the event lock for `history()` and the `events` view. A captured
  invocation still precedes the measured function. The original returned result
  retains identity; invalid response JSON becomes `info` plus a capture exception.
- Regression evidence: six new tests initially failed, then passed, covering exact
  reviewer request reuse, nested initial/result, function-time nested request reuse,
  separate history isolation, concurrent snapshot prefixes and invalid capture.
  `artifacts/v2/recorder-red.txt` and `recorder-green.txt` retain the actual runs.
- Exact independent probe: executed unchanged both before and after the correction
  using its `--code . --out NEW_DIRECTORY` options. Original independent files were
  not overwritten. Before: original defect assertion passes. After: script saves
  identical records/digests and legal before/after results, then exits 1 because its
  final assertion still expects the old defect. `probe-recheck-summary.json`
  explicitly explains that exit and independently asserts the saved fixed facts.
- New evidence: `artifacts/v2/original-probe-before-fix/`,
  `artifacts/v2/original-probe-after-fix/`, `artifacts/v2/probe-recheck-summary.json`.
- Closure: **not self-closed**. The same independent reviewer must recheck the new
  fixed source target. This ledger records author implementation and validation.

## V3 — dependency closure reduction implemented

- Observed starting gap: V1's real set race reduces formally to a producerless
  snapshot. Full V1 recording/reduction files remain intact.
- Concrete new behavior: user-declared `requires` edges, exact history binding,
  relation validation, transitive dependent removal, cycles as retention groups,
  normalized and projected declarations, deterministic root-group trial ordering,
  explicit local guarantee and bounded reconstruction/reverification command.
- Kept distinctions: original formal mode still yields `one_minimal`; declared mode
  uses `dependency_closed_one_minimal`; unknown cannot justify deletion or a
  minimality claim. Neither claims causal replay, unique read-from or global minimum.
- Actual comparison: the old set recording reduces 3→1 in formal mode; under the
  explicit snapshot-requires-both-adds declaration, it stays 3→3 and every final
  dependency-closure deletion is proved legal. Saved outputs reopen and repeated
  reduction has the same digest. Raw command stdout/stderr retained for 15 CLI runs.
- Independent test method: truth-table enumeration of allowed retained subsets
  gives expected closures without the production graph traversal; all 64 directed
  three-node graphs, 224 closed subsets and 336 root removals agree. Separate
  permutation oracle checks every possible operation subhistory; every final
  minimality claim has all its root deletions independently checked. This is author
  test implementation, not a replacement for independent agent review.
- New code: `dependencies.py`, extended `reduce.py` and CLI; format/algorithm details
  in `dependencies.md`; tests and reproducible demo/matrix scripts accompany them.
- Review status: implementation and local validation complete; independent recheck
  pending. No claim of final release approval or new remote commit is made here.
