# Iteration record

## V0 · Does exclusive allocation change the decision?

**Goal.** Challenge the locally plausible grouping of €60 and €40 into €100. Independently check a repeated €60 posting and a deposit net of a negative fee.

**Change and test.** A standalone probe enumerates exact groups, compares a deterministic greedy policy favoring multi-posting explanations, and independently enumerates the Cartesian product of all per-line choices with disjointness checks. Run `python3 -B evidence/v0_probe.py`; [source](evidence/v0_probe.py) and [raw results](evidence/v0.json).

**Observed.** Greedy allocates A to x+y and strands B in the initial case. The only two-line optimum is A→z, B→x. Adding w yields four optimal assignments. The signed €100.50 and −€0.50 case has one exact group. This counterexample demonstrates a failure of this particular greedy order. Other orders can find the optimum by chance.

**Remaining.** V0 operates on integer literals and enumerates everything. It cannot express date eligibility, pins, bounded proofs or reviewable settlement exports.

## V1 · Can a reviewer use the allocation and audit its bounds?

**Change.** Added validated fixed-point CSV inputs, pins, deterministic subset enumeration, conflict components, bounded optimization and per-bank alternative searches. Plain CSV and JSON retain the primary and alternate component witnesses, signed links and dates. The synthetic festival month contains accounts, fee/refund lines, duplicates in value and an unmatched transaction.

**Workflow test.** The following commands reproduce the three archived reviews in fresh directories.

```sh
python3 -B batch_balance.py sample/bank.csv sample/ledger.csv --out /tmp/bb-v1-normal
python3 -B batch_balance.py sample/bank.csv sample/ledger.csv --locks sample/lock.csv --out /tmp/bb-v1-pin
python3 -B batch_balance.py sample/bank.csv sample/ledger.csv --combination-budget 1 --out /tmp/bb-v1-cap
```

The final command deliberately exits 3. The original run classified seven of eight bank rows as matched under the primary, including two ambiguous kiosk assignments. A simulated documented kiosk pin leaves seven matched and resolves the second kiosk. The capped run found a feasible three, bounded the optimum above by seven, and marked six statements incomplete. The unmatched out-of-window/other-book candidate row and the forced US posting remained classifiable. [Original](evidence/sample-review/review.json) · [Pinned](evidence/pinned-review/review.json) · [Capped](evidence/capped-review/review.json)

**Oracle test.** The independent test assigns each ledger ID to a bank bin or idle and rejects bins violating scope or sum. It never calls the solver’s subset generation or optimizer. It retains all maximizing assignments and checks the reported optimum, primary witness, every bank status, and every ambiguity witness inserted into the whole allocation. Seeds 0–159 vary account, currency and dates; seeds 160–223 deliberately share account, currency and date to increase collisions. All 224 cases matched the oracle, with 35 nonunique instances. Across 432 tested bank lines, 322 were unmatched, 62 forced and 48 ambiguous. The generator covers up to three bank lines and five postings; it provides a finite check, not a proof for every input size. [Per-trial evidence](evidence/oracle-trials.json)

**Remaining at handoff.** The review exports support evidence-backed pins, but a user must manually transcribe posting IDs from a chosen witness to create a lock CSV. Turning a reviewed witness into a replayable choice with a source check would close a concrete manual-review gap. Independent review is pending.

## V2 · Preserve identity on the exported witness sheet

**Finding.** The independent review supplied a pair of distinct posting IDs, `-01` and `'-01`, which both appeared as `'-01` in V1 display CSVs. Re-running its probe reproduced the assertion failure. The JSON retained both IDs, but the witness CSV concealed the swap. [Recorded independent review](reviews/review_tools/report.md)

**Change.** Existing initial apostrophes now also receive the protective prefix. The CSV representations are unique for all accepted IDs, including those with multiple initial apostrophes. The same encoding covers bank IDs, posting IDs, changed-bank labels and accounts. JSON retains raw values.

**Test and result.** Ran `python3 -B reviews/review_tools/probe.py`. All 35 independent powerset cases passed and the formerly failing fixture produced two distinct witness IDs. The CLI regression in `tests/decision.py` challenges paired formula-like and apostrophe-prefixed bank, posting and account fields on both decision and witness sheets. [Re-run output excerpt](evidence/id-regression.txt)

**Remaining.** A reviewer still had to transfer a chosen assignment from a display CSV to raw lock IDs by hand. The new display encoding preserved identity but made reliable manual copying especially important.

## V3 · Export a reviewed decision and replay it

**Reference gap.** GnuCash’s Match Picker lets operators override a recommendation. In V1 the CLI could display an alternative and accept individual locks, but the two actions were disconnected. The independent review’s CSV identity example also exposed the danger of manually copying display strings into a raw-ID workflow.

**Change.** `export_locks.py` takes an explicit component/witness and both inputs. It compares normalized accounting rows, reproduces the complete saved report under its original settings, reserves all nonempty chosen groups while retaining existing pins, and independently reruns allocation with those pins before export. The decision contains a reversible ID-encoded lock CSV plus a receipt with normalized source and review hashes, exact selected rows and replay options. A selected component with unfinished classifications requires a fresh review.

**Workflow result.** The documented festival run selected component 2, alternative-1. Its two emitted pins map the west kiosk to DEP-21 and the east kiosk to DEP-22. Replaying the file produced a complete 7/8 review, two locked kiosk rows, zero ambiguous rows and the same €35 bank residual. The CLI source-check regression rejects a €0.01 modification to an unused posting and an edited witness, accepts a memo-only edit, rejects a capped component, preserves previous pins on a later decision and checks a witness where one bank stays unmatched. The collision fixture also travels through export and replay with both original IDs preserved. [Receipt](evidence/witness-decision/receipt.json) · [Replay](evidence/witness-replay/review.json)

**Reproduction.** Run `python3 -B verify.py` and `python3 -B reviews/review_tools/probe.py`. Separate replay and original sample reports are retained for inspection. The selection proves consistency with these normalized inputs and constraints. An operator must still identify the actual source of a settlement. Independent final retest is pending.
