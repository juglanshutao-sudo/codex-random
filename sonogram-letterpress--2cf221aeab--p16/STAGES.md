# Implementation record

## V0 · Can adjacent printed rows be distinguished?

A single 256-point frame of bin-8 sine through a symmetric Hann window measured 0.999984897 amplitude at bin 8 and 0.000483758 at the next plate carrier, bin 11. This confirmed the chosen separation of three bins. The production reader uses a periodic Hann and actual round-tripped PCM, with edge fades and envelope changes.

## V1 · From score to playable edition and back

Implemented P2 score parsing, phase-continuous additive synthesis with raised-cosine interpolation, bounded gain, layout-only PCM decoding, measurements, printable original/recovered/error plates, two complete composed miniatures, and fresh-directory CLI checks. Retained the actual source, WAV, recovered image and intensity measurements for both pieces. The verifier checks stimulus isolation by replacing each test WAV with silent PCM and reading again without access to a score.

Used the Codex Designer feat/codex-wish-native workflow, including design methodology and Wish guidance. Compared a scanning-oscilloscope layout (emphasizes playback), overprinted color separation (compact but obscures failures), a matrix of individual sound tiles (breaks temporal continuity), and a three-pull letterpress proof. Chose the latter to compare matching row and column positions directly. Inspected both actual PNGs, found missing glyphs in the first render and inadequate magnification of the residual, then regenerated with simple labels and explicit gain-adjusted error display.

Executed using Python 3 with NumPy 2.3.5 and Pillow 13.0.0. The verification transcript records measured errors and fast-tempo counterexamples. Both WAVs were decoded at 8192 Hz. Default host audio attempted PulseAudio and failed to reach the sink. SDL dummy playback checks the full transport but the session has no audible monitor; no listening-test claim is made. Optical and auditory perception by human users have not been measured.

A fast-tempo edge probe initially lost 0.335 of a full-scale single-column stroke. Calibrating the decoder for the edge fade reduced that error to 0.000213. A checkerboard at that tempo still showed 0.311 peak blur. Shortening the Hann window increased worst-case checkerboard error to 0.400, so the full window is retained. Binary checker cells remained distinguishable at threshold 0.5.

Independent review, V2 fixes and V3 are pending at this snapshot.
