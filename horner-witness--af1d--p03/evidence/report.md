# Horner Witness results

**Refuted on declared grid.** 183 of 209 primary rows met both accuracy targets (87.6%, required 80%). The 160-digit result differed from correctly rounded exact truth on 9 of 480 main-grid rows.

A qualifying row improves the absolute error by at least 100×, strictly improves on ordinary evaluation and keeps compensated relative error below one part per million. A sign failure includes returning zero for a nonzero answer.

| Family and coefficient condition | Rows | Qualifying | Exact ordinary | Equal errors | Sign failures, ordinary | Sign failures, compensated | Decimal mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|
| main, low | 22 | 0 | 22 | 22 | 0 | 0 | 0 |
| main, primary range | 209 | 183 | 26 | 26 | 55 | 0 | 0 |
| main, severe | 249 | 29 | 0 | 1 | 128 | 126 | 9 |
| positive, low | 480 | 5 | 40 | 307 | 0 | 0 | 0 |
| root, undefined | 4 | 0 | 4 | 4 | 0 | 0 | 0 |
| shifted, low | 16 | 0 | 16 | 16 | 0 | 0 | 0 |
| shifted, primary range | 198 | 198 | 0 | 0 | 57 | 0 | 0 |
| shifted, severe | 266 | 24 | 0 | 1 | 133 | 141 | 2 |

The primary condition interval includes both endpoints, 10⁸ and 10²⁴. Lower and higher finite values fall in the low and severe groups. Exact-root controls have undefined relative error and condition number.

| Main degree in primary range | Qualifying / tested |
|---:|---:|
| 4 | 72 / 98 |
| 7 | 60 / 60 |
| 10 | 32 / 32 |
| 13 | 19 / 19 |
