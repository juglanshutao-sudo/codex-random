# Batch Balance

A read-only reconciliation CLI for a bookkeeper with one bank CSV and one export of signed ledger postings. It finds exact groups, prevents a posting from explaining two deposits, and shows when several whole allocations fit. A match represents a hypothesis to check against settlement records.

## Try it

Use Python 3.12.14, the verified environment. Everything runs locally using the standard library. From this directory, choose a fresh output path for each run.

```sh
python3 -B batch_balance.py sample/bank.csv sample/ledger.csv --out /tmp/festival-review
python3 -B batch_balance.py sample/bank.csv sample/ledger.csv --locks sample/lock.csv --out /tmp/festival-pinned
python3 -B batch_balance.py --help
python3 -B verify.py
```

[Open the sample decision sheet](evidence/sample-review/decisions.csv) · [Compare whole-component witnesses](evidence/sample-review/witnesses.csv) · [Inspect the machine-readable report](evidence/sample-review/review.json).

The sample models a fictional arts co-op settling festival card sales. All IDs, dates and amounts were written for this fixture. The first run allocates seven of eight bank lines under every optimum. Five lines have a forced posting group, two can exchange east and west kiosk postings, and the remaining €35 deposit has no exact eligible group. For DEP-31 the €100.50 gross and −€0.50 processor fee join to the €100.00 deposit. The linked rows show the two postings landed two and one days before the deposit.

Read the primary and alternative rows together in the kiosk component. If processor records identify the west kiosk for DEP-21, the supplied lock pins that group and makes the east kiosk forced for DEP-22. Save the pinned report alongside the original review. The lock in this example simulates an operator decision supported by a separate record. [Pinned run](evidence/pinned-review/decisions.csv)

## Record a reviewed witness

Suppose the co-op has checked the processor's close reports and confirms the **entire second component** in `alternative-1`: DEP-21 belongs to the west kiosk and DEP-22 to the east. Use the component and witness labels printed in `witnesses.csv`. The command checks the normalized source rows, rebuilds the saved review using its recorded settings, and verifies that the chosen groups replay before writing a decision.

```sh
python3 -B export_locks.py /tmp/festival-review/review.json sample/bank.csv sample/ledger.csv --component 2 --witness alternative-1 --out /tmp/festival-decision
python3 -B batch_balance.py sample/bank.csv sample/ledger.csv --locks /tmp/festival-decision/locks.csv --out /tmp/festival-replay
```

The example uses default settings. For a customized review, pass the exact `replay_flags` array from `receipt.json` to the second command. The replay locks both €72 kiosk assignments. The earlier single-row pinning example records a different operator decision: evidence for one bank line lets the solver infer the other. Confirm every link before selecting a whole-component witness.

The export keeps earlier pins and adds one pin per nonempty selected posting group. A chosen empty group is recorded in the receipt and verified to remain unmatched on replay. A decision with no nonempty groups can produce a header-only lock file. Later choices can use the replay's `review.json`. Each new report can have different component numbers. Always use the witness labels from the specific review passed to the command.

Changed IDs, dates, amounts, accounts or currencies reject the export. Row reordering, equivalent accepted decimal notation and ignored columns such as memo leave the normalized source records unchanged. A modified allocation or incomplete selected component gets a diagnostic. Other independent components can still be under review. Exit 2 leaves the target directory uncreated on validation failure. The receipt records SHA-256 hashes of the canonical report and normalized sources, plus the selected mapping, retained pins and replay statuses. Those hashes bind the decision to its inputs. Accounting provenance still comes from the operator's independent records.

[Exported locks](evidence/witness-decision/locks.csv) · [Decision receipt](evidence/witness-decision/receipt.json) · [Replayed decision sheet](evidence/witness-replay/decisions.csv)

## Data and options

Bank and ledger CSVs need UTF-8, a header, and the columns `id,date,amount,account,currency`. Extra columns such as memo are ignored. Use stable, unique IDs inside each file, literal account IDs, uppercase three-letter currency labels, ISO calendar dates and signed decimal amounts without separators. Fees, refunds and debits retain their sign. A nonempty zero-net group can explain zero; an empty group always means unassigned. Prepare both exports with consistent signs, account labels and settlement units before running.

| Option | Default | Scope |
|---|---:|---|
| `--window DAYS` | 3 | Absolute posting-to-bank date distance, inclusive in either direction |
| `--max-group N` | 3 | Maximum number of distinct postings per statement |
| `--default-scale N` | 2 | Decimal places when a currency lacks an override |
| `--scale JPY=0` | none | Repeatable currency scale, from zero to nine decimals |
| `--combination-budget N` | 50,000 | Subsets checked independently for each unlocked statement |
| `--search-budget N` | 100,000 | Allocation choices attempted per conflict component, shared by optimization and ambiguity proofs |
| `--locks FILE` | none | Columns `bank_id,posting_id`, one row per posting in a fully pinned group |
| `--out DIR` | required | A new directory for the three output files |

Decimal values are converted to exact integer minor units. Excess precision gets a diagnostic, including trailing extra zeros. A lock must sum to the target, meet the same constraints and reserve each posting at most once. Repeated, missing or conflicting IDs fail validation. The command writes a new review directory after all three outputs are ready.

## Reading a decision

