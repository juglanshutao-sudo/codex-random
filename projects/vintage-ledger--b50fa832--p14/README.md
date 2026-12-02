# Vintage Ledger · 旧数重算

Rebuild an old report from the release files available at its cutoff, then trace the change in its total to individual observations. The offline CLI takes CSV snapshots and patches, stores the source bytes in SQLite, and exports both reports with a reconciliation that another analyst can replay.

An accounts clerk gets an updated admissions file for January and February. March's release removed a ticket source and marked one count unknown. April restored a receipt, revised another, introduced parcel receipts and dropped the stall. Which changes explain the extra **$87.75**?

| Observation | March report | April report | Contribution |
|---|---:|---:|---:|
| Hall, January | 100.05 | 103.70 | +3.65 |
| Hall, February | unknown | 90.00 | +90.00 |
| Parcel, February | absent | 12.40 | +12.40 |
| Stall, January | 18.30 | absent from full release | −18.30 |
| **Sum of known receipts** | **118.35** | **206.10** | **+87.75** |

## Try it

Python 3.10+ with its standard SQLite module. No libraries to install, accounts or network access. Run in this directory. Choose a new output directory for each demo.

```sh
python3 demo.py ./worked-example
python3 vintage.py verify ./worked-example/receipts.zip
python3 vintage.py verify ./worked-example/philly.zip
python3 -m unittest -v
```

The demo writes two local ledgers, four normalized Philadelphia Fed CSVs and two portable reports. To check the included results immediately, use `python3 vintage.py verify evidence/philly.zip` or `python3 -m zipfile -l evidence/receipts.zip`. To read the changes without unpacking, run `unzip -p evidence/receipts.zip contributions.csv` if Info-ZIP is installed.

## Use your own data

Start a separate ledger for each table, stable key convention, unit and decimal scale. Choose day (`YYYY-MM-DD`), month (`YYYY-MM`) or quarter (`YYYY-Qn`) independently for release labels and observation periods. The CLI compares inclusive cutoffs at those grains. Scale 2 stores exact cents and rejects amounts requiring finer precision. Trailing zeros beyond the declared scale are accepted.

```sh
python3 vintage.py init receipts.db --unit "USD receipts" --scale 2 --releases day --periods month
python3 vintage.py import receipts.db 2025-04-02 full examples/receipts/april.csv
python3 vintage.py import receipts.db 2025-02-04 full examples/receipts/february.csv
python3 vintage.py import receipts.db 2025-03-06 patch examples/receipts/march.csv
python3 vintage.py releases receipts.db
python3 vintage.py snapshot receipts.db 2025-03-31 2025-01 2025-02
python3 vintage.py report receipts.db 2025-03-06 2025-04-02 2025-01 2025-02 changes.zip
python3 vintage.py verify changes.zip
```

The four literal input columns are shown below. One row per (key, period) per release. UTF-8, with optional BOM. A file containing only the header is valid.

```csv
key,period,op,value
gate,2025-01,set,184.23
gallery,2025-01,null,
annex,2025-02,delete,
```

- `set` records a plain signed decimal, including zero. The numeric input accepts a leading minus. A blank numeric field is invalid.
- `null` records an observation whose amount is explicitly unknown. SUM includes only numeric amounts and reports the number of numeric rows. A cutoff with zero numeric rows has total zero and count zero.
- `patch` leaves unmentioned keys untouched. Its `delete` operation records a tombstone even if the observation never occurred in earlier imports.
- `full` declares the complete contents of this ledger's table. Omission retracts every previously present observation outside the file. An empty full file retracts all present keys. To import a subset, maintain a separate ledger for that fixed coverage or declare a patch.
- A report emits the original row's starting physical line and its source revision. Implicit deletion cites the complete release and a blank line, because the source contains no removal row. Snapshots retain tombstones for inspection. Numeric sums ignore them.

**Correct a conflict.** Identical bytes and import mode for the current edition of the same vintage are an idempotent retry, even if the filename changes. A different file or mode at that vintage stops with the current revision number. Inspect `releases` and the source before explicitly superseding it, e.g. `python3 vintage.py import receipts.db 2025-03-06 patch corrected.csv --replace 3`. The SQL write transaction compares your expected revision against the current head. A concurrent replacement invalidates a stale expectation. Previous source bytes and load timestamps remain available in the archive.

**Reproduce what your team knew.** Vintage labels order publication history. Local revision numbers order imports, which can arrive late. Add `--revision 2` to a snapshot or report to reproduce the state before import 3. Without a pin, all editions recorded when the read transaction begins are eligible. A later full release also retracts keys introduced by a newly backfilled older release.

## What the report proves

The ZIP contains `before.csv`, `after.csv`, `contributions.csv`, `summary.json`, a versioned manifest with the query, and the complete source-file history through the selected local revision. Each row contributes its after amount minus its before amount, taking absent, null and deleted values as zero for this subtraction. Changes between nonnumeric states can therefore have zero contribution. Endpoints with equal value and state are omitted from the change list, even if the cited edition changed. The two snapshots preserve their distinct source references.

The verifier checks the inventory and all SHA-256 digests, rebuilds a fresh database from archived sources, repeats the exact query, and byte-compares every derived CSV and summary. The manifest is unsigned. Independently record the ZIP digest if sender authentication or detection of wholesale replacement matters. Export bundles include every archived input row through the pinned revision, including observations outside the displayed window.

## A real vintage revision

