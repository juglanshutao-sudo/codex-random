# Breath Register

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

Compose a short piece for a fictional hand-pumped reed organ. Write the notes for one hand and the pump strokes for the other, then check where the reeds lose their wind. The included étude *Folding Light* lasts 21.82 seconds. Its middle chord stays depressed as the organ fades into a four-second gap. The return opens on a single bass D.

[Listen to the complete performance](evidence/folding-light/performance.wav) · [Read the registration roll](evidence/folding-light/registration.svg) · [Edit the score](examples/folding-light.breath)

## Try the score

Python 3.10+ and NumPy are required. The compiler runs offline. From this project directory, use a fresh output directory for each take.

```sh
python organ.py render examples/folding-light.breath take-01
python organ.py clip take-01 unpowered unpowered.wav
python studies/readback.py take-01
python -m unittest -v tests
```

Open `take-01/performance.wav` with an audio player. Open `registration.svg` in a browser or print it. The roll aligns key lengths, active ranks, pressure, pump strokes and exhausted intervals in eight-beat systems. For a concrete edit, copy the score, insert `pump 18 .7 1`, render it to `take-02`, and export the same cue from both. The held chord recovers for about 0.96 s. The RMS level of the unpowered cue rises from −15.87 to −13.59 dBFS. The clip command checks the whole performance against its manifest before writing the excerpt.

## Compare the wind paths

*The Hinge* is an eight-second companion étude. With a reservoir, the first chord carries across the gap after the stroke. With direct feed, the line breaks as soon as the hand stops. The two scores differ in one word.

| Route | Time without wind under held keys | Air delivered / spent / spilled | Recording |
|---|---:|---:|---|
| Reservoir | 1.063 s | 2.220 / 2.220 / 0.000 | [Listen](evidence/valve-reservoir/performance.wav) · [Roll](evidence/valve-reservoir/registration.svg) |
| Direct | 4.567 s | 2.220 / 0.925 / 1.295 | [Listen](evidence/valve-direct/performance.wav) · [Roll](evidence/valve-direct/registration.svg) |

```sh
python organ.py render examples/valve-study.breath hinge-reservoir
python organ.py render examples/valve-direct.breath hinge-direct
python studies/compare_routes.py hinge-reservoir hinge-direct
```

The direct route takes the instantaneous inlet rate from the slope of the pump curve. Its pressure proxy is the square root of inlet rate divided by requested flow, capped at one. Unused inlet vents during the same interval. Stroke crests join the integration grid so short strokes retain their accent. This mode represents a bypass selected for an entire score. The upright harmonium mechanism that inspired it allows the player to operate an expression stop while playing. [Reference comparison](docs/references.md) · [Paired readback](evidence/v3-routes.json)

## Notation

All lines use whitespace-delimited fields. Blank lines and whole lines starting with `//` are ignored. Four required headers occur once each. The optional header `wind reservoir` or `wind direct` selects the air path for the entire piece. Start a direct-fed score at `initial 0`.

```text
title Window Reed
tempo 80
length 8
initial .35
stops 0 foundation
cue 0 attack
pump 0 1.5 .62
keys .25 3 D3 F#4 A4
stops 3 foundation octave
cue 4 afterimage
keys 4 3.5 A3 E4
```

`tempo` is quarter-note beats per minute. `length` is the score end in beats. `initial` is a fraction of reservoir capacity. All event starts use absolute beats, and durations also use beats.

| Event | Meaning |
|---|---|
| `keys START LENGTH PITCH…` | Depress one key or a chord. Octave numbers run from 1 to 7. Use C4 for middle C. Flats and sharps are accepted. Release a pitch before striking it again. |
| `pump START LENGTH AMOUNT` | One hand stroke delivers up to one reservoir of air with a gradual start and finish. Strokes can touch. Use a gap for the return motion. |
| `stops START RANK…` | Replace the active combination, including on held keys. Choose `foundation` (8′, mellow), `clarion` (8′, brighter) and `octave` (4′, one octave up), or `off`. A registration at beat zero is required. |
| `cue START NAME` | Name the interval through the next cue or score end. Names must be unique filename-friendly words. A cue cut is an exact sample slice and may begin during a sustained tone. |

The score accepts tempos 20–300 BPM and up to 360 seconds / 4096 event lines. Events must fit within the declared length. Event times round to the nearest audio frame.

## Reading a take

- `performance.wav` is 24 kHz mono signed 16-bit PCM. `performance.json` records the frame count, PCM digest, cue cuts, air totals, registration changes, and half-open empty intervals. Divide a frame by 24000 to obtain seconds.
- `air.csv` reports the requested and actual outflow, spill, inlet, reserve and resulting pressure per simulation interval. Key and rank columns identify the cause of the demand. Each row satisfies `reserve_in + pumped = reserve_out + spent + spilled` up to decimal export precision.
- The manifest reports zero-wind intervals in `unpowered_under_load_frames`. For reservoir scores `empty_under_load_frames` also reports those intervals. Direct-fed scores bypass storage and leave the latter array empty. Silence from rests or closed stops is musically different and receives no red mark. Recovery begins as soon as a pump yields surplus air.
- The original render reaches silence under load at 6.865–7.020 s and 11.895–16.023 s. The four cue windows let a musician audition the pump choices independently.

## What the instrument models

With the default reservoir route, air capacity is 1. Each stroke follows a raised-cosine cumulative delivery curve. The stepper splits a 5 ms grid at every score event. Leakage requests 0.012 capacity per second. Each open key additionally requests 0.105 per second for foundation, 0.150 for clarion and 0.080 for octave. Available air meets that request first and surplus fills the reservoir. Excess spills at capacity. Pressure is the square root of the remaining reserve and interpolates between integration endpoints. These quantities are compositional controls in arbitrary units.

Voices use 12-tone equal temperament at A4 = 440 Hz, harmonic mixtures, key/stop articulation and soft saturation. Sustained ranks keep their phase through combination changes. Each voice omits partials close to Nyquist. The model abstracts spring loading, valve leakage by pressure, actual reed vibration, tuning drift, physical valve dynamics, room acoustics and the reach of one musician's hands. A red mark identifies zero modeled wind while a key and rank are open. The roll displays relative note height. Named pitches and exact timings remain in the editable score and CSV.

[Instrument and software comparisons](docs/references.md) · [Version evidence](docs/history.md)
