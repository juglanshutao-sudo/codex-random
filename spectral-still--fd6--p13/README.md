# Spectral Still

Freeze the ringing tail of a metal strike, draw it into a chord, then travel backwards through the source while the captured pitches continue sounding. Spectral Still turns a short integer PCM WAV and a text score into a mono composition with a sample-range ledger.

Listen to the five-second [original plate and bowed chord](examples/plate.wav), the eleven-second [The Thaw Index](examples/thaw.wav), and a [variation with a longer noise hold](examples/thaw-long.wav). The [score](examples/thaw.json) and [render map](examples/thaw.ledger.json) travel with the audio.

## Try the score

From this directory, use Python 3.11+ with NumPy. Install with `python -m pip install -r requirements.txt` if needed.

```sh
python spectral_still.py inspect examples/plate.wav
python spectral_still.py render examples/plate.wav examples/thaw.json my-thaw.wav
python spectral_still.py edit examples/plate.wav examples/thaw.json the-rough-edge my-score.json --duration 2.18
python spectral_still.py render examples/plate.wav my-score.json my-long-thaw.wav
```

Open the WAV files in a player, or run `ffplay -nodisp -autoexit my-thaw.wav` on a machine with audio output. At 6.05 seconds the source brush stops moving. The edited version holds it for another 1.4 seconds before the score returns through the chord. Original and revision take 249,165 and 280,035 samples respectively at 22,050 Hz. To start with your recording, run `python spectral_still.py new input.wav draft.json`. For all options run `python spectral_still.py --help`.

## Write a phrase

```json
{
  "format": "spectral-still/1",
  "title": "Turn",
  "fft_size": 1024,
  "start_s": 0.3,
  "gestures": [
    {"id": "ring", "type": "hold", "duration_s": 1.15},
    {"id": "travel", "type": "glide", "duration_s": 2.1, "to_s": 0.9},
    {"id": "return", "type": "glide", "duration_s": 0.8, "to_s": 0.32}
  ]
}
```

Each gesture starts at the previous destination. A hold keeps the current analysis position fixed. A glide moves linearly to `to_s`, measured in seconds from the beginning of the source. Destinations may advance or recede. A glide into silence gives a controllable release. Use a quiet first position and glide to the first sounding frame for a soft attack. A scored freeze on a loud frame can begin abruptly.

The score accepts seconds as JSON numbers or decimal strings. Input parsing preserves the written decimal value in both forms. Timing and bounds checks use exact rational arithmetic. Nonzero times support up to 4096 decimal places. On saving a revision, literals that would lose digits as floats are written as decimal strings. Cumulative gesture boundaries round to the nearest output sample with ties rounded up. Each gesture must contribute at least one sample. The source grid spans zero through the recording's duration, inclusive. The upper endpoint places the center of a zero-padded analysis window just past the last recorded sample. Gestures shorter than one synthesis hop still occupy their scored sample spans. The hop and overlapping windows limit how sharply they appear in the sound.

`edit` writes a fresh revision. Use `--duration` on any gesture and `--to` on a glide. To add, reorder or delete gestures, edit a copy of the JSON. Rendering an earlier score restores that version. Every render writes a new WAV and a companion `.ledger.json`. The optional `--ledger MAP.json` sets the map's path. Use fresh destinations. Ledger intervals are half-open output sample indices, and source positions are fractional input-frame indices. SHA-256 binds the exact score bytes, source file and exported WAV.

## Keep a short attack at its original speed

Listen to the [marked-attack interpretation](examples/thaw-marked.wav) alongside the [spectral version](examples/thaw.wav). Both take 11.3 seconds. The [marked score](examples/thaw-marked.json) sets aside short windows from the first two strikes and the brush. Compare the brush crossing near 6.04 seconds and the return near 6.84 seconds. [Placement ledger](examples/thaw-marked.ledger.json)

To protect an event, add an optional top-level `attacks` array to the JSON. A marker such as `{"id":"tap","at_s":0.124,"radius_s":0.012}` extracts a 24 ms Hann-tapered section centered on the attack. Listen to the source and put the marker on the peak you want to retain. The center and radius round to the nearest source sample. Windows must fit inside the source and may not overlap. Scores support up to 128 markers with radii of up to a second.

