# Filter Folio · independent systems and artwork review

Reviewer /root/systems, V1 d0b1d159, 2026-12-01 UTC. Source extracted with git archive. Author /root/p11 owns follow-up. Python 3.12.14, NumPy 2.3.5, Pillow 13.0.0, SciPy 1.17.0 and Chromium 156.0.8078.79.

## Artwork observations recorded before reading the explanation

Opened the 1032 × 558 proof sheet and six full-size originals/composites directly. At native 600 × 360, the first image has a sharply silhouetted dogleg pier receding through a flat mountain horizon. The second depicts a foraging shorebird, tightly spaced undulating contours and a branching dark channel. The two diagonals touch and then diverge in the upper right of the overlay. The red/cyan bands give the eye a route through both layers. The window plate reads as a steaming cup against a rainy skyline. Its central cyan mullion crosses the cup and steam and competes with them. The tiny residual previews are almost black at normal scale, making the outlines difficult to locate. Enlarge or crop a marked residual region for the sheet if locating error is its purpose. The full-size views remain available.

## Public workflow and independent checks

Ran fresh CLI render and verify on tide and window. Both returned 0 with 216,000 pixels checked. Tide has 9,442 distinct target pairs and red/cyan RMSE 0.006604/0.003296. Window has 4,989 pairs and RMSE 0.005318/0.001779. Exercised the PNG viewing workflow in Chromium at 1280 × 800 via loopback. All five opened sample views (composite, proofs and error image) rendered at their 600 × 360 native size. On the 390 × 844 viewport the sheet occupied 390 × 210 and a click restored the 1032 × 558 image. Editing and rendering use the CLI.

From scratch made two gray ramps containing the 36 Cartesian pairs of 0,3,75,128,177,255; imported them with folio.py new; renamed the project and deleted original external inputs. Reopened with a custom two-row response and channel bounds [24,37,54] through [128,176,201]. Independent SciPy bounded-variable least squares agreed with all 36 continuous objectives (largest absolute difference 1.11e−16). Total squared two-view error was 6.66169715797 for clamped direct allocation and 6.10206473668 optimized. After identical 8-bit encoding and independent scalar decoding these totals were 6.66169715797 and 6.10207323020. Independently read back the fresh PNG, checked every pair's RGB, conditional sRGB proof byte and both signed CSV residuals. Changing one CSV pixel count from 1 to 2 was correctly rejected with “pair (0, 0): count”. Four existing test cases passed.

Reproduction from an extracted checkout parent: OPENBLAS_NUM_THREADS=1 python -B P11-systems-check.py /path/to/checkout-parent. The script and this review are siblings. It writes temporary files only. Normal examples are recomputed through folio.py render and verify.py, not copied.

## Findings and disposition

1. Quoting the six numeric entries in a custom matrix allows folio.py render to return 0 and emit its entire proof folder, but verify.py on that fresh output returns 1 with TypeError at verify.py line 61. folio.py coerces entries with np.asarray(dtype=float) yet stores the raw strings in report.json. Reject values outside the declared numeric schema before rendering and give row/column location, or normalize them consistently. The round-trip guarantee currently fails for an input the public renderer accepts. Regression should also cover Boolean values.
2. A hand-built 4 × 1 grayscale PNG with 2-bit IHDR and four values 0/1/2/3 was accepted by new. The written contract says 8-bit only. read_gray checks Pillow mode L, which expands these packed pixels. Check source bit depth or document the supported conversion and verify a four-level test. This case produced reasonable values; the defect concerns input validation.
3. The verifier exposed a full Python traceback for the altered CSV and the accepted quoted matrix. A short invalid-proof diagnostic would make recovery easier.

Changes requested on the accepted-but-unverifiable matrix and the bit-depth contract. Independent digital checks cover the two bundled works and one restricted-gamut stress plate. Physical filter calibration, print output and artist usability remain unmeasured.
