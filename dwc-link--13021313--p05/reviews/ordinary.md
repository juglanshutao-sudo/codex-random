# Ordinary CLI review, DwC Link
Independently run 2026-12-01 by P08 from a git archive of d740f7878738e59eb77f33282f2492375d8df313. Commands below are relative to the clean project copy. Outputs were written to an outside temporary directory except for the disposable overwrite reproduction.

- `python -m unittest discover -s tests -v` passed all five cases.
- `python dwc_link.py audit examples/plazi-draposa.zip --check -o draposa.json` returned 1 with 23 affected rows. The counts were 4 ambiguous, 2 duplicate IDs and 17 missing core IDs. 78 extension links resolved.
- On examples/estuary, --check returned 1. Tracing E07 returned events.csv lines 3 and 4 and specimens.csv line 4, with two candidate core IDs. Separate review and handoff commands exported six open issues. A missing archive returned 2 and a diagnostic without an output report.
- **Correction required.** In a disposable copy of examples/estuary, add an eml.xml containing `<eml/>`. Running `python dwc_link.py audit copy -o copy/eml.xml` returned success and replaced the metadata with JSON. A real Darwin Core package has undeclared ancillary members such as EML. Protect existing archive members throughout the unpacked input directory when selecting an output, and test preservation of metadata bytes. All other workflows above worked as documented.