The Federal Reserve Bank of Philadelphia publishes quarterly vintages of real GNP/GDP (ROUTPUT). This example follows just the **2024 Q1 level** from the 2024 Q3 vintage (22,758.8) to the 2024 Q4 vintage (23,053.5), a revision of **+294.7 billion real dollars, seasonally adjusted**. Selecting a single observation keeps the report in GDP level units. Quarterly GDP levels across observations should not be summed as annual output. The release labels preserve quarterly precision. The workbook supplies no exact publication day for these columns. [Philadelphia Fed ROUTPUT data](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/routput)

`examples/philly/excerpt.csv` contains 32 observed workbook cells from eight quarters and four vintages. `#N/A` is represented as explicit null. Each prepared file is complete **only for the eight-quarter excerpt**. The provided cell map and optional check link the normalized data back to the publisher's workbook.

```sh
python3 examples/philly/prepare.py ./new-philly-csv
# Optional, with the exact workbook downloaded separately:
python3 examples/philly/check_workbook.py /path/to/ROUTPUTQvQd.xlsx
```

The publisher updates the workbook at the same URL. The pinned download URL is in `examples/philly/source-url.txt`. The 2026-12-01 download SHA-256 is `f4713b7a4bdf718500b415ca8e0b55b624af1211daeb286a1703b07776003764`. All 32 source addresses and values were checked against this exact workbook in `evidence/source-cells.txt`. The full workbook is excluded. The numerical excerpt is attributed to the Federal Reserve Bank of Philadelphia, Real-Time Data Set for Macroeconomists. Publisher terms apply to source material. The admissions receipts, code and tests are original to this project.

## Audit one observation through every edition

For the 2024 Q1 output level, the Philadelphia Fed's workbook gives 22,768.9, 22,758.8 and 23,053.5 in three successive vintages. Did the report change because a new vintage came out, or because someone corrected an older local import? The `trace` command answers both questions. The example deliberately transposes two digits in a **local** copy of the 2024 Q4 release, backfills 2024 Q3, imports 2025 Q1, then replaces the mistyped file with the workbook value. [Philadelphia Fed ROUTPUT workbook and series documentation](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/routput)

```sh
python3 examples/philly/correction.py ./correction-run
python3 vintage.py trace ./correction-run/philly.sqlite ROUTPUT 2024-Q1 2024-Q4 ./trace.zip --revision 5
python3 vintage.py verify ./trace.zip
python3 -m zipfile -e ./trace.zip ./trace-files
```

The program also creates earlier and later bundles in the new directory. To check the original workbook cells during the run, supply `--workbook /path/to/ROUTPUTQvQd.xlsx` to `correction.py`. The included result can be replayed immediately with `python3 vintage.py verify evidence/philly-trace.zip`.

| Question | Read | What the example shows |
|---|---|---|
| At local revision 5, how did successive publications revise the value? | `publications.csv` | Releases 2024 Q2, Q3 and Q4. Numeric revisions of −10.1 and +294.7 billion real dollars. |
| At a fixed 2024 Q4 publication cutoff, what did the local copy show after each import? | `imports.csv` | Revision 2 shows the mistyped 23,035.5. Backfilling Q3 leaves that value in effect. Q1 2025 falls beyond the cutoff. Revision 5 supersedes edition 2 and corrects the local value by +18.0. |
| Which source supplied the number? | State, revision, vintage, file and physical line in either CSV | The final value cites revision 5, line 6 of the normalized Q4 file. Its corresponding workbook cell is ROUTPUT!ID310. |

Each row includes the triggering edition and the resulting observation's provenance, which may cite an earlier edition. `changed` records a new state or value. `restated` records a new source for the same state and value. `unchanged` means the cited observation carried forward. A numeric revision is calculated only when both successive values are numeric. Missing, null and withdrawn observations therefore produce a blank revision when entering or leaving a numeric state. Both histories include steps with no net change.

A trace bundle archives the inputs through the selected local revision, including vintages beyond the publication cutoff. Verification reconstructs the edition chain and compares every row of both histories to a fresh replay. The archived files retain the same visibility and unsigned-manifest limitations as endpoint reports. The trace decodes each eligible source once and retains one projected row per active vintage. In-order publications take one state transition per edition. Repeated backfills or replacements can require quadratic transitions in the number of vintages.

## Related work and scope

ALFRED's download guide describes an analyst's need to retrieve historically available observations and distinguishes complete vintage columns from new/revised-only files. This supplies the practical basis for requiring the caller to declare which kind of input arrived. [ALFRED download guide](https://alfred.stlouisfed.org/help/downloaddata)

XTDB distinguishes valid time and system time. This ledger preserves the source publication label and the local import sequence separately from the period the statistic measures. The CLI uses the sequence to pin a past import state. [XTDB time model](https://docs.xtdb.com/about/time-in-xtdb.html)

Dolt's primary-key diffs match observations across versions and recognize edits to their values. Here the key is paired with an observation period, and an exact signed SUM contribution plus source coordinates accompanies each semantic change. [Dolt data diffs](https://www.dolthub.com/docs/concepts/dolt/git/diff/)

A ledger supports one homogeneous numeric measure and additive SUM. It cannot infer stable keys, dataset coverage, a change of units, weights, seasonal adjustments or release timing. Cutoffs have no intraday granularity. Parsing replays all eligible source files and holds a release and the selected window in memory. This suits bounded CSV archives. Use a single-observation trace to inspect intervening revisions that cancel in an endpoint total. `ITERATIONS.md` records the replay spike, end-to-end tests and observed limitations.
