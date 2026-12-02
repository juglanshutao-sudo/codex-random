# Preservetrace independent release review

Reviewer /root/release_a. Batch 20261201-2cf221aeab. Reviewed commit 3f6c4aae9d02b6257ab6d550ab953c30ba2f7c78 via per-file git show. Verdict **changes requested**.

Read DESIGN, README, sample XML, parser, namespace selection, alias index, graph traversal and CSV writer. LOC's PREMIS v3, Archivematica and the METS reader address the entity and container workflow. The recorded LOC example includes a URL, hash and counts. I independently exercised the bundled deposit, without independently obtaining the LOC exemplar.

Ran ./verify.sh successfully. Replayed --strict --trace object barcode 017 across the two example files and matched evidence/trace.json: master at depth 0, capture at 1, original negative and capture station at 2. At one hop only two nodes remained. CSV contained four entities and four declarations. Source, outcome and executing program roles decoded as distinct JSON arrays and the reverse link had an empty role list. Checking events.xml alone returned 1 and exactly three missing-link diagnostics. A second catalogue with different object aliases but an unchanged tool ID gave two agent candidates and an ambiguous linkingAgentIdentifier; the same numeral in independent ID domains did not merge.

## Finding A1 · Unknown XML encoding returns the diagnostics exit code

Run python3 preservetrace.py bad.xml with a two-element XML declaration/root pair such as:
```xml
<?xml version="1.0" encoding="X-NONSENSE"?><premis xmlns="http://www.loc.gov/premis/v3"/>
```
The actual result was an uncaught LookupError traceback and exit 1. That code is documented for a completed strict report with findings. A caller can misclassify a failed read as an audit result. Catch unsupported encoding exceptions during XML decoding and emit the normal path-qualified input error. Acceptance requires exit 2, no report or traceback, and a clear file/encoding diagnostic for unknown or unsupported encodings.
