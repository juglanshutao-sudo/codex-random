# Development record

## V0 · adjacent-frame probe · 2026-12-02 UTC

**Question.** Can an overlapping FFT recover the phase rotation of an off-bin carrier accurately enough for a scored hold? At 16 kHz with 1024-sample windows and 256-sample hops, the nearest bin to 443.2 Hz sits at 437.5 Hz. Set the acceptance window at 0.02 Hz. Directly synthesized two adjacent windowed frames, measured the peak bin's wrapped residual and obtained 443.19998233 Hz. This established the frequency estimator before writing a renderer. The first console run revealed that NumPy scalar Booleans need conversion for JSON. After conversion the saved probe completed successfully. [Probe](evidence/probe.py) · [Raw output](evidence/v0.json)

## V1 · reproducible composition · 2026-12-02 UTC

**Change.** Implemented the full PCM source → score → normalized OLA → PCM/ledger path, cumulative sample timing, effect-preserving forward and reverse travel, downmix, error validation, revision saving and new-file publication. A short audio score is the user-facing work. Four compositional forms were considered: a drone of one held strike, an attack-by-attack rhythmic sequence, a monotonic sweep through a bowed chord, and a return through the chord after holding its noise burst. Chose the return form because a second pass through the same source region makes duration and direction perceptible from the paired score and sound. These were design alternatives, not claims of audience testing.

**Operated the tool.** Authored a five-second dry source with three strikes, overlapping bowed pitches and a noise brush. Its nine-gesture score takes 11.30 seconds. Used the CLI edit command to lengthen the captured brush from 0.78 to 2.18 seconds. This moves the return gesture and subsequent output ranges by 30,870 samples. Both renders, both maps, and source generation are in [examples](examples). The first draft started at 0.1253 full scale. To avoid that 4,105-LSB abrupt onset against silence, authored a 0.23-second lead-in glide and shortened the following hold. In the final master the first and last samples both equal zero.

**Executed checks.** Linux, Python 3.12.14, NumPy 2.3.5 and FFmpeg 7.1.5. Run the commands in the [README](README.md). The waveform measurements read quantized output from the WAV files. Checks use interpolated time-domain zero crossings, projection onto known sinusoidal frequencies, sample comparison and cumulative impulse energy. They are separate from the phase estimator.

| Control | Recorded result |
| --- | --- |
| 443.2 Hz hold, compare central 1.5 s | Input 443.20000019 Hz. Freeze 443.20000654 Hz. Naive repeated 1024-sample frame 453.12455 Hz by ascending-cycle count. Hold/original RMS 0.99991. |
| Unit-speed chirp plus steady carrier | Inside the 1024-sample margins, all 29,952 PCM samples match. |
| Continuous 311→701 Hz morph | Target/other component 122.63 dB at opening, 107.48 dB at closing. Exact 31,260 samples. Join steps 0.01404 and 0.03714 full scale, against adjacent 99th-percentile steps of 0.03659 and 0.04126. |
| Single impulse, 2× duration | Central 90% energy spans 16.06, 66.44 and 284.94 ms at FFT sizes 256, 1024 and 4096. This demonstrates the attack-smearing cost of long windows. |
| Delivered masters | FFmpeg decoded the entire source and both renders. Decoded PCM exactly matched Python wave in each case. All SHA-256 bindings verified. Original composition peak 0.41278, RMS 0.09174. |
| Full workflow | Nine tests passed, including byte-identical replay, stereo 24-bit sign extension, one-sample silence, tiny reverse glides, source range rejection and fresh-name guarantees. |

**Audition boundary.** The live player attempted playback but PulseAudio returned `pa_write() failed … Operation not permitted` and the machine exposed no sound device. A directly submitted excerpt returned “audio content omitted because you do not support audio input”. FFmpeg decoded the final audio at its native sample rate and format. No perceptual verdict is claimed. The checked-in source, both masters and their scores allow direct A/B listening on a device with a speaker. Musical quality, wide-stereo preservation and subjective transient definition remain outside the measured evidence. Independent review pending.

