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

## Current freeze: recovered-v1-1.0.1

All current scientific and functional results are in `evidence/recovery/`.
The owner source manifest includes Python source/tests/scripts, actual example
inputs/rules, pyproject, LICENSE and frozen design/experiment/protocol notes.
Mutable project.json, README reporting, owner/review records, generated logs,
manifests and caches are excluded. This permits evidence and review bookkeeping
to refer to a stable source set without a self-hash loop.

Actual outcomes, exact commands and limitations are in owner-report.md. No
independent review has yet approved this new freeze. No old immutable source
identity is reused to label the reconstructed implementation.
