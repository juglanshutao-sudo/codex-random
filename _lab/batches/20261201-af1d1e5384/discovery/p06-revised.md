# P06 · Night Submission (night-submission)

A practical, offline Python CLI for an observer reviewing a night of variable-star photometry before uploading a report to AAVSO WebObs. Input is an AAVSO Extended Format v1.2 TXT, CSV or TSV report. Output gives the affected physical line, field, evidence, rule, severity and actionable correction in text or JSON. Summarize detection/upper-limit counts per active observer, date convention and filter, with errors excluded from clean-observation totals. No uploads, star-catalog lookups or scientific calibration.

## Demand and references

1. The official DSLR observing manual describes batch submission, spreadsheet-generated reports and the need to review observations before submitting. A one-command offline check covers the gap between spreadsheet export and WebObs. https://www.aavso.org/sites/default/files/publications_files/dslr_manual/AAVSO_DSLR_Observing_Manual_V1-4.pdf#page=81
2. AAVSO's Extended File Format v1.2 defines the 15 fields, case-insensitivity, fainter-than notation, permitted delimiters, in-stream observer/date directives and examples for ensemble/differential photometry. Make these rules auditable, pin rule vocabulary to this edition. https://archive.aavso.org/aavso-extended-file-format/
3. VPhot's results page produces Extended Format reports and exposes both comparison-star data and separate check-star measurements. Preserve documented single-comparison cases where CMAG is unavailable and check ENSEMBLE/CMAG and check-star constraints. https://vphot.aavso.org/app/Help/Results.aspx
4. TransformApplier creates transformed reports, revises observation errors and lets observers review before download. Accept its pipe-delimited notes subfields and do not recompute transformations. https://vphot.aavso.org/app/Help/TransformApplierHelp.aspx

## Two technical challenges

- The file behaves like a stateful stream. Recognize six named parameters case-insensitively, allow OBSCODE/DATE changes after observations, distinguish comments (including column headings) from parameters, handle comma/tab/printable delimiter choices and 15 physical fields, and diagnose blank lines and conflicting mid-file changes at their true location. The published specification describes OBSTYPE as required but also supplies a CCD default. Apply that documented default with an advisory. Preserve the format's literal separator rules: a delimiter in a quoted note still changes its field count.
- Interpret fields in context. Preserve the '<' fainter-than marker, check magnitude precision, optional 'na', legacy ABS, DIF's required comparison, published ensemble convention and transformed-method notes. Distinguish file errors from scientific advisories. Build deterministic summaries using line-local header state and deterministic diagnostics; handle EXCEL date examples separately from JD/HJD numbers, without inventing UTC conversions.

## Acceptance and verification

An independently hand-authored valid report includes an upper limit, transformed ensemble observation and in-stream date/observer change. A separate invalid sample with expected line/field/code assertions includes a forbidden separator, missing comparison, bad ensemble pair, unsupported filter and missing method note. Test official example semantics, every supported delimiter notation, comment headings, OBS defaults, no-data report, file errors, malformed EXCEL values and exit status from real CLI calls. Reproducible without a network connection or third-party packages.

Unrelated reserve: Galley Signatures, an offline printer's booklet imposition and reverse-pagination proof for nested signatures.