[Raw controls](evidence/v1-measurements.json) · [Final master measurements by gesture](evidence/v1-decode.json) · [Workflow results](evidence/v1-tests.txt)

## V2 · exact score boundaries · 2026-12-02 UTC

**Review finding and reproduction.** Independent reviewer `rv_systems` exercised the V1 freeze at `08d29cfe92f43b4630db24a2e5574ee7e6c92275`. At 8,000 Hz a single hold of `"0.00018749999999999999999999999999999999999"` seconds lies just below 1.5 frames. The reviewer measured two frames in the WAV and ledger. The owner reproduced two frames before changing code. Python's default 28-digit Decimal arithmetic rounded the multiplication across the half-sample boundary.

**Correction and retest.** Parse each time to an exact rational, accumulate durations exactly and round once per boundary. Retain long literal digits for unquoted JSON numbers and validate source bounds before converting to analysis coordinates. A 4096-decimal-place limit bounds denominator construction. The reviewer's original checker returned `P13 Fraction reference 1 rendered 1` on the updated implementation. Added CLI tests for quoted and unquoted values below, on and above the tie, cumulative offsets and an excessive exponent. Old signal checks reproduced exactly. [Ten-test V2 log](evidence/v2-tests.txt)

## V3 · scored transient extraction and reinsertion · 2026-12-02 UTC

**Production gap.** V1 smeared a single transient over 66.44 ms with the 1024-point FFT. Shortening the whole window gives up frequency resolution even during sustained material. Added optional per-source attack markers. Each extracts a tapered waveform from the spectral input; the exact-rational source path schedules the original-speed event at each crossed center. Forward/reverse visits, arrival at a held marker, score edges, unit-speed reconstruction, overlapping source windows and re-rendering of existing scores have executable checks. The original score syntax and both original master WAVs reproduce byte-for-byte.

**Measured outcome.** Ran `python evidence/attacks.py` through the WAV-to-WAV path at 16 kHz, FFT 1024 and a 2× duration glide. On an isolated impulse the 5–95% energy span fell from 66.4375 ms to one sample (0.0625 ms), with the peak at sample 32,000 rather than 32,256. For an asymmetric 3.5 ms decaying burst, the central span fell from 64.1875 to 1.0625 ms. L2 error relative to the reference dry waveform placed at the score crossing fell from 1.29122 to 0.01314. A forward arrival at sample 8,000 and a reverse crossing at 28,000 each triggered exactly once. These controls use known isolated events and do not establish an improvement on every musical source. [Fixtures and analysis](evidence/attacks.py) · [Raw measurements](evidence/v3-attacks.json)

**Failure evidence.** Deliberately marking the middle of a 438.1 Hz sustained tone produced short-time RMS values from 0.326 to 1.412 of dry RMS around the crossing. The same unmarked scan ranged from 0.943 to 0.968. The marker extracts everything near it, including any background tone. Continuous pitched material and a sustained hold of the very attack being removed are poor uses for this option. Markers require author judgment.

**Delivered master and checks.** `python spectral_still.py render examples/plate.wav examples/thaw-marked.json variation.wav` produced 249,165 samples with five crossings for three markers. FFmpeg decoded the new [master](examples/thaw-marked.wav), verifying WAV bytes against its map and producing peak 0.41959 and RMS 0.09222. The previous masters' SHA-256, lengths and signal metrics were unchanged. The owner also reran the independent reviewer's public-CLI replay/dyad checker and obtained byte-identical old masters and the previous 367.1875/811.4014 Hz estimates. Thirteen tests passed, including tagged unit-speed reconstruction at 2e-7 absolute tolerance in the signal interior. No functioning listening device was available for subjective A/B evaluation. [Fresh decoder output](evidence/v3-decode.json) · [Final workflow log](evidence/v3-tests.txt)
