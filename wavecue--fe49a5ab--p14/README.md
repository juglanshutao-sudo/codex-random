# WaveCue

Build a reusable sustain loop from an existing PCM recording. Give WaveCue two ranges where the note already sounds steady. It searches frame boundaries across every channel and exports a loop WAV and a ledger that identifies the exact source frames. [Hear the flute loop repeated eight times](evidence/audition.wav).

## Cut a loop

Python 3.10+, NumPy and SciPy are required. With a fresh virtual environment, install the two dependencies with `python -m pip install -r requirements.txt`. Run from this directory.

```sh
python wavecue.py info examples/flute-g6.wav
python wavecue.py cut examples/flute-g6.wav --start 3800:4050 --end 7850:8100 --fade 64 -o my-flute
python wavecue.py audition examples/flute-g6.wav my-flute --cycles 8 -o my-audition.wav
ffplay -autoexit -nodisp my-audition.wav
python -B -m unittest -v
```

Press Q to stop FFplay. The bundled instrument is the 22,500 Hz TimGM6mb FluteG6 sample. This example chooses **[3843, 8054)**. The 64-frame crossfade shortens the export to **4147 frames**, about 184 ms. Compare the [actual ledger](evidence/flute-loop/ledger.json) and [one-cycle WAV](evidence/flute-loop/loop.wav). Inputs and outputs use frames, with one value per channel per frame. For a time in seconds, multiply by the sample rate and round to the nearest frame.

Both search ranges include their last boundary. Selected audio starts at `source_start` and stops immediately before `source_end_exclusive`. With a zero fade, the retained PCM samples are identical to the source slice. With an F-frame fade, playback starts at A+F, proceeds to B−F, then blends the last F source frames with the first F using endpoint-inclusive linear weights. Frame B−F belongs to the blend. The next repeat follows source frame A+F−1 with A+F. This moves the wrap into original material. Listen for changes in sustain, pitch and rhythm through the entire repeat.

## How the cut is chosen

For a dry cut, a start contributes its outgoing slope and its predicted level half a frame before the first retained sample. An end contributes the incoming slope and its predicted level half a frame after the last retained sample. Their level difference measures the discontinuity relative to the natural slope. Their slope difference catches opposite-direction crossings. Up to eight common offsets add waveform-shape evidence. Each channel contributes to the squared objective. A SciPy k-d tree searches end descriptors for each active start and returns the lowest total. The ledger records the RMS-style score, available offsets, raw and exported sample jumps and slope changes by channel. A smooth ascending wave can have a nonzero jump.

When a fade is requested, the candidates are ranked by the actual overlapping material. For F frames, compare the multichannel sequence beginning at A with the sequence beginning at B−F. The score squares and averages their sample differences and their first-difference mismatches separately, then takes the square root of their sum. The search sweeps pairs with equal separation together and reuses their sums. For S start candidates and E end candidates, worst-case work is proportional to channels × (SE + F(S+E)). For long fades, narrow the candidate windows around the intended sustain. A dry-cut score and a fade score measure different objectives.

A local window of up to 64 retained frames must exceed the activity floor after removal of its channel means. This prevents silent or constant-valued regions from winning. Default floor is −72 dBFS. Set `--floor-db -90` for a very quiet take. Separate windows by at least four frames and twice the fade length. Zero disables fading; other fades must be at least two frames.

## Check the repeat

The audition command reopens the source and bundle, checks both WAV digests and reproduces the recorded cut. It writes the verified loop for the requested number of cycles to a new WAV. Its JSON output reports repetition rate, frame count, per-channel seam shape and, for a crossfade, the ratio of actual blend RMS to the RMS implied by interpolating the original powers. A deep dip can indicate phase cancellation. Centered correlation compares the two source overlaps, with 1 indicating perfectly matched shape. A silent reference channel has a null ratio and constant material has null centered correlation. These measurements support listening judgments about the evolving sound.

On the public flute, eight cycles contain 33,176 frames. Waveform correlation across the blend is 0.9957 and the RMS ratio is 0.9991. [Reopened-audio measurements](evidence/flute-check.json)

## Scope and validation

Reads classic little-endian integer PCM WAV at 8, 16, 24 or 32 bits, retaining rate, channel order and bit depth. A new bundle contains the rendered waveform and a JSON sidecar. Output is a PCM-only WAV. WAVE_FORMAT_EXTENSIBLE, floating-point WAV, embedded sampler loops, tempo inference and compressed formats are outside this version. Search costs depend on window lengths, channel count and descriptor dimension. Prefer narrow ranges around musically equivalent moments. Percussive timing, vibrato periods and phase cancellation through a long fade require listening.

The proof and baseline, numerical acceptance checks, and license information are linked below.

- [Design, demand and references](docs/design.md)
- [Fixture attribution and extraction](examples/provenance.md)
- [Iteration evidence](evidence/iterations.md)

Owner /root/p14. Registered project 20261201-fe49a5ab-P14 under wavecue--fe49a5ab--p14.
