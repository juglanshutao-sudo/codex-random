# Independent V1 acceptance review · Vintage Ledger

**Pass.** Backfilled releases, a superseded patch, incomplete input, explicit deletion, implicit omission and pinned reports all produced the expected values and revisions. Both shipped archives replayed. No blocking issue observed.

Reviewer `/root/r_systems` · project `20261201-b50fa832-P14` · 2026-12-01 18:57–18:59 UTC · Linux x86_64, CPython 3.12.14, SQLite 3.53.1. Tested a private copy of `projects/vintage-ledger--b50fa832--p14` at `88c34b0aa3b066c88eef92f59bccbb05f2ff34b2`. `ledger.py` SHA-256 `0a91a445c8ba8912df2cabc64d5c4d2f8a80b900e90c3836da02d745be6842ff`, `vintage.py` SHA-256 `98f84307fa5c7d9a829dd0d58858dd39044e365e0fc6a2d50c6ebe9194ea8183`.

| Acceptance item | Observed result |
|---|---|
| Reproduce examples | Pass. The 8 supplied tests passed. The demo regenerated changes of 87.75 and 294.7. Both prebuilt bundles verified in fresh temporary databases. The included workbook checker matched all 32 excerpt cells against the pinned local XLSX. |
| Independent as-of query | Pass. Imported the April, March, and February releases in reverse publication order. At local revision 2, the Feb 28 snapshot was empty. At revision 3, the March snapshot contained a null, a value and an explicit delete. April cited its own file for omitted numeric and null rows and retained March's explicit tombstone for `t`. |
| Failed release and recovery | Pass. A replacement contained one valid row followed by an overprecision amount on physical line 3. The CLI returned 1, reported line 3, and `releases` still listed three editions. The corrected replacement created revision 4. A conflicting stale replacement failed, while an identical retry returned `unchanged revision 4`. |
| Historical source revision, reconciliation and replay | Pass. The March→April delta at pin 3 was −8.13. Pin 4 gave 0.00 after correction. Both reports included the disappearance of the null with zero contribution. `verify` independently rebuilt both. Replacing one source cent and updating both the inventory and edition hash while leaving the derived data intact caused exit 1, `vintage: replay disagrees: before.csv`. |

## Reproduce

```sh
python3 -m unittest -v
python3 demo.py ./worked
python3 vintage.py verify evidence/philly.zip
python3 vintage.py verify evidence/receipts.zip
python3 examples/philly/prepare.py ./prepared
python3 examples/philly/check_workbook.py /workspace/scratch/vintage-input/routput.xlsx
```

The real workbook's SHA-256 was `f4713b7a4bdf718500b415ca8e0b55b624af1211daeb286a1703b07776003764`. The independent test used day-grained releases, quarter-grained observations and scale 2. Every file had the exact first line `key,period,op,value`. All periods below were `2025-Q1`.

| Import order | Vintage, mode, source | Rows in source order |
|---|---|---|
| 1 | 2025-04-01, full, `void.csv` | header only |
| 2 | 2025-03-01, patch, `x.csv` | `t` delete, `m` set 8.13 |
| 3 | 2025-02-01, full, `old.csv` | `m` set −2.25, `k` null |
| rejected | 2025-03-01, patch, `bad.csv`, `--replace 2` | `m` set 1.00, `k` set 1.234 |
| 4 | 2025-03-01, patch, `y.csv`, `--replace 2` | `m` set 0.00 |

```sh
python3 vintage.py init l.db --unit pounds --scale 2 --releases day --periods quarter
python3 vintage.py import l.db 2025-04-01 full void.csv
python3 vintage.py import l.db 2025-03-01 patch x.csv
python3 vintage.py import l.db 2025-02-01 full old.csv
python3 vintage.py import l.db 2025-03-01 patch bad.csv --replace 2
python3 vintage.py releases l.db
python3 vintage.py import l.db 2025-03-01 patch y.csv --replace 2
python3 vintage.py snapshot l.db 2025-04-01 2025-Q1 2025-Q1 --revision 3
python3 vintage.py report l.db 2025-03-01 2025-04-01 2025-Q1 2025-Q1 r3.zip --revision 3
python3 vintage.py verify r3.zip
```

```text
vintage: CSV line 3: '1.234' needs more than 2 decimal places
k,2025-Q1,omitted,,1,2025-04-01,void.csv,
m,2025-Q1,omitted,,1,2025-04-01,void.csv,
t,2025-Q1,delete,,2,2025-03-01,x.csv,2
Verified hashes and replayed revision 3; difference -8.13
Verified hashes and replayed revision 4; difference 0.00
```

Independent test automation at `/tmp/systems-review.sLEbNA/p14_probe.py`. The reproduction used local CSV files, SQLite and the specific workbook edition above. Sender authentication and a re-signed wholesale replacement sit outside this unsigned report format's stated scope.
