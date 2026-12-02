# SpreadLedger — independent release review

**Software verdict: PASS.** Reviewer `/root/interactive_release`, project `20261201-b50fa832-P02`, frozen V3 `a1759b8ef3d357b90805531369ef275361422341`, checked 2026-12-02 UTC. Input `/workspace/scratch/review/a1759b8ef3d357b90805531369ef275361422341/spread-ledger--b50fa832--p02`. I read the [V1 report](experience.md). Tests used CPython 3.12.14 and local Chromium 156.0.8078.79 through Playwright 1.62.0. I ran screenshot-producing checks in a disposable copy.

**Screen inspection.** I opened `evidence/desktop-v3.webp` and `evidence/small-v3.webp`. Each image presents both expanded mappings with the competing partner on the second bullet and the excluded ID in “Unpaired sources”. The phone wraps the totals across two lines and preserves the pairs beneath each heading. The teal keyboard focus outline surrounds the second disclosure. A reader can compare the two outcomes while keeping the delivery number in view.

**V1 wording and browser evidence — closed.** On the regenerated register, the two supplement summaries both say “Possible delivery 2”. Opening L5 identifies the L6 competition and possible omission. A real fragment link led to `#d2`, where a keyboard disclosure revealed `Unknown FILEID lost`. At 1280×820 and 390×844, I reran the native disclosures, complete mapping lists, historical report and long-ID check against live loopback HTTP. A 130-character accession ID wrapped on the emulated phone. The desktop column headings and phone field labels are present. Both V1 concerns have independent software and rendered evidence.

**CLI, exports and historical issue — pass.** Ten tests passed. The standard defect report contained two positions, four file records and one issue notice. Its exact JSON witnesses were `[1,null,null,null,2,null]` and `[1,null,null,null,null,2]`. The real issue yielded eight positions, 32 file records, zero issue notices and a single eight-pair assignment. The first position exposes the missing printed label and master `0528.tif`. Recursive comparisons confirmed byte-identical HTML, CSV and JSON in both regenerated output directories. HTML SHA-256 values were `fafab0fb22442e194591f6a4ed37ca9070bec1047c22aebf957b8d122cdc5d4d` (defects) and `e8a3fe7ad474e33bbbb24983bd46e637acf992bc9ae1c07b72e2e5194a78d00b` (Tribune).

**Independent truncation and small-screen case — pass.** I replaced the two supplement rows of `examples/defects.csv` with eleven `present` supplement rows, label `1`, IDs `Box 01` through `Box 11`, no reel or frame. I ran the same CLI on the unchanged defect XML. The JSON had eight displayed complete witnesses and `complete=false`. Every witness assigned L1 to position 1 and precisely one supplement to position 2. All eleven candidates survived in both the position's JSON and the CSV, with `may_be_unmatched=True` for every candidate. In Chromium with JavaScript disabled at 320×640, tapping Box 11 exposed the possible omission, tapping its link reached position 2, and Enter exposed all eleven IDs and the missing-file warning. The visible caption began `First 8 optimal mappings shown. Further mappings exist.` A fresh browser context opened the emitted HTML via loopback and its first mapping still expanded after switching the context offline. Managed Chromium rejected direct `file://` navigation with `ERR_BLOCKED_BY_ADMINISTRATOR`, so the local-file protocol itself remains unverified here.

**Reproduction.** Run the following in a fresh copy of the named snapshot, with fresh output paths. All commands passed.

```sh
python -B -m unittest discover -s tests -v
python -B spreadledger.py examples/defects.xml --collation examples/defects.csv --out /tmp/ir02-defects
python -B spreadledger.py examples/national-tribune-18981110.xml --collation examples/tribune-collation.csv --out /tmp/ir02-tribune
diff -rq /tmp/ir02-defects evidence/defects
diff -rq /tmp/ir02-tribune evidence/tribune
CHROMIUM=/usr/bin/chromium python -B evidence/check-report.py
```

**Remaining human evidence.** The historical transcribed sheet comes from the same METS. These tests verify metadata reconciliation and reading controls. Independent physical collation, scan completeness, and whether accession reviewers interpret the alternatives correctly in practice remain unmeasured. No institution or human archivist participated in this review.
