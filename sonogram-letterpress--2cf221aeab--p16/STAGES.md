# Implementation record

## V0 · Can adjacent printed rows be distinguished?

A single 256-point frame of bin-8 sine through a symmetric Hann window measured 0.999984897 amplitude at bin 8 and 0.000483758 at the next plate carrier, bin 11. This confirmed the chosen separation of three bins. The production reader uses a periodic Hann and actual round-tripped PCM, with edge fades and envelope changes.

## V1 · From score to playable edition and back

Implemented P2 score parsing, phase-continuous additive synthesis with raised-cosine interpolation, bounded gain, layout-only PCM decoding, measurements, printable original/recovered/error plates, two complete composed miniatures, and fresh-directory CLI checks. Retained the actual source, WAV, recovered image and intensity measurements for both pieces. The verifier checks stimulus isolation by replacing each test WAV with silent PCM and reading again without access to a score.

Used the Codex Designer feat/codex-wish-native workflow, including design methodology and Wish guidance. Compared a scanning-oscilloscope layout (emphasizes playback), overprinted color separation (compact but obscures failures), a matrix of individual sound tiles (breaks temporal continuity), and a three-pull letterpress proof. Chose the latter to compare matching row and column positions directly. Inspected both actual PNGs, found missing glyphs in the first render and inadequate magnification of the residual, then regenerated with simple labels and explicit gain-adjusted error display.

Executed using Python 3 with NumPy 2.3.5 and Pillow 13.0.0. The verification transcript records measured errors and fast-tempo counterexamples. Both WAVs were decoded at 8192 Hz. Default host audio attempted PulseAudio and failed to reach the sink. SDL dummy playback checks the full transport but the session has no audible monitor; no listening-test claim is made. Optical and auditory perception by human users have not been measured.

A fast-tempo edge probe initially lost 0.335 of a full-scale single-column stroke. Calibrating the decoder for the edge fade reduced that error to 0.000213. A checkerboard at that tempo still showed 0.311 peak blur. Shortening the Hann window increased worst-case checkerboard error to 0.400, so the full window is retained. Binary checker cells remained distinguishable at threshold 0.5.

## V2 · Revision following independent review

Reproduced both findings against the frozen code. The four-level P2 specimen (0, 96, 127, 220 out of 65535) exported 0, 0, 0, 1 at 8 bits and the 43-character uppercase title left ink in the final canvas column. Both output commands now persist 16-bit P2 graymaps, and the report rereads the resulting file to distinguish saved from pre-quantization metrics. Pillow-measured line breaks retain all characters, move following panels down, and keep the font size. Long unbroken words split on measured boundaries. The targeted verifier recovers all four faint levels exactly, checks mean/peak errors against the actual saved score, and finds both wrapped title lines within their margins.

## V3 · Distinguish excess signal from missing strokes

The blind reader could see small errors but could not tell whether a stroke gained or lost signal. The final proof separates positive residuals in rust from negative residuals in blue and prints the absolute peak next to the magnification. The JSON identifies the corresponding pitch, time and score cell. On Under Current the largest saved deviation is a loss of 0.00016785 at 1792 Hz, column 71. On Stair Chimes it is an excess of 0.00015259 at 1984 Hz, column 53. Opened both revised proofs and checked label placement and pigment distinction. Re-rendered both works and byte-compared the WAV masters to their original versions.

Ran ./verify.sh after the changes. It passed both edition round trips, faint levels, title margins, silence substitutions, truncated PCM, malformed inputs and short-step counterexamples. Independently exercised SciPy's signal.stft and WAV reader on both editions. The optional command python3 evidence/check_reference.py reproduced both pre-quantization magnitude errors to within 1e-12 (SciPy 1.17.0). Short-column smear and the unavailable acoustic monitor remain the limits described above. Independent retest is pending at this snapshot.
