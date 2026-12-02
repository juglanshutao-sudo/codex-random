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

The named outputs above already exist in a checkout. For a fresh replay, use new filenames in a temporary directory and compare them with the retained evidence using `cmp`. The independent V1 review is recorded in [reviews/independent.md](../reviews/independent.md). One comparison gap is measurement on actual cataloguing data: the fixture deliberately covers rare collision branches, but cannot establish how often they arise in a catalogue export. A separate deepening candidate is memory-bounded processing of large collections with all-or-nothing named output.


## V2 · 2026-12-02 · Review corrections

The independent V1 review reproduced two export errors on alternate-first Hebrew/Latin/Arabic input. I added two regression tests first. Both failed on V1: the base was marked ltr and the text order was 2, 1, 3. The corrected code emits null for a regular field with no declared direction, ltr for an 880 with no suffix, and rtl for an explicit /r. Text output now orders the members of each group by their source position. The two tests and eight preceding tests then passed. [Test run](v2-tests.txt)

I regenerated the three-record JSON and text evidence. Existing group counts and diagnostics remain reproducible. In the second record the Arabic 880 now precedes the base in the text, and the JSON indicates null for the regular field's undeclared direction. The retained concordances follow the corrected export contract.

## V3 · 2026-12-02 · Large-collection comparison

The CLI now consumes MARCXML parse events, audits a complete record, detaches it from the collection, and writes its formatted report body to temporary storage. After successful EOF validation it writes the summary and spooled body to stdout or publishes a named file with a no-clobber hard link. Two extra tests check empty and singleton documents, exact JSON formatting, and late syntax/structure failures after 375 valid records on both output channels and in both formats. All twelve tests passed. On genuine XML that contains one unusually large record, memory must still accommodate that record and its diagnostics. Disk usage grows with the report size. CLI memory measurements exclude OS page cache and the independent output checker. [Test run](v3-tests.txt)

I ran the same deterministic UTF-8 two-field record generator and checker against V1 and the V3 candidate on Linux with CPython 3.12.14. Each size uses a new process and a new named report. Inputs include distinct 001 values, an alternate-first 880, reciprocal links and multilingual titles. In a second pass the checker reopens each record and validates its identifier, source paths, texts, groups, diagnostics and aggregate counts. It does not infer catalogue error frequencies from these synthetic inputs.

```sh
mkdir -p /tmp/marc-p07-baseline
git -C /workspace/heliograph archive 3521bbe03f15cec4c8e90a34eb196674b66c6044:script-link--4e0021--p07 | tar x -C /tmp/marc-p07-baseline
python evidence/scale.py --program /tmp/marc-p07-baseline/script_link.py
python evidence/scale.py
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
```

| Records | V1 peak RSS (KiB) | V3 peak RSS (KiB) | V1 / V3 elapsed (s) |
|---:|---:|---:|---:|
|120|13,776|11,904|0.055 / 0.058|
|1,200|33,152|12,032|0.163 / 0.199|
|12,000|229,888|12,008|1.494 / 1.963|

For 12,000 records the input measured 3,900,959 bytes. V1 produced 23,623,425 bytes and V3 produced 23,611,425, consistent with one regular-field orientation changing from the JSON string ltr to null per record. Peak RSS was about 19 times lower in this measured process. Results cover a single run per size with uniformly sized records. Runtime may vary with CPU load and temporary storage. Machine-readable results include every output hash. [V1](scale-v1.json) · [V3](scale-v3.json)
