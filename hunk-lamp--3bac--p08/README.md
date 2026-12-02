# Hunk Lamp · 逐块查看改动行覆盖率

Review a patch beside its test trace. Hunk Lamp shows the destination line, source text and LCOV counter for every added or replaced line. A reviewer can see exactly where a test missed a branch body and where the trace provides no measurement.

## Run a review

Python 3.9 or later, standard library only. From this directory:

```sh
python3 hunk_lamp.py sample/change.patch sample/run.info
python3 hunk_lamp.py sample/change.patch sample/run.info --format json > review.json
python3 -B tests/check.py
```

The sample modifies and renames a service incident classifier, then adds a retry helper outside the test run's measurement scope. On the renamed file, line 7 is the critical-alert return. Its counter is zero. The comment at line 5 has no counter. Both retry-helper lines belong to a source missing from the trace. Three of the four measured lines ran, giving **75%** measured coverage across seven additions. Coverage.py's LCOV exporter emits 1 for an executed line even if the tests visited it repeatedly. [Sample text report](evidence/sample.txt) · [JSON report](evidence/sample.json) · [Before and after sources](sample/)

| State | Trace evidence |
| --- | --- |
| `covered` | Source exists, positive line counter |
| `uncovered` | Source exists, zero line counter |
| `uninstrumented` | Source exists, no counter for this line |
| `absent` | No matching source record |

Only `covered` and `uncovered` enter the denominator. With no measured additions the percentage is `null` in JSON and `n/a` in text. Missing data can reflect report filters, the collector's treatment of a line, or an unmatched build path. The state alone cannot diagnose the reason. A line hit records execution, without implying every branch ran.

## Your own artifacts

Export a two-sided unified patch and an LCOV trace collected from the patch's destination revision. For example, run `git diff --no-color --no-ext-diff BASE HEAD > change.patch` in the repository with the chosen revision names. Invoke Hunk Lamp with those two saved files. It can run outside the repository.

- `--source-root DIR` removes an exact directory prefix from LCOV paths. For instance, if the trace has `build/work/lib/io.py` and the patch destination is `lib/io.py`, use `--source-root build/work`. Absolute build roots also work. Full normalized paths are matched case-sensitively with POSIX separators. Same-named files in different directories remain distinct.
- Default path handling recognizes paired Git `a/` and `b/` headers, including creations and deletions. `--strip 0` preserves literal directory names. `--strip N` removes a fixed number of leading components from both header paths.
- `--fail-on uncovered --fail-on absent` prints the complete report and exits 1 if either state occurs. Available policies include `uninstrumented`. The default report exits 0. Invalid inputs, unreadable files and incompatible LCOV records exit 2 with a diagnostic on stderr.
- JSON schema 1 retains patch order, both file paths, declared old/new hunk ranges, hunk totals, and all added lines with their text, coordinate, state and hit count. Missing counters have JSON value `null`. A deleted or created side uses a null path. Metadata-only Git sections contribute to a separate count.

## Input scope

The parser consumes UTF-8 unified text patches with normal context lines, multiple files and hunks, zero-length ranges, Git C-quoted UTF-8 paths, tab-delimited timestamps and standard no-final-newline markers. It takes the destination name from the `+++` header, including renames and copies. It rejects truncated, overflowing or overlapping text hunks. Standard Git mode-only, binary-summary and pure rename sections have no changed text lines. Combined merges, binary patch payloads, mailbox wrappers, GNU directory-diff preludes and arbitrary byte filenames are outside the input dialect.

For LCOV, provide sections beginning with `SF:` (or `KF:`) and ending with `end_of_record`. Positive line coordinates and nonnegative integer `DA:` counters are required when a line record is present. Separate test sections for the same normalized file sum their line counters. Duplicate coordinates within one section are rejected. Conflicting supplied versions or line checksums across matching sections are rejected. Function, branch, condition and summary records contribute no line counts. Optional identifiers can detect incompatible records when present. The patch itself carries no general proof of the tested revision. Total memory grows with the two input files and the number of emitted lines.

## Evidence and origin

Project P08 in batch 20261201-3bac1db6. Its registered goal is to align unusual hunk coordinates through deletions and renames while separating zero counters from missing data. The acceptance check uses a manually annotated patch, a test-generated trace and a second parser. [Demand, reference comparisons and iterations](evidence/development.md) · [Portable checks](tests/check.py)

The CLI, fixtures, tests and text are original project material under the [MIT license](LICENSE). Python and its standard library provide the runtime. Optional reproduction used coverage.py 7.10.7 (Apache-2.0) and diff-cover 9.7.1 (Apache-2.0), installed separately. Reference documentation retains its respective rights.
