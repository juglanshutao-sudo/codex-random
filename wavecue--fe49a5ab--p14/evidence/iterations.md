# Iteration record

**V0 · independent of the search implementation**. Two oscillators with distinct periods model stereo channels without simultaneous zero crossings. Exhaustively search 8,601 start/end alternatives. Falsification criterion was joint-seam residual failing to beat 20% of the mono-zero baseline. Running `python -B evidence/probe.py` gave 0.011635 versus 0.117681. This establishes feasibility on the constructed signal. [Probe](probe.py) · [Raw result](v0.txt)

**V1 · complete editor flow**. Real FluteG6 was extracted from the public TimGM6mb instrument, inspected with the info command, cut through the normal CLI, then reopened through Python wave and FFprobe. Samples and output digest match an independent reconstruction of the integer waveform. An exhaustive Euclidean scorer confirms the accelerated search for mono, stereo and four channels. Six tests passed on CPython 3.12, NumPy 2.3.5, SciPy 1.17.0. [Test transcript](v1-tests.txt) · [V1 ledger](flute-loop-v1/ledger.json) · [V1 loop](flute-loop-v1/loop.wav)

```sh
ffprobe -v error -show_entries stream=codec_name,channels,sample_rate,duration_ts -of json evidence/flute-loop-v1/loop.wav
ffmpeg -stream_loop 7 -i evidence/flute-loop-v1/loop.wav -c:a pcm_s16le audition.wav
ffmpeg -v error -i audition.wav -f null -
```

FFprobe reported pcm_s16le, one channel, 22500 Hz, 4142 frames. FFmpeg successfully decoded the eight-cycle audition. The sandbox had no accessible audio device for perceptual listening. Audio and frame-level seam observations are included for direct inspection.

**V2 · independent findings corrected**. P03 tested frozen commit 4cbc8bc35f82e0fae3d3089971a09904da0c280e and identified two failures. A 32-frame fade on a period-64 tone selected the opposite phase, reaching just 6,356.5 LSB RMS against 16,970.5 LSB in the source. PCM32 activity measurement also lost a ±3 LSB signal on a 2³⁰ bias. The corrected search scores every frame and first difference in the actual overlap, and the activity gate removes a local reference before computing variance. P03's tone now selects end 288, with zero waveform error across three cycles and the source RMS intact. ±3 LSB activity passes at −190 dBFS on zero, positive and negative biases. Constant DC remains excluded. On 3-channel data four separate exhaustive oracles (fade 2, 9, 35 and 79) agreed with the selected pair and numerical score. [Signed independent findings](review-v1.md) · [V2 tests](v2-tests.txt)

**V3 · render and measure the repeat**. Added an audition command that verifies the recorded cut against both WAVs and publishes consecutive cycles, with measured crossfade energy and correlation in each channel. Running it on the preserved V1 and current flute bundles measures the same real editing task before and after the correction.

| Flute measurements | V1 | V3 |
| --- | ---: | ---: |
| Source cut [start, end) | [3841, 8047) | [3843, 8054) |
| Frames per cycle | 4142 | 4147 |
| Crossfade RMS / source-power RMS | 0.886034 | 0.999146 |
| Centered overlap correlation | 0.402496 | 0.995660 |

The V3 implementation also checks damaged WAVs, a mismatched source and pre-existing destinations. Eleven tests passed. The repeated export reopens as 33,176 mono frames at 22,500 Hz in FFprobe, and FFmpeg decodes it successfully. The archived V1 bundle remains readable through the new audition command. Listening remains a user-side verification in this audio-device-free environment.

[Current measurement](flute-check.json) · [Archived measurement](flute-v1-check.json) · [V3 tests](v3-tests.txt) · [Eight-cycle WAV](audition.wav)
