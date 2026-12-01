# Iteration log

## V0 · Confirm the identifier boundary

Goal: distinguish checksum failure, a valid X check digit, and absent data before implementing person grouping. Wrote identifiers.py to accept canonical bare IDs, compact IDs and orcid.org HTTP(S) URIs. Ran a Python heredoc importing classify and printing the four vectors below.

```text
http://orcid.org/0000-0002-1825-0097 ('valid', '0000-0002-1825-0097')
0000-0002-1694-233X ('valid', '0000-0002-1694-233X')
0000-0002-1825-0098 ('bad_checksum', '')
None ('missing', '')
```

Remaining work at V0: map author slots to defensible identity evidence across multiple works, make ambiguous comparisons visible and export audit trails.

## V1 · End-to-end institutional byline review

Implemented list and singleton ingestion, DOI-position evidence, identifier-only grouping, exact spelling variants, conservative same-name conflicts and traceable UTF-8 CSV reports. Input errors precede export and records without authors remain in the work table. Added the three-work public metadata snapshot and a separate fictional control.

Command: `python -B audit.py examples/public-crossref.json examples/control.json --output examples/report`

```json
{"works": 6, "signatures": 70, "valid_orcids": 20, "entities": 69, "orcid_status": {"bad_checksum": 1, "missing": 48, "valid": 21}, "variant_groups": 1, "ambiguous_names": 2}
```

Reopened all four exports with csv.DictReader: works 6, signatures 70, variants 2, ambiguities 5. The first signature was Charles R. Harris at 10.1038/s41586-020-2649-2 position 1 with no ORCID. Independent expectations in `python -B -m unittest discover -s tests -v` validate original source positions, the checksum alphabet, ambiguity boundaries, existing output refusal, malformed data, empty bylines and duplicated works. Research and data rights are in sources.md. Remaining scope: an unknown or correctly transcribed ID can still be misattributed; a depositor or registry check must adjudicate that case.
