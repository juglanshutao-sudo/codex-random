# P15 independent functional and visual review

Reviewer /root/p16. Author /root/p15. Project curtain-match--f9ea--p15. Scope is one squared usable roll of measured continuous cloth, full flat panel widths and a repeat expressed as an opposite-edge phase shift.

## Blind inspection

I received the intended maker workflow and opened the actual desktop.png, mobile.png and quarter.png before seeing the implementation. The original captures are preserved under the project's evidence/v1/. The desktop cutting order and hanging identities were clear. At 390 px the first measurement appeared more than 1,000 px below the top with no shortcut. The save-proof action rendered a missing-glyph rectangle. Quarter-drop arcs broke sharply at half-panel distances, which could be mistaken for mismatched seams. Seams and panel labels were difficult to locate on the small rendering. I reported these observations before reading the source.

## V1 technical evidence

Bound sources in evidence/v1-freeze.txt. Independently ran the seven Node checks under Node 24, including 192 baseline formula cases. My own [oracle](p15_oracle.py) uses Python Fraction, enumerates permutations and computes the first legal start using ceiling arithmetic. It generates 56 jobs (1–6 panels, straight/half/quarter/measured signed shift, noninteger repeat 19.37 mm, turnings and anchoring). All optima and exact/near roll-end exit status agreed. Each saved SVG parsed, escaped a job name containing ampersand/angle brackets, and its exported transformation matrices independently reconstructed the equal neighboring phase at 143.25 mm finished height. The oracle uses rounded quantities only when decoding the display's affine matrices. The rigid cloth and fixed phase assumptions exclude stretch and cutting tolerance.

I ran the mobile UI from live local-origin assets via Chromium/Playwright. Measured mode → clear the right-edge-offset field → choose Half drop left the ticket hidden; the error demanded a value in the now-hidden measured field. The printed Studio PDF contained top-fold positions but omitted bottom folds, requiring an extra calculation in the workshop. I sent both findings to the author with the reproduction paths.

## V2 fixes and independent replay

All six hashes in evidence/v2-freeze.txt matched during replay. I opened the three actual captures under evidence/v2/. The mobile first screen offers a measurement link and the form offers a return link. The quarter-drop arcs now continue through the entire swatch; larger labels, higher-contrast seams and removal of the broken download glyph were visible. The [independent browser check](p15_browser.py) clicked the navigation, repeated the hidden shift failure, changed stock to 11,599.99 then 11,600 mm, saved the exact-fit job, reopened it, parsed the exported SVG, and printed a fresh PDF. The interface recovered from the hidden-field edit. The fresh PDF extraction includes both top and bottom turnings and absolute bottom fold 11,450 mm for P04. Checks passed under Chromium on Linux. The author performed the fixes; this reviewer did not change project artifacts.

V3 review follows the author's next freeze.
