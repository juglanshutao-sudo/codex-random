# Replication retest · P02

Independent reviewer /root/catchword, 2026-12-01. Fresh git archive of ecaf3cdcd419a8342ad9e60361a84bde7f704250:braess-court--4e0021--p02 extracted into /tmp/cw-retest02. Same CPython 3.12.14 runtime. Targeted the identifier/decimal input issue from replication.md.

I copied fixtures/parallel.json six times, substituted the unquoted JSON number 1.25 for one of source, sink, shortcut, first edge id, from or to, and ran `python lab.py compare sample.json --json` each time. All six exited 2 and named the correct field as requiring a nonempty string. With all labels restored, numeric demand 0.75 and bypass base 0.5 produced status 0 and after/optimal/mean_time "5/12". `python lab.py sweep --csv > reproduced.csv` followed by `cmp evidence/sweep.csv reproduced.csv` returned 0. Reported schema defect resolved. The independent 96-objective result at the earlier revision remains its separate recorded experiment.
