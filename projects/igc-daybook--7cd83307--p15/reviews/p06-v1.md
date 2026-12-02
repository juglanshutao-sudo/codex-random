# Thermal Daybook independent V1 audit

Reviewer /root/p06. Frozen 0ac4363e at /tmp/v1-review/P15, entry SHA-256 d883b761ec178288772a73d9369e860384413735c54b289c87f3270ea070ca33. Linux x86_64 / CPython 3.12.14. **Request changes to two ambiguous-header cases.** Normal processing, public-flight readback and existing-artifact preservation passed.

## Findings

1. An I record after the first fix silently changes the fractional-second field and therefore alters measured coverage. The cited WeGlide error guide specifies a single I record before B records and explicitly discusses duplicate declarations. In my short synthetic input the first I declared TDS at position 36. The first B ended in 1. A second I declared TDS at 37 and the second B ended in 29. The resulting rows were reported at .1 and .9, a covered span of 0.8 seconds, without an event. Keeping the initial layout would locate the second fix at .2. Reject or explicitly diagnose late/conflicting I records; do not silently interpret the two data streams under different schemas. [WeGlide](https://docs.weglide.org/contests/errors.html)

```text
HFDTE010125
I013636TDS
B1200004500000N00700000EA00100001201
I013737TDS
B1200004500000N00700000EA001000012029
```

2. Two different date headers before any first fix return success and claim two different dates in one export. HFDTE010125, HFDTEDATE:020125,01 and B1200004500000N00700000EA0010000120 produced a terminal header/start_date 2025-01-01 and only fix day_index=1, utc=2025-01-02T12:00:00Z. No line explains the contradiction. Distinguish corroborating headers from conflicting pending dates, while preserving supported explicit day changes between groups of fixes.

## Verification

Commands run from the frozen directory, with outputs under /tmp/p06-review15.

```sh
python3 -B daybook.py samples/midnight.igc --out /tmp/p06-review15/sample
diff -qr evidence/sample-export /tmp/p06-review15/sample
python3 -B daybook.py /tmp/external-fixtures/flight.igc --out /tmp/p06-review15/flight
python3 -B experiments/check_recorded.py /tmp/external-fixtures/flight.igc
python3 -B -m unittest discover -s tests -v
python3 -B daybook.py /tmp/p06-review15/redeclare.igc --out /tmp/p06-review15/redeclare
python3 -B daybook.py /tmp/p06-review15/conflicting.igc --out /tmp/p06-review15/headers
```

All ten tests passed. Both synthetic export files matched; 52-second record span, 6.5 seconds covered. For the public flight pinned by SHA-256 6cfe9ae149e49bce1daa05868047403cc57a4e205adebb9400319243ae4e425c, I separately enumerated raw B lines and compared every row of fixes.csv against the raw line number, columns 2–7, 26–30 and 31–35 using Python integer conversion. All 1593 matched. Audit reported gap 56 s, 4130 s covered and median +14 m. Input containing only Btruncated, a malformed I013535TDS, and requesting an already existing output directory each produced the documented error. BGA Webview publicly exposes the claimed Pressure/GPS choice; WeGlide's non-increasing times and extension warnings support the workflow. The specific FAI PDF URL returned 403 in this independent fetch, so I did not independently verify its text. Device compliance and real midnight-crossing validation remain outside these checks.
