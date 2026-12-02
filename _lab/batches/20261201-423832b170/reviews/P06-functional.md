# P06 · Independent functional and algorithm review

Reviewer `/root/p05`, independent of implementation. Frozen V1 tree `d97666526c499dd03be249cea624546474cbaed0`, CPython 3.12.14, host system TZif files. Inspected `lens.py` and `tzif.py` before running the CLI and independent inverse checks.

|Command (prefix each with python -B lens.py)|Observed status, exit|
|---|---|
|--zone Australia/Lord_Howe examples/rollback.csv --json|unique, 0; UTC sequence 14:25, 14:55, 15:05, 15:35 on 2024-04-06|
|--zone Australia/Lord_Howe examples/ambiguous.csv --json|multiple, 1; middle row has 14:45 and 15:15 UTC|
|--zone Pacific/Apia examples/skipped.csv --json|none, 3; row two has a gap|

I independently round-tripped both zoneinfo folds through UTC. Candidate sets agreed at 01:29:59.999999, 01:30, 01:59:59.999999, 02:00 on the 2024-04-07 Lord Howe rollback, 02:00, 02:29:59.999999 and 02:30 on its 2024-10-06 forward jump, and 01:45 on 2099-04-05 under the footer. The forward and backward reachability passes correctly exploit monotonicity. UTC-aware input, February 30, empty logs and a wrong header each gave exit 2 and a concise diagnostic through stdin.

**Required correction.** An uncertain later row suppressed a provable historical gap. Reproduce in frozen project:

```python
from tzif import Zone, load_bytes, civil_us
from lens import solve
_, raw = load_bytes("America/New_York", None)
z = Zone("NY-no-footer", raw.rsplit(b"\n", 2)[0] + b"\n\n")
rows = [(n, d, civil_us(d)) for n,d in [
    ("gap","2024-03-10T02:30"), ("unknown","2100-01-01T12:00")]]
print(solve(z, rows, "strict")["status"])
```

Observed unknown-coverage despite row 1 having no candidates with fully known coverage. No complete chronology is possible. Reported directly to `/root/p06` for correction; V1 approval withheld pending independent recheck.

## Independent recheck · accepted

I reran the published regression against lens.py SHA-256 `c1fbec0d647e763738c0a65ff487f619f8e7ab62c47db9762d5d0126df833b05` and tzif.py `8e2d52ea0484dd8095180dcd9a4849ed16db220c79897dca2b03b6b4a6347381`. The known gap before the unknown row now yields none, row 1 gap. Reversing these rows yields none, row 2 gap. A known descending pair followed by an uncertain row yields none, row 2 order. An actually plausible future row after a known ordinary event continues to yield unknown-coverage. `python -B -m unittest -v` passed all 14 tests. The previously reported issue is closed. I accept the revised functional behavior for the stated TZif and chronology scope.
