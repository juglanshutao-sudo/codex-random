# 署名核对簿 · ORCID Roll

Audit deposited Crossref bylines before an institutional publication list merges authors. Each source position remains visible in a CSV. A usable ORCID groups assertions from different works; a repeated spelling opens a review queue when its signatures point to multiple entities.

## Run

Python 3.10+ with its standard library. From this directory:

```sh
python -B audit.py examples/public-crossref.json examples/control.json examples/clash.json -o report
python -B -m unittest discover -s tests -v
```

Use a new output directory for every run. Inputs can be Crossref single-work responses, work-list responses, bare work objects, or arrays of works. Use one snapshot per DOI. A repeated DOI or malformed input fails with exit 2. Work records without author arrays remain visible with zero signatures. All file and author ordinals are one-based.

## Review the demo

The checked-in [report](examples/report) covers three public works with 63 bylines and four fictional works with nine bylines. Start with [ambiguities.csv](examples/report/ambiguities.csv). The three “Aya Lin” signatures point to two checksum-valid IDs and one unsigned position. Neither the equal spelling nor the shared title context establishes an identity. [variants.csv](examples/report/variants.csv) shows “Aya Lin” and “綾 林” at two precisely located bylines that assert the same test ID. The “Sam Vale” pair includes an erroneous check digit. Consult the record before making a correction upstream.

| File | What to inspect |
|---|---|
| works.csv | File index, filename, item, DOI, title and author count, including empty bylines |
| signatures.csv | Full slot ledger. Join by DOI and position. The source index and item trace the original input; the raw ID and deposited authentication flag remain visible. |
| id_conflicts.csv | Depositors may assign one valid ORCID to several author positions on a single DOI. Review all affected slots, their raw IDs and their authentication assertions. |
| variants.csv | Every position in an ID group with multiple distinct deposited spellings |
| ambiguities.csv | Every position sharing a normalized personal display name across different entities, including unresolved slots |
| summary.json | Counts of records, slots, checksum-valid IDs, candidate name groups and identifier states |

## Matching rules

Normalize ID wrappers and apply the MOD 11-2 checksum. The local “valid” result only describes its string. Check the per-signature authenticated field for the depositor's assertion; blank means unknown. A missing, malformed or incorrect ID gets a private entity per DOI and position. If the same normalized ID appears more than once on a work, each affected slot keeps a separate entity. Even a deposit marked authenticated stays in this review queue. Uncontested positions on other works can still group by that ID. The clash demo preserves both affected positions without crediting either name to the shared ID. Organization-name entries always stay separate. Unknown names have no name comparison. Spelling comparisons apply Unicode NFKC, case folding and whitespace normalization. Initials, accents, punctuation, script differences and family/given reordering receive no fuzzy matching. Different scripts can still appear as variants of a shared ID. Conflicting deposits of the same valid ID can require manual review.

The CLI is offline and does not change source records. Exports preserve raw text, including punctuation and spreadsheet formula prefixes. Import CSV columns as text when reviewing third-party data in spreadsheets.

See [sources and data credits](docs/sources.md) and the [iteration evidence](docs/iterations.md).

[独立审查、反例与复验记录](docs/independent-review/README.md)
