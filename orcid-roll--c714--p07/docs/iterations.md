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

## V3 · Inspect a repeated identifier within one work

Gap in V1 (frozen at feaf0cb): two author positions can deposit the same valid identifier, and grouping all valid IDs would attach both names to one identity. A repeat is an inconsistency requiring review even if both spellings are identical. A difference between authentication flags alone does not prove a conflict.

Change: inspect repeated (DOI, canonical ORCID) assertions before producing identity groups. Give each affected position its own slot, preserve all deposited fields, and export every conflicting row in id_conflicts.csv. Uncontested occurrences of the same identifier on other works still group normally. The fictional clash fixture supplies both flags and different names.

Command: `python -B audit.py examples/public-crossref.json examples/control.json examples/clash.json -o examples/report-v3`

```json
{"works": 7, "signatures": 72, "valid_orcids": 20, "entities": 71, "orcid_status": {"bad_checksum": 1, "missing": 48, "valid": 23}, "variant_groups": 1, "ambiguous_names": 2, "same_work_orcid_conflicts": 1, "quarantined_signatures": 2}
```

Reopened all five CSVs and refreshed examples/report. The conflict rows were Mira Ors at position 1 (true) and Luis Vale at position 2 (false), with separate slot keys. Works: 7. Signatures: 72. Variants: 2. Ambiguities: 5. Conflict rows: 2. `python -B -m unittest discover -s tests -v` ran 6 tests, all passed. The new CLI regression confirms that four assertions to the test identifier yield three distinct entities, with only the uncontested pair in variants.csv.

Independent assessment is maintained by the batch coordinator against frozen revisions. A single valid ID incorrectly deposited once in each of several unrelated works remains undetectable by this local collision rule.

## V2 · Independent review correction

A reviewer found a deposited personal identifier on both an organisational signature and a named individual on the same DOI. Retaining that raw assertion for intra-work collision detection quarantines both slots while keeping the organisation ineligible for cross-work identity grouping. Verified the third uncontested slot remains distinct.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `bfe69c4fc51f351c90dc133af4354ba13185859b`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
