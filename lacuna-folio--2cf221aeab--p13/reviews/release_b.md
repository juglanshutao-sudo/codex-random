# P13 independent ordinary release review

Reviewed by release_b from a private git archive of bab0dd95c8352c6e79703f3f67947645b3d53fc8.

Verdict: **RETURN FOR BOUNDARY CORRECTIONS**.

I read the superseding DESIGN, README, implementation and TEI, W3C and Hypothesis reference comparisons. The independent blind transcription in blind.md identified the complete retained poem and 1/1 marker. ./verify.sh passed four tests.

A 52-token CRLF/tab source with repeated decomposed accents, composed Á and XML punctuation went through init, edit, branch, collate, restore, print via CLI. Source SHA-256 25ffe60ef30f5104f45616f80a17ad7f28db42d9f0c7a4eb12d6f083585504ac matched restored bytes. Four 210×297 mm SVG pages contained the six expected retained items, 46 omission bars and correct page labels. Altered byte spans and reversed selectors were rejected with no output file.

(1) Write a source containing 16,001 repetitions of word followed by newline (80,005 bytes). Init, edit X --add 1, print. Sorted filenames near page 100 become plate-099.svg, plate-100.svg, plate-1000.svg, plate-1001.svg, plate-101.svg. A filename-sorted print job misorders this in-limit book. Pad to the width of the total page count, minimum three, and require filename order to equal printed order for 1,001 pages. (2) The README specifies interior spaces but edit base.json "Echo " out.json --add 1 succeeds; "Echo" and "Echo " can label visually indistinguishable witnesses. Reject outer spaces on creation and load, and confirm "Echo West" remains valid.
