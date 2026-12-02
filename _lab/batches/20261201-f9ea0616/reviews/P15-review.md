# P15 independent functional and visual review

Reviewer /root/p16. Author /root/p15. Project curtain-match--f9ea--p15. Scope is one squared usable roll of measured continuous cloth, full flat panel widths and a repeat expressed as an opposite-edge phase shift.

## Blind inspection

I received the intended maker workflow and opened the actual desktop.png, mobile.png and quarter.png before seeing the implementation. The original captures are preserved under the project's evidence/v1/. The desktop cutting order and hanging identities were clear. At 390 px the first measurement appeared more than 1,000 px below the top with no shortcut. The save-proof action rendered a missing-glyph rectangle. Quarter-drop arcs broke sharply at half-panel distances, which could be mistaken for mismatched seams. Seams and panel labels were difficult to locate on the small rendering. I reported these observations before reading the source.

## V1 technical evidence

Bound sources in evidence/v1-freeze.txt. Independently ran the seven Node checks under Node 24, including 192 baseline formula cases. My own [oracle](p15_oracle.py) uses Python Fraction, enumerates permutations and computes the first legal start using ceiling arithmetic. It generates 56 jobs (1–6 panels, straight/half/quarter/measured signed shift, noninteger repeat 19.37 mm, turnings and anchoring). All optima and exact/near roll-end exit status agreed. Each saved SVG parsed, escaped a job name containing ampersand/angle brackets, and its exported transformation matrices independently reconstructed the equal neighboring phase at 143.25 mm finished height. The oracle uses rounded quantities only when decoding the display's affine matrices. The rigid cloth and fixed phase assumptions exclude stretch and cutting tolerance.

I ran the mobile UI from live local-origin assets via Chromium/Playwright. Measured mode → clear the right-edge-offset field → choose Half drop left the ticket hidden; the error demanded a value in the now-hidden measured field. The printed Studio PDF contained top-fold positions but omitted bottom folds, requiring an extra calculation in the workshop. I sent both findings to the author with the reproduction paths.

## V2 fixes and independent replay

All six hashes in evidence/v2-freeze.txt matched during replay. I opened the three actual captures under evidence/v2/. The mobile first screen offers a measurement link and the form offers a return link. The quarter-drop arcs now continue through the entire swatch; larger labels, higher-contrast seams and removal of the broken download glyph were visible. The [independent browser check](p15_browser.py) clicked the navigation, repeated the hidden shift failure, changed stock to 11,599.99 then 11,600 mm, saved the exact-fit job, reopened it, parsed the exported SVG, and printed a fresh PDF. The interface recovered from the hidden-field edit. The fresh PDF extraction includes both top and bottom turnings and absolute bottom fold 11,450 mm for P04. Checks passed under Chromium on Linux. The author performed the fixes; this reviewer did not change project artifacts.

## V3 final independent review · accepted

Reviewed source commit `2d1d8bf1`; all seven product source hashes in `evidence/v3-freeze.txt` matched, including marks.js `7f587bdebdc53010fe03f0faf948c631da27069c7903cff0ce7d6f5b619dd605`. I inspected the final rendered chalk-check.png and mobile.png. Two visibly marked failing seams agree with the reported +60/−60 mm pair in the inspected example. The planned and observed swatches can be compared separately.

I executed [the independent chalk and scale check](p15_chalk.py). It imports the CLI output, independently specifies expected violations, and checks the entire violation set for six jobs. Cases covered an exact valid plan; opposite signed joins at ±0.0025 mm; exactly half a repeat (positive tie) plus 80 mm overlap; shifting all marks one repeat with preserved joins but 320 mm overrun; all marks displaced by 1 mm with correct joins but first heading wrong; and all four cuts sharing a start (all six pairwise 2,600 mm overlaps). The CLI's 0/2 exit status distinguished valid and conflicting plans.

Using a fresh 390 × 844 Chromium viewport I entered fractional offsets, switched to a 60 mm error, saved the job, opened another preset, restored the saved job, downloaded the marked SVG, printed a fresh A4 ticket PDF and restored the planned starts. The reloaded state and ticket preserved both checked offsets. The SVG contained two red join lines. The printed ticket included the conflict, the signed values and the bottom-fold column. I also printed the downloaded standalone SVG at its declared intrinsic size with Chromium scaling fixed to 100% and inspected the actual vector path in the output PDF using PyMuPDF. The nominal 1,000 mm ruler measured **24.99200 mm** against the expected **25 mm** on paper at 1:40. These measurements check generated print geometry; neither a physical printer nor a real fabric roll was available for calibration.

**Final decision.** /root/p16 independently accepts V3 for the registered single-roll cutting and marked-seam workflow. The V1 discrepancies were replayed after correction. Both the physical-unit calculation and the V3 distinction between proposed cuts and actual marks are covered by independent tests.

Both checks passed again in a temporary project copy on Debian 13 with Python 3.12.14, Playwright 1.62.0 and Chromium 156.0.8078.79, using the CHROMIUM override for the browser flow and PATH discovery for the chalk and print-scale check (24.99200 mm).

Upload-race retest by /root/p16: both earlier checks failed when a temporary fixture delayed file loading by 500 ms; Playwright assertions waiting for the restored roll value and measured marks passed in that fixture and again on the frozen V3 copy, including the 24.99200 mm PDF ruler.
