# Versioned delivery and restoration inventory

This inventory distinguishes historical delivery claims from current files.
It is bookkeeping and is excluded from the owner source digest to avoid a
recursive hash dependency. Root assigns canonical commit/tree/source bindings.

## Original freeze: V1 1.0.0 (lost local tree)

Owner previously delivered a complete local V0/V1 and reported a 21-file source
manifest whose file SHA-256 was
`e142ee02878cb2825275165000733a2335d36b0950e6a9085855b241e033caf1`.
The environment replacement destroyed the unpushed local project. That digest
is historical identification, not a verification of recovered files. Old logs
have not been regenerated from prose or relabeled as current execution.

| Original 1.0.0 inventory | Recovered 1.0.1 location/status |
|---|---|
| `window_courier/__init__.py`, `__main__.py`, `config.py`, `wire.py`, `protocol.py` | Same paths, restored; version now1.0.1 and some comments/layout differ |
| `faults.py`, `simulation.py`, `oracle.py`, `bundle.py`, `cli.py`, `render.py` | Same package paths, restored; exact replay now also rejects bool/int fact substitutions; non-file inputs rejected |
| `tests/test_protocol.py`, `test_simulation.py`, `test_cli.py` | Restored21 tests; existing tests also cover two input hardening checks |
| `scripts/make_examples.py`, `run_matrix.py`, `reproduce_demo.py`, `render_preview.py` | Restored; matrix refuses overwriting prior results; demo saves stale-ACK bundles as well |
| `examples/payload.bin`, `alias.bin`, `mixed-faults.json`, `wrap-alias.json` | Recreated from deterministic fixtures/rules; added `ack-alias.json` for explicit saved ACK witness |
| `README.md`, `project.json`, `pyproject.toml`, `LICENSE`, `.gitignore` | Restored for1.0.1; category isG, status remains implemented_pending_review |
| `docs/design.md`, `experiment-protocol.md`, `references.md`, `protocol-notes.md` | Restored, new frozen experiment text and actual rereading recorded |
| `docs/iterations.md`, `owner-report.md`, `reviews/README.md` | Restored with explicit recovery history; V2/V3 not fabricated |
| `experiments/v0_serial_alias.py`, `evidence/v0-red.txt` | Script restored; **new run** at `evidence/recovery/v0-red.txt` |
| `evidence/unittest-v1.txt`, `matrix.csv`, `matrix-summary.json` | **New executions** at `evidence/recovery/unittest.txt`, `matrix.csv`, `matrix-summary.json` |
| `evidence/pre-quiescence-fix-matrix.csv`, `pre-quiescence-fix-matrix-summary.json` | Historical pre-fix logs lost; deliberately not reconstructed as purported observations. The corrected semantics and direct test are restored. |
| `evidence/demo/mixed/`, `replayed/`, `alias-negative/`, `alias-replayed/`, `alias-protected/` | **New CLI executions** under `evidence/recovery/demo/`; additional ack-negative/ack-protected/ack-replayed bundles |
| `evidence/demo/transcript.txt`, `summary.json`, `timeline.svg`, `preview.png` | **New generation** under `evidence/recovery/demo/`; PNG actually reopened |
| `evidence/package-install.txt`, `package-smoke.txt` | **New install and outside-source execution** under `evidence/recovery/` |
| `evidence/source-manifest-v1.json` | Old file lost; new file `evidence/recovery/source-manifest.json`, explicitly a different freeze |

## Historical recovered freeze: recovered-v1-1.0.1

All current scientific and functional results are in `evidence/recovery/`.
The owner source manifest includes Python source/tests/scripts, actual example
inputs/rules, pyproject, LICENSE and frozen design/experiment/protocol notes.
Mutable project.json, README reporting, owner/review records, generated logs,
manifests and caches are excluded. This permits evidence and review bookkeeping
to refer to a stable source set without a self-hash loop.

