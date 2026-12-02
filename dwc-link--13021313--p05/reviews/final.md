# DwC Link final independent review

P08 independently replayed frozen V3 commit d71bab39384cd28c4340d8a2bf3e105fe163a660 on 2026-12-01 from a fresh git archive. **Pass for the documented CLI workflow.** The metadata overwrite reported on V1 is resolved.

1. `python -m unittest discover -s tests -v` passed seven cases.
2. Copied examples/estuary to copy, wrote an eml.xml containing `<eml/>` with newline, then ran `python dwc_link.py audit copy -o copy/eml.xml`. Result 2, unchanged metadata bytes. Repeated with a relative symlink copy/eml-link pointing to eml.xml. Result 2, symlink and target preserved. New unused destination copy/new-output.json succeeded with exit 0.
3. `python dwc_link.py audit examples/plazi-draposa.zip --check -o draposa.json` returned 1. The unchanged real archive gave 23 issues, including 17 missing IDs on extension rows, 4 ambiguous extension rows, and 2 duplicate core rows. 78 extension rows had unique links.
4. Added a separate core row `Variant,e01` to the disposable events.csv to collide in normalized spelling with E01. Ran audit, trace on the literal key `e01 ` (trailing space), review and handoff. The extension row remained orphaned with zero exact candidates. Both original core spellings were offered separately, with physical references, on the trace and handoff. This supports informed manual correction while preserving the exact join result.

The review covers moderate local files and the advertised relationship workflow. It does not certify taxonomic judgments or all Darwin Core Archive variants.
