# P09 V3 owner report — ready for a freshly pinned independent final review

Project `20261202-d5305138-P09`; owner `/root/p09`; category **G**;
version **1.1.0**, owner freeze **v3-1.1.0**, date 2026-12-02.
Status: **implemented_pending_review**. No Git, shared-index edits, changes to
another project, delegation or author self-approval were performed.

## Outcome and review boundary

V3 implements an executable fault-witness reducer with fixed real source bytes,
complete Config binding and exact failure identity. Five new CLI commands
export, edit, reopen/execute, reduce and verify persistent witnesses. Every
candidate actually executes the finite-wire protocol. Whole network copy plans
follow exact wire bytes and their occurrence; they are never silently assigned
to a different packet when deletion changes transmission numbering.

Completed output claims only **1-minimal in the stated single-intervention
removal neighborhood**. All final deletion neighbors must have known non-target
results. Simulation/reduction/verification budget stops remain unknown. The
certificate verifier reexecutes the original and every claimed candidate,
checks actual wire/event/output/stat fingerprints, and audits final coverage.

This is ready for root to pin and send to original reviewer
`/root/review_systems`. Historical V1 pass is preserved in that reviewer's own
systems-v1 files, whose current evidence status is unable_to_verify because
raw review logs were actually lost. That history does not approve V3. No V4
finding/fix/recheck has occurred or been invented.

## Source binding and preserved history

Owner selected-source manifest: `evidence/v3/source-manifest.json`, **43 files**.
SHA-256 under its explicit sorted-JSON mapping method:
`cc39fae274e6cab41c45a6b9ce800e3bb35792800cbc61a3f6c383235a8fe4fa`.

It includes production package, tests, scripts, V0/V3 experiments, actual binary
and fault fixtures, package metadata/license and frozen technical documents.
It excludes mutable README/project/owner/iteration/delivery records, independent
reviews, histories, generated evidence and manifests/caches. No recursive
binding exists. Root's canonical inventory/commit/tree/source digest is separate
and has not been fabricated here. `artifact-manifest.json` inventories the
versioned source/evidence deliverables without mutable review bookkeeping.

The original unpushed1.0.0 loss and fully reexecuted recovery1.0.1 remain in
`evidence/recovery/` and delivery-manifest.md. The previous owner report is
preserved unchanged at `docs/history/owner-recovered-v1-1.0.1.md`. Original V1
unsafe DATA/ACK files remain intact. V1 reviewed historical canonical digest
43482603f8c00feb61078d661a02f343809bf3848edbbc04765e66fd3147771e
binds that old94-file target only, not this V3.

## What changed and why

`witness.py` adds a self-contained JSON carrying actual source bytes, original
manifest/complete decisions, exact target predicate, clean policy and editable
selection. Export first strictly reexecutes the original, then proves that all
wire guards enabled reproduce all decisions/events/bytes/stats. Editing changes
selection only. A named original tx is an intervention ID, never a candidate
matching key. Unmatched guards are reported and have no effect.

`reduction.py` performs deterministic complement deletion, cached selected-set
evaluations and a final single-deletion audit, restarting after any accepted
removal. `reduction_verify.py` separately reexecutes recorded experiments and
checks the final claim without rerunning the search strategy. It verifies
source/Config/predicate bindings, exact candidate results, saved best bundle and
one-neighbor-per-retained-intervention coverage. A hash-consistent fabricated
claim does not substitute for execution.

`faults.py` and `simulation.py` gain only an optional channel selector, mutually
exclusive with ordinary scripts/strict replay. **protocol.py, wire.py, config.py,
oracle.py and bundle.py remain unchanged.** Receiver.receive still gets only
raw bytes and no source length/hash, tx ID, attempt or absolute frame index.
The explicit uint32 epoch/uint16 seq wire, CRC, FIN/duplicate final ACK recovery,
nonreused finite epoch capacity precheck, TTL and full delayed-copy drain remain.

Target failures distinguish byte substitution, length shortfall and length
excess, and additionally bind complete recovered hash/length and first differing
position/bytes. A different substitution cannot replace the original substitution.
A short incomplete prefix cannot stand in for a completed shortfall. Timing may
change while the exact completed erroneous bytes remain fixed.

