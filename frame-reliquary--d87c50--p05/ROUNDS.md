# Development evidence

## V0 · Can we trust displayed-frame iteration?

On 2026-12-01 `/root/p05` assembled the source-grounded four-frame, three-pixel witness in memory. The test packed fcTL and fdAT directly, once with the IDAT image included and once with a yellow IDAT poster. Both forms had the same expected four frames. Pillow 13.0.0 returned `(127,0,128,191)` for the blue-over-opaque-red sample, and retained that value in the next frame despite PREVIOUS. FFmpeg 7.1.5 yielded `(127,0,128,255)` followed by red, in agreement with straight-alpha arithmetic and the W3C disposal rule. This comparison supports using an explicit framebuffer with a static PNG decoder for individual tiles. The two poster variants alone do not detect poster contamination outside a partial first rectangle, which needs a separate witness.

A static grayscale transparency probe also found that Pillow 13.0.0 decodes a 2-bit sample with value 1 as display value 85, while leaving the transparency key at 1. Its resulting alpha was 255 where the key establishes alpha 0. A 4-bit grayscale key exhibited the same behavior. The implementation must compare against the key at the decoded sample precision.

## V1 · End-to-end export

After registry claim 453, `reliquary.py` implemented chunk validation, isolated static decoding, before-disposal canvas snapshots, exact fractional timing and staged PNG/JSON output. `make_samples.py` authors original inputs. `python3 reliquary.py samples/lantern-shoal.apng evidence/lantern-shoal` wrote seven 240 × 136 PNGs covering 97/60 seconds and produced the committed manifest. Python 3.12.14, Pillow 13.0.0 and FFmpeg 7.1.5 exercised the suite. Five tests passed, including four known-pixel frames under both poster modes, a partial first frame on a blank canvas, low-bit grayscale transparency, and malformed input / existing destination checks. A zero-duration test creates duplicate stream timestamps in FFmpeg; all four displayed pixel buffers are still emitted. Independent project review is pending. The V1 implementation rejects 16-bit data explicitly, and the manifest hashes require manual inspection.
