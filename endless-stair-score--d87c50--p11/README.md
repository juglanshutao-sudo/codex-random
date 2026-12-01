# Endless Stair Score · 无尽楼梯配乐器

Compose a stereo riser that can hover on a dramatic beat, change colour and fall away. Sound designers edit section lengths, pitch travel and five timbre or mix controls in a text score. Rendering produces a PCM WAV ready for a DAW and a frame-accurate cue sheet. P11 · category D · lead `/root/p11` · registration 459.

**先听成品。** 原创短曲《第三层平台》用 27.5 秒完成上行、悬停和下行。编辑乐谱中的时长、八度位移和音色，再次渲染即可得到新的立体声母带与逐段时间表。[立体声 WAV](examples/the-third-landing/cue.wav) · [可编辑乐谱](examples/the-third-landing.json) · [时间表](examples/the-third-landing/timing.csv)

![Spectrogram of The Third Landing. Octave bands rise, hover at 12.5 seconds, then retreat.](evidence/spectral-plate.png)

## Play, edit and render

Run from this project’s directory with Python 3.10+ and NumPy installed. Tested with Python 3.12.14 and NumPy 2.3.5. FFplay 7.1.5 is optional for playback. Any PCM WAV player can open the supplied piece.

```sh
python3 -m pip install -r requirements.txt
ffplay -nodisp -autoexit examples/the-third-landing/cue.wav
cp examples/the-third-landing.json my-score.json
# In my-score.json, extend "Exit light" from 1.5 to 3 seconds.
python3 stair.py my-score.json my-take
python3 inspect_cue.py my-score.json my-take
ffplay -nodisp -autoexit my-take/cue.wav
```

The extra 1.5 seconds holds the pitch while the high, wide brass timbre narrows and darkens. All following cue markers move 48,000 frames at the example rate. Choose a new output directory to keep each take. The interface is an offline score compiler. For editing history use the usual save/undo features of your text editor.

## Score notation

Each section needs a name, seconds and signed `travel_oct`. A value of 2 climbs two octaves across the section. Zero holds the pitch. Negative travel descends. Only the first patch needs all five controls. Any control in a section is its **arrival** value. Unspecified controls keep their previous setting. The engine gently eases the controls between endpoints, including through the hold.

| Control | Range | Audible role |
| --- | --- | --- |
| `center_hz` | 90–1600 Hz | Center of the register envelope. Move it up to bring upper voices forward. |
| `span_oct` | 1.5–4.5 octaves | Half-width on either side of the register center. Wider spans expose more octaves. |
| `reed` | 0–1 | Add third and fifth harmonics for a brighter, reed-like edge. |
| `stereo` | 0–1 | Place lower voices toward the left and higher voices toward the right. Zero centers every voice. |
| `level` | 0.02–1 | Relative output gain. A fixed headroom allowance preserves changes between renders. |

Set the optional per-section `motion` to `steady` (default), `push`, or `brake`. At half the section duration these shapes have traveled one-half, one-quarter, or three-quarters of the total pitch distance, respectively. `push` accelerates from rest. `brake` slows to rest. Both work in either direction and arrive at the same written endpoint. The compiler enforces the 4 octaves/s limit on the fastest instant of a curve.

Sample rates in Hz are 16000, 22050, 24000, 32000, 44100 or 48000. A score contains 1–512 sections, each 0.15–120 s, up to 900 s total. Pitch travel is bounded at ±64 octaves per section and 4 octaves/s. Cumulative wall-clock times round to the nearest frame. CSV frame ranges include the start and exclude the end.

## The Third Landing

The opening rises through a doorway at close range. At 3.50 s, the register broadens and third/fifth harmonics enter as the steps accelerate. At 9.50 s the apparent climb steepens again. At 12.50 s the pitches hang in place for 1.50 s while the high voices recede. A counterweight starts down at 14.00 s. The body broadens once, folds into a lower register at 20.50 s and settles toward the center at 25.25 s. The outer 45 ms and 120 ms fades suit a one-shot cue.

### Freight Return · an edited take

This 9.25-second cut reshapes three motifs from the original. The brass climb starts almost still then gathers speed. The exit light holds for 0.60 s, the falling counterweight brakes into a centered hold, and the level drops to 0.16. At 1.75 s the climb has covered 0.45 octaves of its 1.8-octave travel. At 6.15 s the descent has already covered three quarters of its 2.35 octaves. [Play the edited take](examples/freight-return/cue.wav) · [Editable score](examples/freight-return.json) · [Timing sheet](examples/freight-return/timing.csv) · [Spectral print](evidence/freight-spectrum.png)

```sh
python3 stair.py examples/freight-return.json freight-take
python3 inspect_cue.py examples/freight-return.json freight-take
python3 capture_playback.py freight-take/cue.wav
python3 verify_edits.py
```

## Synthesis and checks

The oscillator bank tracks unwrapped log-frequency, so crossing an octave changes which voices are prominent. Steady travel follows an exponential-frequency glide with a closed-form phase integral using `expm1`. Curved travel follows a quadratic path in log pitch and integrates each sample interval at its midpoint. Both paths carry fractional phase between blocks, rate changes, holds and reversals. A raised cosine in log frequency makes voice entries and exits smooth. Equal-power panning separates registers. Per-harmonic filters taper partials toward silence between 36% and 46% of sample rate. Samples are normalized by the active register weights and the instrument’s bounded harmonic sum before PCM quantization.

```sh
python3 proof.py
python3 test_score.py
python3 inspect_cue.py examples/the-third-landing.json examples/the-third-landing
python3 capture_playback.py examples/the-third-landing/cue.wav
# Optional companion print (requires Matplotlib)
python3 spectral_plate.py examples/the-third-landing my-spectrogram.png
```

The inspector reopens the delivered WAV and recomputes ledger boundaries from the score. It looks for at least two peaks within 38 cents of the scored octave family at section midpoints and around octave crossings. Each probe checks energy in both channels, side-to-mid RMS against the written width, and signed left/right power balance against the scored placement of each register. A centered patch permits one PCM count of channel difference. The inspector compares curvature at each splice with nearby audio, checks format, peak and clipping, and returns a nonzero exit on failure. These finite-window tests can flag very fast, low-register sweeps as inconclusive. The measured results characterize the recording. Listener perception and physical speaker reproduction remain unmeasured.

See [rounds and measured results](ROUNDS.md), [original cue checks](evidence/original-final-analysis.json), [edited cue checks](evidence/freight-analysis.json), [controlled edit trials](evidence/edit-trials.json), [captured playback comparison](evidence/playback.json), and [creative-workflow evidence, benchmarks and asset terms](REFERENCES.md).
