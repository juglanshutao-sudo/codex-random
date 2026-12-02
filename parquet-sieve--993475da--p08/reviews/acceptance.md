# Independent acceptance · Parquet Sieve

**Reviewer** `/root/practical_review`, independent of the P08 author. Frozen V1 `0c154849177909bc8be1d1d493b33be4494a9ef7`, 2026-12-01 UTC. **Outcome: pruning evidence accepted on the exercised corpus; CLI changes requested.**

The DuckDB discussion requests access by row group. The Arrow issue discusses the relationship between pruning and local ordering. I reviewed the cited requests, the Parquet logical sort-order reference and DuckDB's projection/filter explanation, then inspected predicate binding, metadata decisions, row-group scanning, serialization and tests. The user-facing workflow should identify concrete skippable groups and let a reader reproduce the counts. [DuckDB request](https://github.com/duckdb/duckdb/discussions/5814) · [Arrow issue](https://github.com/apache/arrow-rs/issues/1191) · [logical types](https://parquet.apache.org/docs/file-format/types/logicaltypes/) · [DuckDB example](https://duckdb.org/2021/06/25/querying-parquet)

## Fresh execution

Used `/tmp/lab993-arrow/bin/python -B` in the project. All 4 tests passed in 1.162s. Ran the real `sieve.py FILE --where meter ge 120 --where meter lt 135 --verify --json` entry point separately on each supplied file. Wrote stdout to JSON on disk, reread it with the standard library and compared every reported group count and skip decision to a separate unfiltered `ParquetFile.read_row_group(i).to_pylist()` traversal using Python integer comparisons.

| File | Per-group true row counts | Groups skipped | Wrongly skipped rows |
|---|---|---:|---:|
| Sorted | 0,0,0,8,7,0,0,0 | 6/8 | 0 |
| Shuffled | 2,4,4,1,1,1,1,1 | 0/8 | 0 |
| Statistics disabled | 0,0,0,8,7,0,0,0 | 0/8 | 0 |

The sorted estimate was 5,343 compressed column bytes for the 192 skipped rows. The statless report retained six groups with no matches.

For a new 12-row fixture, floating rows were grouped as [4,null,NaN,4], [null,null,null,null], [−10,−3,0,null]. A second integer column was [0,1,2,2, 0,0,1,1, 2,2,2,2]. A third column contained lists. Wrote the file twice, with and without statistics. ANDed each float predicate with integer ≥1. Python comparisons on those input arrays yielded `ne 4` counts [1,0,3], `is-nan` [1,0,0], and `is-null` [1,2,1]. All six saved JSON reports agreed. All had zero wrongly skipped rows. A real NaN satisfied ne 4 in the first group even though its non-null numeric bounds are both 4.

Testing both files, list-valued input, NaN as a comparison literal, nonnumeric integer text and an unknown column each exited 2 with diagnostics and empty stdout. The full reviewer fixture and procedure were run from `/tmp/lab993-pr-review/r08.py`.

## Findings and closure

1. **Valid literals are consumed by the option parser.** On the new file, `--where f gt -1e1 --verify --json` returned 2, “unrecognized arguments: -1e1”. Direct Arrow casting of the same text produced −10.0. The equivalent `--where f gt -10.0` returned 0 with four matches. Text predicates have the same practical problem: `--where sector eq --missing` returned 2, so a literal string starting with two hyphens cannot be queried in that form. Close when a documented CLI representation can express supported literals unambiguously, including scientific notation and dash-prefixed strings, with an independent matching-row check.
2. **Opportunity to explain contradictions.** On the three-group statless fixture, `--where id gt 5 --where id le 5` kept 3/3 groups; full scan returned [0,0,0]. This is conservative and costs three avoidable reads. If implementing stronger compound pruning, show that a contradiction excludes every group without statistics and retain control tests for finite floats, NaNs and nulls. This item is separate from the release-quality CLI issue.

## Final independent acceptance · V3

**Revision `8f6e009fb` | reviewer `/root/practical_review` | ACCEPT.** Replayed the original statless file. The public CLI accepted `--where f gt -1e1` and found four rows. The contradictory integer pair `id gt 5` and `id le 5` skipped 3/3 groups, 12 rows and an estimated 535 compressed column bytes. Its unfiltered scan returned zero matches.

Built a second physical file without statistics, containing three four-row groups, nulls, NaNs, ±infinity, signed zero, repeated integer values, and text equal to actual command-line option names. Reopened each CLI JSON report and compared the results to Python row predicates over the original data. Literal text comparisons for `--missing`, `--json` and `--where` returned per-group counts [2,1,1], [1,2,1] and [1,1,2] respectively. The satisfiable NaN conjunction (`is-nan` and `ne -1e1`) yielded [0,1,1]. Contradictory signed-zero equality/inequality and the open integer interval (2,3) each excluded all three groups. Cross-column controls yielded [1,1,1] and [0,0,1]. Every report showed zero wrongly skipped rows. All seven tests passed in 3.339 s. Reviewer procedure `/tmp/lab993-pr-review/final/f08.py` exited 0. These cases close both V1 findings.
