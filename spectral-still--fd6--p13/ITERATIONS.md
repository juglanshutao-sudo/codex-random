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