## Actual red, green and independent small oracle

Before production work, `experiments/v3_tx_retarget.py` actually removed an early
DATA duplicate while retaining an original tx4 loss. Originally tx4 was DATA;
after the edit tx4 was ACK. The same-wire assertion failed with actual exit1.
`evidence/v3/tx-retarget-red.txt` preserves stderr. The green test shows the new
guard follows the intended same DATA to candidate tx3.

`scripts/audit_reducer.py` imports **no product module**. It independently encodes
and checks wire/CRC with struct/zlib, implements finite receiver frontier and
sender window using a sorted-list event model, and exhaustively enumerates
small intervention subsets. Each subset also executes a fresh real CLI process;
all its raw wire decisions, recovered bytes and reconstructed delivery stream
must equal the independently computed result. This author-written independent
oracle is not a substitute for independent human/agent review.

| Final exhaustive case | Actual subsets | Independently observed outcomes | Reduction |
|---|---:|---|---|
| DATA substitution,6 interventions |64|32 correct,32 exact target|6 to1,7 reducer runs,1-minimal|
| ACK shortfall,6 interventions |64|48 correct,16 exact target|6 to2,12 runs,1-minimal|
| ACK with max-time50,2 interventions |4|2 correct,1 target,1 unknown|2 retained,5 runs,unknown|

The bounded neighbor recovers the source bytes but cannot drain old timers by
its immutable time limit. It remains unknown and cannot establish minimality.
The small-instance global-minimum report is null when any subset is unknown;
production never claims global minimum even for fully enumerated small cases.

A useful actual result: original DATA's delayed-current-packet intervention is
unnecessary. With that delay removed, the old duplicate still wins same-tick
event ordering and produces the identical wrong byte at offset4. ACK requires
both stale ACK and current DATA loss; its exact output is0001020308050a0b,
including buffered05, not a generic eight-byte suffix.

## Commands, retained evidence and observed results

All shells used bash/login=false. Python3.12.16, Linux x86_64. These are new
executions on1.1.0; old logs were not copied to impersonate current execution.

| Actual command or operation | Result and retained evidence |
|---|---|
| `python3 experiments/v3_tx_retarget.py` |Expected exit1, wrong-wire falsification; tx-retarget-red.txt|
| `python3 -m unittest discover -s tests -v` |35/35 pass, retained3.090s; unittest.txt. Original21 preserved,14 new semantic/CLI tests.|
| `python3 scripts/run_matrix.py --output evidence/v3/matrix` |288/288 pass,2.789618s; complete matrix rows and new1.1.0 summary.|
| `python3 scripts/audit_reducer.py --output evidence/v3/exhaustive-final` |132 actual subsets,147 CLI processes, all independent wire/output comparisons agree; summary/commands/subset rows and source/best bundles.|
| `python3 scripts/reproduce_reduction.py --output evidence/v3/workflow` |34 new CLI processes: export/edit/save/reopen/run/replay/reduce/fresh verify/inspect/render and invalid/budget/tamper cases; raw transcript/JSON records.|
| `python3 scripts/reproduce_demo.py --output evidence/v3/legacy` |12 actual original workflow commands on1.1.0;513-byte/eight-wrap exact success, unsafe DATA/ACK, protected controls, exact successful/failing replay.|
| `python3 scripts/render_reduction.py evidence/v3/workflow/reduced evidence/v3/workflow/reduction-preview.png` |Generated actual-byte/guard comparison PNG and actually opened it; final labels/payload hex fully visible. SVG exports also retained.|
| `python3 -m pip install --no-deps --no-build-isolation --no-cache-dir --target out/v3-install .` |Built/installed1.1.0, wheel build succeeded; raw package-install.txt.|
| Installed console plus import check in isolated `out/v3-installed-cwd` |11 actual subprocesses; __file__ under installation target, source root absent from explicit PYTHONPATH;311-byte impaired transfer, strict replay and installed edit/run/reduce/verify. package-smoke.txt/.json and installed-workflow bundles retained.|

