# Retrograde Room

把一个旋律写一次，让三个声部沿不同方向和速度行进。Open the original miniature [Threading Water](examples/threading-water.canon) to see its notation, [play the stereo render](demo/mix.wav), [download the MIDI score](demo/voices.mid) or [read the counterpoint timeline](demo/timeline.tsv).

## Compose and render

Requires Python 3.10+ with the standard library. From this directory:

```sh
python room.py inspect examples/threading-water.canon
python room.py build examples/threading-water.canon -o take-one
python room.py build take-one/score.canon -o take-two
python -m unittest discover -s tests -v
```

Use a fresh output directory for each take. The bundle contains the editable source, a format-1 MIDI file with a conductor track and one named track per voice, a 32 kHz stereo PCM preview, and a tab-separated timeline. Open the WAV in any audio player and the MIDI in a DAW or notation editor. Different MIDI synths supply different timbres.

```text
title Pocket Canon
tempo 112
meter 3/4
motif D4:1/2 F4:1/2 A4:1 R:1/3 G4:2/3
voice Flute instrument=reed
voice Answer order=reverse delay=1 scale=3/2 transpose=-12 instrument=glass
```

Write pitch and duration together, using a colon. C4 is MIDI 60. Accidentals are # and b. R is a rest. Durations, delays and scale factors accept integers and fractions. Durations and delays count **quarter notes**, including in 6/8. Additional motif lines continue the same subject. Each voice starts at its delay, reads pitch-duration pairs in the specified order, scales their lengths, then applies its semitone shift. Source numbering starts at 1 and includes rests. A line comment begins with `//`.

| Voice setting | Default | Values |
|---|---|---|
| order | forward | forward, reverse |
| delay | 0 | nonnegative quarter beats |
| scale | 1 | positive multiplier |
| transpose | 0 | –127 to +127 semitones, output pitch must fit 0–127 |
| invert | omitted | reflect written pitch in semitones about an absolute pivot, e.g. D4, before transposing |
| instrument | felt | felt, pluck, glass, reed |
| velocity | 86 | 1–127 |
| pan | 64 | 0 left, 127 right |

Tempo is integer quarter notes per minute from 10 to 480. The meter denominator is a power of two from 1 to 32. A MIDI file supports 15 melodic voices here, since channel 10 is reserved for percussion. Each score gets a tick grid that exactly accommodates its transformed times. Some combinations of coprime denominators exceed the MIDI limit of 32767 ticks per quarter. The compiler identifies these at the responsible voice and source event. Audio uses the nearest sample to each exact boundary and the microsecond tempo encoded in MIDI.

A sounding event needs at least three PCM frames for the preview’s attack and release. If a score exceeds audio resolution, the error identifies the voice and source event. Add `--no-audio` to build exact MIDI, source and timeline without a WAV.

### Read a passage

The ledger splits at every event boundary and at every meter-denominator unit. Each row describes a half-open interval. Bar and beat count from 1. In a voice column, `A4@2` attacks note 2, `~A4@2` holds it, `R@8` starts rest 8 and a dot marks time outside the part. The `intervals_st` column gives the signed semitone distance from each sounding voice to each later voice in declaration order. The `motion` column compares adjacent dyads. Contrary voices move in opposite directions, oblique motion holds one voice, parallel voices move by the same signed number of semitones, and similar voices move in the same direction by different amounts. Parallel unisons, fifths and octaves carry P1, P5 and P8 labels, including compound fifths and octaves. A rest interrupts the comparison. Voice leading is descriptive and makes no stylistic judgment.

In *Threading Water*, listen for the plucked D–A leap in the left channel. The low reed enters two beats later and stretches each gesture to one-and-a-half times its original duration. At beat 3 (zero-based quarter time), the right-side glass voice opens on the high D at the opposite end of the phrase. The score ends with the reed alone. All notes, notation and synthetic timbres were created for this project. No recordings or soundfont samples are bundled. The original example, its generated MIDI, timeline and WAV are released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

### Rehearse an answer

Solo one voice, or repeat `--voice` for a duet. Crop a passage by its start and end quarter beats. Panning, level and envelope phase stay on the ensemble clock, so an excerpt can start inside a held note. A clipped excerpt may begin or end mid-waveform.

```sh
python room.py audition examples/threading-water.canon --voice Reflection --from-q 3 --to-q 7 -o reflection.wav
python room.py audition examples/threading-water.canon --voice Towline --voice Shuttle --from-q 5/2 --to-q 9 -o duet.wav
python room.py build examples/glass-corner.canon -o glass-corner
```

In [Glass Corner](examples/glass-corner.canon), the subject climbs from D4 to E4 while its inversion moves from D5 to C5. Their shared rest in the second bar resets the motion analysis. Changing `invert=D4` moves the mirror's pitch axis, and `order=reverse` can be combined with it for a retrograde inversion.

### Evidence and references

The [clock pilot](evidence/V0.txt) compares fixed and exact tick grids. Run `python evidence/pilot.py` to repeat it. The [design notes](docs/design.md) describe the creative workflow and comparisons. Run `java tests/MidiProbe.java demo/voices.mid` with JDK 17+ to inspect the independent MIDI decode. For the release verification run `python evidence/check_demo.py`. The [iteration record](docs/iterations.md) links to independent findings and their retest.
