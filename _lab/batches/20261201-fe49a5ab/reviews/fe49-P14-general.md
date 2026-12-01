# P14 independent delivery and signal review

Reviewer P03, 2026-12-01. Reviewed the unmodified archive of 4cbc8bc35f82e0fae3d3089971a09904da0c280e, extracted with git archive and tested in /tmp. CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Linux. Independent of P14 authorship. **Changes required**, two reproduced issues, assigned to P14 author. No source edits made. Audio conclusions below are waveform measurements, without a listening-panel claim.

## Actual use and provenance

- Ran the documented flute command, unit tests (6 passed), FFprobe, and FFmpeg decode of the eight-cycle audition. The returned source interval [3841,8047) and 4142 frames were reproduced. The exported file matched the bundled bytes, SHA-256 b0d6492d3c3cdfe30eba9f49d9319b3a6f1e9e87278f64b58edc3638ee3eb843. FFprobe reported mono 22,500 Hz pcm_s16le, duration_ts 4142. Ledger SHA-256 9845de6e296b807e9811be33826cbd52830d6e178e58b4f394f92b9972f402f0.
- Re-extracted the WAV from the installed SoundFont using the documented script. Input digest c5378b62028c920cb11e4803327983fee2f2cdff5dc89c708e39da417e51c854, sample digest 286c12164a8bf4baa093a93f70f15fe272e6ff9db6cb11657321da470c800c57, byte-identical to the distributed example. Compared attribution and GPL-2 declaration with installed Debian copyright, compared packaged license with /usr/share/common-licenses/GPL-2. Both match. Provenance identifies the edits to the derived audition.
- Generated independent 640-frame stereo recordings in each supported integer width with channel values ((7919k mod 2s)−s, ((2377k+1234) mod 2s)−s), s=2^(bits−1). At 16,384 Hz, start 40:70, end 300:345, floor −120, fades 0 and 16, ran eight CLI cuts. Standard-library wave verified format and reopened PCM bytes; integer-fraction crossfade reconstruction matched every output byte, and each file matched its ledger digest. Frame counts (zero fade, fade 16) were 8-bit (256,240), 16-bit (248,232), 24-bit (230,214), 32-bit (230,214). README gives enough information for this reconstruction.

## 1. Search scores the wrong phase for nonzero fade

The search ranks descriptors at (a,b) before rendering; the blend actually pairs a+k with b−F+k. A legal candidate can reproduce a perfectly periodic input exactly while receiving a much worse score than a candidate that creates a deep amplitude dip. This directly affects the promised sustain-loop cut.

Independent fixture and invocation, from the reviewed project directory:

~~~sh
mkdir -p /tmp/wavecue-review
python3 - <<'PY'
import math, struct, wave
period = [round(24000*math.sin(math.tau*k/64)) for k in range(64)]
with wave.open('/tmp/wavecue-review/sine.wav','wb') as f:
    f.setparams((1,2,16384,0,'NONE',''))
    f.writeframes(struct.pack('<512h',*(period*8)))
PY
python3 -B wavecue.py cut /tmp/wavecue-review/sine.wav --start 64:64 --end 288:320 --fade 32 -o /tmp/wavecue-review/chosen
python3 -B wavecue.py cut /tmp/wavecue-review/sine.wav --start 64:64 --end 288:288 --fade 32 -o /tmp/wavecue-review/alternative
~~~

| Result | End | Score | Frames | Last 32 frames RMS | Entire waveform RMS error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Selected | 320 | 0.000750633 | 224 | 6356.533 | 7040.553 |
| Feasible alternative | 288 | 0.965799429 | 192 | 16970.542 | 0 |

Error computed against the original periodic tone starting at a+F=96, in integer sample units. The source RMS is 16970.542. Selected midpoint samples [−770,774] replace near-peak [23884,24000]. Source WAV SHA-256 fd80782af1406ba75e066ea611fa84177f2df75c0ec1d15d229699d487aecb2b. The 192-frame alternative contains exactly three undisturbed cycles.

Required retest: on the supplied interval, choose an overlap that preserves the periodic signal, keep zero-fade scoring stable, independently verify the multichannel objective and regenerate flute evidence if the selected musical example changes. Nonzero fades should compare the actually overlaid waveforms with weights that reflect their contributions. Arbitrary musical material still needs human listening.

## 2. AC gate loses tiny signals when a large DC component is present

32-bit signed PCM, 256 frames at 8 kHz, alternating +3/−3 LSB around DC offset 0 or 2^30. Each window has mean-removed RMS 3 LSB (about −177.1 dBFS). CLI bounds 32:32 and 160:160, --floor-db -190. Zero-offset signal returns [32,160); otherwise identical AC riding on the positive offset returns "no active boundary". This contradicts the documented mean-removal gate at a supported threshold.

~~~python
import wave, struct
for dc in (0, 2**30):
    with wave.open('/tmp/wavecue-review/dc'+str(dc)+'.wav','wb') as f:
        f.setparams((1,4,8000,0,'NONE',''))
        f.writeframes(struct.pack('<256i',*([dc+3,dc-3]*128)))
~~~

Run the same cut on each file with the documented bounds and floor and separate output directories. Offset WAV digest b09990c655179c47371ebb20a5f8e91e38c9521bacf1888ec7544978e8bec10b. search.active subtracts two almost equal numbers to estimate variance. Use a stable active-window AC computation and verify offset invariance at the allowed lower floors on PCM32; retain the DC-only rejection test.

Reinspection should run both counterexamples, the original documented example, and the width/fade round trip. No objections to the claims for zero-fade waveform fidelity, provenance, executable delivery and the disclosed listening limitation at this version.