Final matrix CSV SHA-256:
`bdb4fe746b5c41a636039dd2b2730e00d2cd1cedb3b8800398f6493c951728bf`.
Same deterministic rows as V1 do not mean reused execution: new version/timing
summary and invocation are retained. This is a correctness stress matrix, not
a fair paired RTO-performance study. Tick is simulated time, not real bandwidth.

The CLI evidence rejects altered source/config/error binding, a wrong DATA
whose CRC and outer binding were recomputed, forged executed fingerprints,
missing final-neighbor coverage and unknown relabeled as minimal. It explicitly
keeps zero/one/two-run and insufficient verifier budget as unknown. A clean
edited selection yields not_target; ordinary byte verify succeeds while
witness-run correctly does not claim reproducing the bound failure. Existing
outputs survive rejected collisions.

## Honest development records

The first new tests had one author expectation error about the ACK negative.
Existing V1 bytes/events showed retained buffered05; the expected test bytes
were corrected. Raw failed run remains first-reducer-tests.txt. This was not a
product fix or a manufactured successful baseline.

`evidence/v3/demo/` retains the first genuine34-command workflow. Its summary
misnamed the witness binding hash as source_sha256, and the first preview had a
clipped label. Both are documented there. Final workflow was actually rerun in
`workflow/`; its correct field is witness_binding_sha256 and final PNG was
opened. The earlier exhaustive run remains in `exhaustive/`; its too-broad
minimum-size label was refined and the entire audit rerun in exhaustive-final.
None of these pre-freeze author corrections is counted as independent V4 review.

## Files and reviewer entry points

- README: complete10-command CLI, precise exits, examples and current findings.
- docs/reducer-design.md, reducer-experiment-protocol.md, reducer-guide.md:
  frozen risk/design/evaluation, predicate, guard, budgets and artifact contract.
- docs/references.md: actual primary reading and licensing, now also author PDF
  II.C/III.A–C for three-state tests and minimality; no novel-method claim.
- tests/test_reducer.py: guarded green, exact error types, budgets, certificate
  tamper, immutable binding and separate-process end-to-end behavior.
- evidence/v3/exhaustive-final: independent small reference-model predictions
  versus actual executions. Non-best ephemeral full bundles are checked then
  discarded; raw CLI outputs plus exact bytes/wire/event hashes remain per subset.
- evidence/v3/workflow: review-ready original/best/edited/replayed artifacts,
  honest unknown and intentionally forged negatives, exact command transcript.
- evidence/v3/legacy and recovery: current and historical original functionality.
- docs/iterations.md and delivery-manifest.md: actual staged/versioned history.
- docs/reviews/systems-v1.md/.json: unchanged original reviewer's historical
  pass/current unable_to_verify. reviews/README.md explains new review targets.

## Limits and remaining work

The original protocol remains one fresh isolated session, matching endpoint
configuration, empty starting channel and nonreused finite epochs. Epoch+seq
capacity includes FIN and rejects overflow before sending. It is not an
indefinite finite-seq-only or cross-session safety guarantee. TTL==L arrives;
L+1 expires. CRC models integrity under bit flips, not authentication.

The reducer searches only deletion of whole original copy vectors to one clean
copy at delay_min. Source, Config and individual copy values stay fixed.
Identical raw ACK strings in unsafe mode remain observationally indistinguishable
except by occurrence; no hidden generation correspondence is claimed. Input
and SHA bindings are integrity checks, not signatures; retain an external
original witness/source anchor. All hash-consistent artifacts being replaced
coherently constitute a different experiment, not something internal hashes can
authenticate.

Source limit16MiB, baseline100000 decisions,1024 interventions, max-runs0–10000.
Candidate results are cached in memory. Counts/ticks bound declared simulation
work, not total memory/wall-clock; very large traces plus many candidates are
costly. Fixed RTO, no congestion/bandwidth/real sockets/hardware/browser tests.
The independent reference oracle is deliberately small (<=64-byte source,
seq_bits<=4); exhaustive small results do not prove arbitrary cases.

**Next required action:** root freezes the new canonical source and returns it
to `/root/review_systems` for fresh independent final review. If concrete findings
arrive, this original owner implements fixes and preserves an actual V4 recheck
chain. No approval, Git commit/push or overall batch completion is asserted here.
