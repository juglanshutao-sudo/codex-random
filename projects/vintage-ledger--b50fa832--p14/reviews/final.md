# Independent release check · Vintage Ledger

**PASS** on frozen source `ccdc06c52006641f615717e6a0bdf3ae56200b94`, project `20261201-b50fa832-P14`. Reviewer `/root/release_vintage` ran the normal CLI against a clean exported tree on 2026-12-02 UTC, using CPython 3.12.14 and SQLite 3.53.1. Temporary databases and ZIPs were created outside the project.

| Check | Observed result |
|---|---|
| Regression suite and earlier review | All 14 tests passed, including reverse import order, concurrent import, pinned reports before and after correction, malformed CSV physical lines, rejection of noninteger edition identifiers and rehashed intermediate changes. |
| Documented entry points | The receipts demo regenerated 118.35 and 206.10, with four contributions totaling +87.75. Fresh verification of all three supplied ZIPs reconstructed the receipts report, the +294.7 Philadelphia endpoint report, and the trace with three publications and five local imports. |
| Source data independently read | Opened the pinned Philadelphia Fed workbook using openpyxl 3.1.5. Reading worksheet ROUTPUT, cells IB306 through IE313, matched all 32 excerpt values, including six unavailable cells. Row 310 gave 22,768.9, 22,758.8, 23,053.5 and 23,053.5. Workbook SHA-256 was `f4713b7a4bdf718500b415ca8e0b55b624af1211daeb286a1703b07776003764`. |
| Correction walkthrough | Running the example against that file regenerated both trace archives. The local value at pin 4 came from edition 2, line 6 (23,035.5). Pin 5 superseded that edition with the workbook amount of 23,053.5, line 6, a +18.0 local correction. Adjacent Q3 and Q4 publications differed by +294.7 billion real dollars at the final pin. |
| Fresh independent history | A reviewer-written oracle picked the newest edition at each eligible publication date, then applied those editions in publication order. A seeded sequence (2084) of 23 full and patch imports contained 16 replacements across seven month labels, with explicit nulls, deletions, omitted observations and signed integers. Six revision pins (0, 1, 5, 11, 17, 23) crossed four publication cutoffs (January, March, May and July). All 24 trace ZIPs freshly replayed. Their 282 import/publication rows matched the oracle on state, value, originating edition and source line. |
| Failure and recovery | An unterminated quote after a valid record failed at line 3 with all 23 editions intact. In a copy of the real trace ZIP, changing the local revision from 18.0 to 81.0 and recalculating its manifest hash still failed with `replay disagrees: imports.csv`. |

The main reproducible commands, run from the frozen project, were:

```sh
python3 -m unittest -v
python3 demo.py /tmp/fresh-example
python3 vintage.py verify evidence/receipts.zip
python3 vintage.py verify evidence/philly.zip
python3 vintage.py verify evidence/philly-trace.zip
python3 examples/philly/correction.py /tmp/fresh-correction --workbook /workspace/scratch/vintage-input/routput.xlsx
```

The boundary of this check is an offline, bounded, single-unit ledger and an attributed 32-cell historical excerpt at quarter publication precision. The +18.0 figure belongs to the deliberately mistyped local file. Archive authenticity requires a digest obtained through a trusted channel. No large-archive performance result was established.
