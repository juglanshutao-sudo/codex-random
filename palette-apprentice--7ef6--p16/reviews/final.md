# P16 · Palette Apprentice V3 final review

Independent reviewer `/root/systems_review`. Product `20261201-7ef6eccb27-P16`, release snapshot `da354ed01579e2bb8232731a041492b2af9bb7f3`. I used Python 3.12.14, NumPy 2.3.5 and Pillow 13.0.0. The independent check is `python3 -B review_probe.py 16` in this report directory.

## Observed evidence

- `python3 -B verify.py` exited 0 with 12 tests. It regenerated the original RGB workflow and verified six emitted comparisons for each of RGB and Lab. The prior all-256-lock fixture reopened all 256 PLTE entries and used index 255. The transparent-input rejection preserved the existing output, and a hardlink aliasing the target was rejected.
- I reproduced the prior inconsistent-winner input with a claimed winning SSE of 3,130,034 and another recorded attempt of 3,085,132. `inspect` now rejects the model with exit 2. The documented edit path clears obsolete fit metadata.
- A new Lab `train → edit → refit → apply` session retained schema 2 and Lab mode on disk. The exact locked entries `#FFBF67` and `#101826` survived into the indexed PNG. An independently implemented scalar D65 Lab transform checked every emitted pixel index on the training image and Wharflight, using first-swatch tie order, and reproduced training SSE 27,824,535,610 in fixed-point squared units. An explicit RGB refit produced the same schema-1 data as the original RGB path. In a synthetic all-locked palette, a blue input landed on the first green swatch under equal RGB distance and on red under Lab.
- I rendered and opened both plates fresh. Their SHA-256 hashes matched the packaged PNGs. In the Lab plate, the swatches and local-error maps are legible, the Wharflight moon visibly flattens, and the warm windows are preserved. The map makes clear that the mean improvement extends unevenly across the picture. [RGB comparison plate](../release-products/palette-apprentice--7ef6--p16/examples/comparison-plate.png) · [Lab comparison plate](../release-products/palette-apprentice--7ef6--p16/examples/perceptual/distance-plate.png)

## Verdict

V3 closes the winning-attempt validation gap and makes Lab a functioning persisted option across training, editing, refit and indexed output. On Wharflight the Lab workflow reduced mean ΔE76 from 3.984 to 3.543 while RGB RMSE rose from 6.830 to 8.256. Although the mean ΔE76 improved, 11,805 pixel errors rose and 8,921 fell. Glass Reef still had mean ΔE76 51.835 in transfer versus 9.322 for Lab-assigned target median cut, and neither locked reference fit recovered the cyan palette. These examples support the tool's constrained reference-art workflow and show its domain limit. No blocking issue found in the tested release scope.
