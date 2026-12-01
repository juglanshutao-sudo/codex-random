# Versioned evidence

Owner P05, batch 20261201-b19e74a3. Python 3.12.14 on Linux x86_64 with Astropy 8.0.3. The input extract and all outputs are local and redistributable with the included notices.

| Stage | Goal and change | Actual verification | Outstanding |
| --- | --- | --- | --- |
| V0 | Sorted GTI union, cumulative exposure integral, decimal coordinates | `python tests/v0_overlap.py` produced [3,000 oracle matches and a 100 ns cross-epoch check](v0.txt). | FITS ingestion and clock diagnostics. |
| V1 | FITS read-only end-to-end path, clock reconciliation, row-wise exposure and rate, text and JSON, no-overwrite export | [Seven tests](v1-tests.txt), including RXTE real event excerpt, five bins and 1,226 s of GTI coverage. [Input, output and reviewed-source hashes](v1-sha256.txt). | Independent review of timing semantics and failure cases. |

The overlap tests use an enumerated unit grid as their independent reference. The RXTE exposure intervals and counts are checked against fixed values computed from the input bounds and event times. The two tests exercise different risks.
