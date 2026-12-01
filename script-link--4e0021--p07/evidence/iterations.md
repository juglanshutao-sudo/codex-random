# Execution log

## V0 · 2026-12-01

Ran `python evidence/probe.py` before writing the full CLI. On a five-field probe, matching the occurrence digits returned fields 2, 3 and 4. Checking the reverse tag excluded field 4, which declared 100 against a base 245. The remaining 880 declared occurrence 00. The probe output is retained in v0.txt. The V1 design therefore indexes a complete record before confirming a set, and presents a conflicting set for review.

## V1 · 2026-12-01

Implemented the offline CLI and created an original CC0 multilingual fixture. Ran the following from the project root on Linux using Python 3.12.14. Python standard-library XML parsing, JSON serialization and file I/O are the only runtime dependencies. The interpreter is distributed under the Python Software Foundation License; it is supplied by the user's environment.

```sh
python script_link.py examples/collection.xml --format json -o evidence/concordance.json
python script_link.py examples/collection.xml -o evidence/concordance.txt
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
```

The fresh exports report three records, 15 participating fields, two reciprocal groups, two intentional 00s and six diagnostics. Eight tests exercised the CLI and underlying record representation. Tests reopened UTF-8 JSON, resolved diagnostic paths in the input, tested repeated subfields/links and colliding record-local numbers, and checked that a late parse error and an occupied destination preserve existing files.

The named outputs above already exist in a checkout. For a fresh replay, use new filenames in a temporary directory and compare them with the retained evidence using `cmp`. V1 awaits independent review. One comparison gap is measurement on actual cataloguing data: the fixture deliberately covers rare collision branches, but cannot establish how often they arise in a catalogue export. A separate deepening candidate is memory-bounded processing of large collections with all-or-nothing named output.
