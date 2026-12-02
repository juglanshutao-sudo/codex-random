# P16 · Palette Apprentice independent review

Reviewer `/root/systems_review`. Product `20261201-7ef6eccb27-P16`, V1, frozen revision `049e542f55b881af4c82c8a9e4d5e806e8b31b24`. I tested with Python 3.12.14, NumPy 2.3.5 and Pillow 13.0.0. The independent probes are reproducible from this review directory with `python3 -B review_probe.py 16`.

## Blind plate review

I opened only the comparison plate before inspecting documentation or code. The cream catalogue treatment and paired coastal scenes make the swatches and individual regions easy to compare. The Wharflight transfer retains the lighthouse windows and the sun's warmth better to my eye than the target median cut, though the upper sky bands flatten. Glass Reef makes the domain mismatch immediately visible. The reference palette turns bright water copper and taupe, and the target median cut largely holds the cyan and violet. The fixed corner grid is an intentionally severe control. The modest related-target gap to median cut carries more information about the transfer. I could see both lock labels in the artwork. The actual saved RGB values required a file check.

## Observed evidence

- `python3 -B verify.py` exited 0 with nine tests and reproduced the V0 probe, both example reports, emitted PNG errors and reopen identity.
- In a new directory I ran `train → inspect → edit → refit → apply → compare` through the CLI. The first two model entries retained exact locked RGB values `[255,191,103]` and `[16,24,38]`. The emitted PNG was mode P and began with those exact PLTE bytes. The reopened Wharflight PNG and comparison transfer had equal bytes.
- Independently summing the RGB squared pixel differences on the six emitted PNGs reproduced all report values. Wharflight transfer/grid/median cut yielded 3,009,103 / 356,029,736 / 5,564,018. Glass Reef yielded 432,671,830 / 289,315,148 / 27,741,800. Recorded mean ΔE76 values for transfer versus median cut were 3.984 versus 4.047 on Wharflight and 52.668 versus 9.421 on Glass Reef.
- A fresh 256-lock model used the RGB sequence `#000000` through `#FF0000` in the red channel. Applying it to a 16 × 16 target containing each color once yielded all indices 0–255 and the exact complete PLTE. Applying to a PNG with alpha 254 exited 2 and preserved an existing output. An output hardlink aliasing the target was also rejected.

## Finding

A manually edited model can carry contradictory fit provenance. I copied a fresh refitted model, set `training.winning_attempt` to 1, added 1,234 to that attempt's SSE, set the summary SSE to the new value and matched its codebook size to the saved swatches. `inspect` accepted and printed a winning SSE of 3,130,034 while another recorded attempt listed 3,085,132. This does not change the color mapping, but it makes the displayed fit record unreliable for a hand-edited or corrupted file. Validate the declared winner against the same SSE, codebook-size and attempt-order rule used by `fit`. The documented `edit` command clears earlier provenance and did not exhibit this issue.

## Value against precedent

Aseprite's indexed workflow provides the practical use case. K-means quantization and median cut are established. The improvement here is a small, reproducible workflow that constrains exact RGB8 centers during a refit, transports the same ordered codebook to another image and puts those colors into the actual PNG index table. The result makes palette continuity inspectable in an image editor. The artistic advantage is demonstrated on one deliberately related pair. The distant image provides a convincing failure example, and the review makes no inference about an uncurated image collection.

Verdict. The locked-codebook and indexed export workflow worked across the tested paths, including the full color budget. The fit metadata could validate its internal winner claim more strictly.
