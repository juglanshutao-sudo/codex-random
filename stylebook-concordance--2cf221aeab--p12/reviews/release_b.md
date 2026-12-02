# P12 independent ordinary release review

Reviewed by release_b from a private git archive of bab0dd95c8352c6e79703f3f67947645b3d53fc8.

Verdict: **RETURN FOR MINOR CORRECTION**.

I read DESIGN, README, both arithmetic modules and the TEI/USNO/FamilySearch reference comparisons. ./verify.sh passed. An independent full sweep of all 219,511 Gregorian dates in 1500–2100 agreed with datetime ordinal + 1721425; Gregorian and Julian inverses agreed on the same span.

CLI audit preserved quoted multilingual, multiline text and continued from an invalid date to a resolved date (exit 1, physical CSV end lines 3,5). The England transition interval 1752-09-02..1752-09-14 spanned two elapsed dates, both gap extremes and nonexistent January–March in civil 1751 failed, and uncertain year start produced two three-day intervals. The published 1731/32 example resolves to 1732-02-22.

Reproduce with python3 concordance.py interpret 1731/732-02-11 --profile england --year-style civil. Exit 0, resolved, JDN 2353712. The manual lists one digit, two digits, and full four digits for the second year; the regex also accepts three digits, masking a malformed archival transcription. Enforce the advertised lengths or explicitly document and justify three-digit input. Acceptance under the existing grammar: /2, /32 and /1732 succeed here; /732 fails at the CLI and is marked invalid in a batch.