| Status | Meaning within the configured bounds |
|---|---|
| `locked` | The supplied decision fixed the group before solving |
| `forced` | Every optimal allocation assigns this same nonempty group |
| `ambiguous` | Two witnessed, equally optimal allocations give this bank different groups or different matched/unmatched outcomes |
| `unmatched` | Every optimum leaves this bank unallocated; exact local groups can still exist |
| `incomplete` | The search budget left this bank’s classification open |

`decisions.csv` exports the primary proposal for each bank. `witnesses.csv` includes full assignments within each interacting component and gives each linked posting’s signed amount, date and day offset. The display CSVs prefix spreadsheet-active IDs and accounts with an apostrophe. An existing leading apostrophe is doubled, so `-01` and `'-01` remain distinguishable as `'-01` and `''-01` in CSV text. Exported lock CSVs carry the `id_encoding=apostrophe-v1` column for reversible decoding. Plain manually authored two-column lock files use raw IDs. The JSON retains the original values, all source rows used by the solver, enumeration counts and primary residual totals by account and currency. In a tied component an alternate witness can change which ledger items stay unused. Compare one complete witness at a time.

Exit **0** means every bank’s status has been proved, including ambiguous or unmatched statuses. Exit **3** returns review files with incomplete proofs. Exit **2** reports an invalid input, option or output path. A forced assignment can coexist with incomplete results in another component. `matched_lower` is achieved by the primary proposal. `matched_upper` is a ceiling across components. Equal bounds can settle the count while individual assignments still need proof. [Capped run](evidence/capped-review/review.json)

## Method and limits

1. Reserve valid pins. Partition remaining postings by account and currency and apply the inclusive date window.
2. Traverse one- through N-posting combinations in stable ID order. Keep signed exact sums. A truncated line retains links to **every** eligible posting, since an unchecked group might conflict with its neighbor.
3. Connect statements sharing a possible posting ID. Search each independent component for the largest number of matched statements. A feasible solution with every bank assigned immediately proves maximal cardinality. Otherwise, branch-and-bound prunes a partial assignment when even assigning all remaining lines cannot beat the best score.
4. For each line with candidates in a fully optimized component, forbid its primary group (including the empty group) and seek an allocation with the same score. A witness proves ambiguity. Exhausting the alternatives proves the original assignment forced or unmatched. Exhausting the step budget leaves that line incomplete.

The objective gives a €1 bank line and a €1,000 bank line equal weight. It does not prefer fewer postings, smaller date gaps, larger gross amounts or memo similarity. A unique optimum can still be coincidental. Use direct payout references when available. Missing rows, split accounts, foreign-exchange conversions, many-bank-to-one-ledger transfers, currency tolerance and date-time settlement cutoffs require separate handling. The date window and group limit define the question even on a complete run. Enlarging them can change a result. Dense sets of equal-value postings grow combinatorially. Budgets measure discrete operations and do not enforce a wall-clock or memory limit.

## Workflow references and attribution

- The GnuCash import manual describes candidate selection, recommendations and manual overrides. Batch Balance exposes a whole-component alternative and lets a reviewer pin a fully verified group in a second run. [GnuCash 5, Importing Transactions from Files](https://www.gnucash.org/docs/v5/C/gnucash-manual/trans-import.html)
- Dynamics 365 Finance documents a first-match default and an option requiring manual review for several amount matches. In the sample, equal-value kiosk closes yield two optimal mappings and keep both deposits flagged for review. [Microsoft, Bank reconciliation matching rules](https://learn.microsoft.com/en-us/dynamics365/finance/cash-bank-management/set-up-bank-reconciliation-matching-rules)
- Adyen documents comparing batch settlements against bank statements, accounting for fees and tracing settlement differences. The sample reproduces signed fee netting and a delay beyond the chosen window. Batch Balance relies on normalized exports and cannot establish why a settlement was late. [Adyen, Batch-level reconciliation](https://docs.adyen.com/reporting/settlement-reconciliation/batch-level/)
- Business Central’s matching API describes relationship types and date, amount and text criteria. This CLI implements one bank to several postings with exact sums and constrained dates. [Microsoft, Match Bank Rec. Lines](https://learn.microsoft.com/en-us/dynamics365/business-central/application/base-application/codeunit/microsoft.bank.reconciliation.match-bank-rec.-lines)
- hledger’s import documentation covers overlapping statement exports and manual corrections. Stable unique IDs are an input contract here. Duplicate IDs inside an export receive a diagnostic. Independently exported rows with new IDs require upstream deduplication. [hledger import command](https://github.com/hledgerorg/hledger/blob/main/hledger/Hledger/Cli/Commands/Import.md)

Reference observations recorded on 2026-12-01. These publications document the accounting workflow. They provide no comparative benchmark or validation of this solver. The source code, synthetic fixtures, and generated evidence in this directory use the [MIT license](LICENSE). Product names and external manuals belong to their respective owners.

## Reproduction

Run `python3 -B verify.py` for byte-for-byte sample reproduction, row-order invariance, both budget paths, lock handling, exact decimal and currency/date checks, direct acceptance cases, the separate ledger-to-bank oracle, the CSV escaping regression, and source-checked decision export and replay. See the [iteration record](ITERATIONS.md), [V0 raw experiment](evidence/v0.json) and [per-seed oracle results](evidence/oracle-trials.json).