The original owner report is retained unchanged at
`docs/history/owner-recovered-v1-1.0.1.md`. Its then-pending review status is
historical. An independent V1 review subsequently completed with historical
pass, but its raw evidence was lost; the actual reviewer records current
`unable_to_verify` in `docs/reviews/systems-v1.md/.json`. No historical approval
or old immutable identity is used to label the new V3 implementation.

## Current freeze: v3-1.1.0

The owner source mapping is `evidence/v3/source-manifest.json`: 43 package,
test, script, experiment, fixture and frozen technical-document files.
Mutable README, project/owner/iteration/delivery metadata, histories, independent
reviews, generated artifacts and manifests themselves are excluded. Root alone
assigns the canonical commit/tree/source binding; the selected-source owner
hash uses a different inventory and must not be confused with root's digest.

| V3 files / group | Meaning and actual evidence |
|---|---|
| `window_courier/witness.py` | Immutable experiment binding, observable wire guards, exact target predicate, export/edit/execution |
| `window_courier/reduction.py`, `reduction_verify.py` | Bounded deletion, final-neighbor certificate, fresh wire reexecution checker |
| `window_courier/faults.py`, `simulation.py`, `cli.py`, `__init__.py`, `pyproject.toml` | Optional channel selector, five new CLI commands and version1.1.0; protocol/wire/oracle unchanged |
| `tests/test_reducer.py` | 14 new meaningful tests; all21 original tests retained |
| `experiments/v3_tx_retarget.py`, `evidence/v3/tx-retarget-red.txt` | Genuine preimplementation wrong-wire red and actual failed assertion |
| `docs/reducer-design.md`, `reducer-experiment-protocol.md`, `reducer-guide.md` | Frozen design/evaluation and complete command/artifact/limit contract |
| `examples/reducer-data-noisy.json`, `reducer-ack-noisy.json` | Real byte-transfer fault fixtures with removable interventions |
| `scripts/audit_reducer.py` | Independent small reference state model without production imports; exhaustive subsets plus real CLI |
| `evidence/v3/exhaustive/` | First genuine132-subset/147-command audit; report-label ambiguity explained by its README |
| `evidence/v3/exhaustive-final/` | Fresh final132-subset/147-command audit after reporting refinement; unresolved global minimum is null |
| `scripts/reproduce_reduction.py` | Rebuilds34-command persistence, replay, budgets and tamper flow |
| `evidence/v3/demo/` | First genuine workflow and preview; hash-label and clipped-label issues explicitly documented |
| `evidence/v3/workflow/` | Final fresh34-command workflow: original/edited/replayed/clean/unknown/forged bundles, certificates, SVG and opened final PNG |
| `scripts/render_reduction.py` | Reads actual bytes and interventions into comparison PNG; no generated imagery/browser screenshot |
| `evidence/v3/first-reducer-tests.txt` | Preserved failed author expectation before buffered05 ACK behavior was checked and corrected |
| `evidence/v3/unittest.txt`, `matrix/` | Fresh35-test and frozen288-condition results on1.1.0 |
| `evidence/v3/legacy/` | Actual12-command original demo rerun; success, unsafe/protected DATA/ACK, exact replay and SVG |
| `evidence/v3/package-install.txt`, `package-smoke.txt/.json`, `installed-workflow/` | Actual wheel install,11 isolated-cwd subprocesses,311-byte success and installed reducer workflow |
| `evidence/v3/environment.json`, `source-manifest.json`, `artifact-manifest.json` | Current environment, nonrecursive selected-source binding and versioned evidence inventory |
| `README.md`, `project.json`, `docs/owner-report.md`, `iterations.md`, `reviews/README.md` | Current1.1.0 instructions, pending independent review and actual V0/V1/V2/V3 history |

Old V1 negatives and recovery evidence remain untouched. Pre-freeze V3 reports
are distinguished from final evidence; no corrected failure or missing reviewer
log is presented as if it never occurred. Final independent review is required.
No V4 completion is invented.
