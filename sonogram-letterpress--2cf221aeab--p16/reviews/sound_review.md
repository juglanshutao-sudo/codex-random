# P16 Sonogram Letterpress — independent audio and artist-workflow review

**Verdict at 6b9892ac867d2049631114ee971e5d2f04d76691: revise the export precision and proof title fitting.** Both published miniature compositions and their measured proofs pass. The first issue affects supported high-bit-depth scores, and the second affects user-titled proofs.

**Scope and source.** Batch 20261201-2cf221aeab. I read the blind proof and recorded its interpretation in blind.md first. I unpacked the P16 subtree with git archive at the exact revision into a private /tmp directory, read DESIGN.md, README.md, STAGES.md, press.py, verify.py and the retained evidence, and used only this archive for execution. Python 3.12.14, NumPy 2.3.5, Pillow 13.0.0. The three cited frequency-analysis references are pertinent to coordinate conventions and windowed measurements. The claimed improvement concerns a matched carrier grid, and the project limits decoding to original timing and gain. I did not independently run reference implementations or perform an acoustic listening test.

## Verified from disk

I ran ./verify.sh, then independently decoded the two committed edition.wav files via ffmpeg -v error -i <wav> -f s16le -, without importing press.py. My analysis formed each 256-sample frame at the declared column center, multiplied by a periodic Hann window, and directly evaluated complex sine/cosine sums at the row frequencies. I normalized by the WAV's gain and coherent window gain. Both CLI readbacks match the committed recovered.pgm byte-for-byte and every original normalized score cell exactly. Each WAV has 36,864 signed 16-bit mono samples, 8192 Hz, 4.50 seconds and an absolute peak of 29,490. Both ffplay -nodisp -autoexit runs completed with SDL_AUDIODRIVER=dummy. This verifies player transport only.

| Score | Independent mean absolute error | Maximum | Peak on intended silence | Fraction above 1.005 |
|---|---:|---:|---:|---:|
| Under Current | 0.00001926243371 | 0.000168880436 | 0.000147317865 | 0 |
| Stair Chimes | 0.00002472426937 | 0.000159738040 | 0.000159738040 | 0 |

All published metrics agree with independent values within 1e-12. I wrote silent PCM with identical layouts for both files and ran press.py read. Both output images had exactly zero populated cells. I also replaced only samples [4608, 9216) with zeros. The readbacks removed all 148 original nonzero cells of Under Current in columns 12–23 and all 36 of Stair Chimes. Every other recovered cell stayed identical. This demonstrates a real causal score-to-audio readback.

## Editing checks

I edited a comment-bearing 7 × 2 P2 score with maximum 9 and mixed values 0, 3, and 9, used render and then read, and recovered each value within 1/255. I rendered a 512 × 32 PGM with maximum 65535 and step 1600. It succeeded with maximum measured error 0.00000872. On 12 seeded random 32 × 82 binary plates per tempo (seed 124), short steps 128 and 129 showed maximum analog errors 0.325 and 0.321 respectively, yet all binary cells remained distinguishable at a 0.5 threshold. Default-tempo examples were far cleaner. Truncated WAV, bad gain, wrong layout length, width 513, a missing pixel, out-of-range gray, and fractional pixel edits all returned nonzero. Existing edition and decode destinations were preserved and rejected. For example, removing the final 3 PCM bytes produced “truncated PCM.”

## Findings and acceptance

1. **Medium — faint strokes can disappear in the reusable recovered score.** Run render and then read with this plate: P2, dimensions 4 1, maximum 65535, pixels 0 96 127 220. The measured magnitudes, scaled to 65535, are 0.005, 96.05, 127.19 and 219.55. The WAV preserves the faint strokes, but both output PGM paths write maximum 255 and return 0 0 0 1. Two nonzero strokes disappear. Actual largest source-to-saved-PGM error is 0.00193790, while metrics.json reports 0.00000686 for the underlying measurement. write_plate always rounds to 8 bits. Emit a 16-bit P2 recovered file (or preserve comparable declared precision); document whether metrics refer to measurements or saved samples. Accept when both commands preserve the two nonzero test strokes and the numeric interpretation is clear. Recheck the two example proof/WAV pairs and bundled artifacts after the change.
2. **Low — a valid user title is cropped on the proof.** Running render with --title 'WINDOWS IN WINTER, MOON OVER MOUNTAIN WATER' produces a 1040px proof. Its 43-character header is 1028px wide in the production font and starts at x=44, extending 32px beyond the canvas; ink occupies the final canvas column. The 44-character slice does not account for glyph width. Fit or wrap using Pillow's measured text width. Accept when this full title is visible between the proof margins, without colliding with the duration line.
3. **Blind observation.** The two main images communicated that all major curves survived. The red layer localized differences but could not distinguish additions from softened marks. Its multiplier is explicit, and the sidecar supplies magnitude. This interpretation is consistent with the design's absolute-error convention.

No author code or repository state changed.
