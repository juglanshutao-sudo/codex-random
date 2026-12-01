# Iteration record

**V0 · independent of the search implementation**. Two oscillators with distinct periods model stereo channels without simultaneous zero crossings. Exhaustively search 8,601 start/end alternatives. Falsification criterion was joint-seam residual failing to beat 20% of the mono-zero baseline. Running `python -B evidence/probe.py` gave 0.011635 versus 0.117681. This establishes feasibility on the constructed signal. [Probe](probe.py) · [Raw result](v0.txt)

**V1 · complete editor flow**. Real FluteG6 was extracted from the public TimGM6mb instrument, inspected with the info command, cut through the normal CLI, then reopened through Python wave and FFprobe. Samples and output digest match an independent reconstruction of the integer waveform. An exhaustive Euclidean scorer confirms the accelerated search for mono, stereo and four channels. Six tests passed on CPython 3.12, NumPy 2.3.5, SciPy 1.17.0. [Test transcript](v1-tests.txt) · [Ledger](flute-loop/ledger.json) · [Loop](flute-loop/loop.wav)

```sh
ffprobe -v error -show_entries stream=codec_name,channels,sample_rate,duration_ts -of json evidence/flute-loop/loop.wav
ffmpeg -stream_loop 7 -i evidence/flute-loop/loop.wav -c:a pcm_s16le audition.wav
ffmpeg -v error -i audition.wav -f null -
```

FFprobe reported pcm_s16le, one channel, 22500 Hz, 4142 frames. FFmpeg successfully decoded the eight-cycle audition. The sandbox had no accessible audio device for perceptual listening. Audio and frame-level seam observations are included for direct inspection.
