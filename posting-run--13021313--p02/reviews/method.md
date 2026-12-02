# P02 · Independent method and implementation review

Reviewer `/root/p04`. Author `/root/p02`. Snapshot `2035f4d0a8f0782812bf5bfbdd7eb8aa818626c7`. I extracted the project's exact Git tree to a private temporary directory, inspected the codecs, read the protocol, ran the experiment and tested its CSV consumer separately. I made no project edits.

## Results at this snapshot

- `python3 -B -m unittest -v` passed four tests. `python3 -B experiment.py --out /tmp/review-cells.csv` followed by `cmp /tmp/review-cells.csv evidence/cells.csv` succeeded. The default artifact has 810 cells with 155,520 verified range queries.
- Parsed the serialized magic, width, type, last uint32 offset and byte count independently. For p pages, the common overhead is 16+4(p+1). Raw payload is ceil(U/8) bytes. At U=65536 and width=1024 this yields 276 overhead, 8192 payload, 8468 total. The shared directory is a controlled choice. A bare bitmap could address bytes arithmetically without that directory. This omission does not affect the gap–fill comparison.
- Instrumented `idx.data` and `idx.offsets` **after opening** with independent objects that log the integer keys accessed by `__getitem__`. For (universe,width)=(9,8),(197,64),(4201,2048),(2051,128), used seed 20261201 and a mixed contiguous/point set; tested 500 random half-open queries per encoder and setting. All **6,000** answers matched direct membership; the 516,748 payload dereferences matched the reader's reported counts exactly. Directory lookups equalled two per touched page, zero for empty intervals. This validates logical access counting, under resident directories and trusted inputs. This is not physical I/O or timing.
- Each codec sees the same set and ranges within a layout. Offsets, page cuts, bit order, and ULEB restart treatment are explicit. The negative control applies one bijection per seed, preserves cardinality and breaks document locality. Every primary seed reverses on sampled 5/8 to 6/8; other page widths remain labelled sensitivity checks.

## Issue raised for V2

`report.py` derives its set of seeds from the file itself. Reproduced by removing all rows for seed 71 from the genuine CSV, preserving the header, and running `python3 report.py missing-seed.csv`. It printed `Primary endpoint reversal on each seed: True` with just 648 rows and 124416 queries. A duplicate key is also silently overwritten by the grouping dictionary. Users can draw the protocol's positive all-five-seed conclusion from incomplete data. Validate the full expected unique case matrix before issuing a verdict, covering missing and duplicate rows and unsupported dimensions. This is actionable on the report path; the archived complete CSV and its measured crossover passed the independent checks.

An additional documentation improvement would give the plain 8192-byte raw bitmap size beside the 8468-byte common-envelope measurement. The preregistered primary comparison already charges the two competitors fairly.

Disposition: original measurement and scope supported on complete supplied data. Close the incomplete-input verdict issue and independently retest before treating the reporting path as complete.