The renderer subtracts the marked section from the source, processes the remaining signal spectrally, then mixes the section back at its original speed each time a glide arrives at or crosses the center. Both forward and reverse travel play the short attack forward. A hold at the marker sustains the residual spectrum. A glide leaving a marker starts without re-triggering it. The final output crop may trim an event at the beginning or end. The map records each source center, radius, gesture and scheduled output center. Overlapping events in output time are summed with the normal whole-piece peak check.

Choose selective markers. A twofold stretch of our isolated impulse spread its central 90% energy across 66.44 ms. Marking the impulse restored its one-sample width, 0.0625 ms. Marking a continuous pure tone caused local level swings because the extraction captured part of its pitched waveform. [Raw impulse, burst and false-marker controls](evidence/v3-attacks.json)

## Signal path

The reader averages up to 32 channels of 8-, 16-, 24- or 32-bit integer PCM into mono. Anti-phase stereo can cancel on downmix. Analysis uses centered periodic Hann windows with a quarter-window hop. For each bin, subtract its expected phase advance from the phase difference between adjacent frames, wrap the residual, then restore the expected advance. Each output frame interpolates magnitudes and phase advances across adjacent source frames. Output time always advances forward, even on a reverse glide. Phase is initialized from the source and accumulated across gesture boundaries. Inverse FFT, Hann synthesis and pointwise window-energy normalization reconstruct the output. Gain is preserved until a peak would exceed the positive limit of 16-bit PCM, when one gain factor applies to the whole piece.

Choose a power-of-two FFT size from 128 to 8192. Try 256–512 for a short attack and 2048–4096 for more separation between low partials. Centering pads the edges with silence. Rapid transients, noise and nearby crossing pitches can spread or lose definition. The engine tracks each bin independently, so polyphonic freezes can develop phase coloration. The phase-vocoder identity and carrier results below describe controlled fixtures. They do not measure listening preference.

Analysis reads one complete downmixed source into RAM, capped at 80 million frames. A marked score also needs a residual source copy and its extracted sections. Synthesis uses a bounded spectrum cache and overlap window. A temporary float stream takes four bytes per output sample and the final WAV takes two. Output is capped at one billion sample frames. Temporary and destination files share their respective destination directories and require a filesystem that supports hard links. Two competing exports cannot overwrite each other. On a handled publication error the earlier name is withdrawn. An abrupt process kill between the two links may leave a WAV without its companion map. Playback, sound capture, and floating-point WAV decoding are outside the CLI.

## Check the work

```sh
python evidence/probe.py
python -m unittest discover -s tests -v
python evidence/measure.py
python evidence/attacks.py
python evidence/decode.py
```

The first four commands require only Python and NumPy. The last also needs FFmpeg on PATH. Thirteen workflow tests cover score revisions, output collisions, PCM channel decoding, damaged input, sub-hop phrases, long decimal timing, silence, marked-event crossings, attack-window validation and signal controls. See [development notes](ITERATIONS.md), [spectral controls](evidence/v1-measurements.json), [decoded masters](evidence/v3-decode.json), and [test log](evidence/v3-tests.txt).

## Provenance and references

The source, the composition, its score and variation, all fixtures, code and documentation were authored for this project. The deterministic [source generator](examples/make_source.py) synthesizes the inharmonic plate, bowed tones and noise brush. Run `python examples/make_source.py /tmp/new-plate.wav` to rebuild it. Code, documentation and original demo material are distributed under the [MIT license](LICENSE). NumPy is a separately installed BSD-licensed dependency. FFmpeg is an optional external decoder and player.

- Csound offers live per-bin amplitude and frequency freeze. Here a compact score controls both quantities from one source position. [Csound pvsfreeze](https://csound.com/docs/manual/pvsfreeze.html)
- Olli Parviainen describes time-domain and frequency-domain approaches to time and pitch scaling. The control suite compares an off-bin carrier with repeated PCM from a short frame. [Time and pitch scaling](https://www.surina.net/article/time-and-pitch-scaling.html)
- Audacity describes the time/frequency tradeoff during extreme stretching. The impulse control quantifies that tradeoff at three window lengths in this engine. [Audacity Paulstretch](https://manual.audacityteam.org/man/paulstretch.html)
