# Sundial Choir · seed 1843

Stereo edition at 24000 Hz. Numbers in each row identify bells from low (0) to high. Each row begins with an accented stroke. Read each cycle left to right, wrapping its last number to its first.

## I. First shadow

0.100 s · bronze · One stroke draws a long shadow. The right, higher answer repeats its outline.

Successors around the cycle: 4 → 1 → 0 → 2 → 3 → 4.

| Bell | Leader pitch | MIDI |
|---:|---|---:|
| 0 | D4 | 62 |
| 1 | F4 | 65 |
| 2 | G4 | 67 |
| 3 | A4 | 69 |
| 4 | C5 | 72 |

Successive strokes take 2 · 1 · 1 · 2 · 2 pulses. After the last interval allow a further 0.380 s before the next row.

| Row | Leader starts (s) | Pulse (s) | Order |
|---:|---:|---:|---|
| 1 | 0.100 | 0.27000 | 0 1 3 4 2 |
| 2 | 2.640 | 0.27000 | 2 0 4 1 3 |
| 3 | 5.180 | 0.27000 | 3 2 1 0 4 |
| 4 | 7.720 | 0.27000 | 4 3 0 2 1 |
| 5 | 10.260 | 0.27000 | 1 4 2 3 0 |

Voice 1 at +0.0000 s, +0 semitones | Voice 2 at +0.6750 s, +12 semitones

## II. The dial at noon

14.555 s · silver · Three hands cross. Follow the high answer to the right and the slower-sounding low reply in the centre.

Successors around the cycle: 4 → 5 → 3 → 1 → 6 → 2 → 0 → 4.

| Bell | Leader pitch | MIDI |
|---:|---|---:|
| 0 | D4 | 62 |
| 1 | E4 | 64 |
| 2 | F4 | 65 |
| 3 | G4 | 67 |
| 4 | A4 | 69 |
| 5 | B4 | 71 |
| 6 | C5 | 72 |

Successive strokes take 2 · 1 · 1 · 2 · 1 · 1 · 2 pulses. After the last interval allow a further 0.160 s before the next row.

| Row | Leader starts (s) | Pulse (s) | Order |
|---:|---:|---:|---|
| 1 | 14.555 | 0.13500 | 0 4 1 5 2 6 3 |
| 2 | 16.065 | 0.13500 | 4 5 6 3 0 2 1 |
| 3 | 17.575 | 0.13500 | 5 3 2 1 4 0 6 |
| 4 | 19.085 | 0.13500 | 3 1 0 6 5 4 2 |
| 5 | 20.595 | 0.13500 | 1 6 4 2 3 5 0 |
| 6 | 22.105 | 0.13500 | 6 2 5 0 1 3 4 |
| 7 | 23.615 | 0.13500 | 2 0 3 4 6 1 5 |

Voice 1 at +0.0000 s, +0 semitones | Voice 2 at +0.3375 s, +12 semitones | Voice 3 at +1.0125 s, -12 semitones

## III. Afterimage

27.707 s · copper · The dial passes into shade. Increasing spaces, a low answer to the suite, then a final D suspended under its octave.

Successors around the cycle: 1 → 0 → 2 → 1.

| Bell | Leader pitch | MIDI |
|---:|---|---:|
| 0 | D3 | 50 |
| 1 | G3 | 55 |
| 2 | A3 | 57 |

Successive strokes take 3 · 2 · 3 pulses. After the last interval allow a further 0.480 s before the next row.

| Row | Leader starts (s) | Pulse (s) | Order |
|---:|---:|---:|---|
| 1 | 27.707 | 0.33000 | 0 2 1 |
| 2 | 30.828 | 0.38940 | 2 1 0 |
| 3 | 34.423 | 0.44880 | 1 0 2 |

Voice 1 at +0.0000 s, +0 semitones | Voice 2 at +1.1550 s, +12 semitones

### Coda

After the orbit, play these two independent closing strokes at the marked times. The regular canon delay ends with the final row.

| Voice | Frame | Time (s) | Sounding pitch | MIDI |
|---:|---:|---:|---|---:|
| 1 | 923834 | 38.49308 | D3 | 50 |
| 2 | 938714 | 39.11308 | D4 | 62 |

Every attack is in [strikes.csv](strikes.csv). Divide start_frame by the sample rate for exact time. Source links an answer to its leader. Row zero identifies the composed coda. Gain is the linear strike gain before mastering and pan runs from −1 (left) to +1 (right).
