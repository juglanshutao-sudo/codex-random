# A listening exercise for four parts

A learner brings a short progression with a soprano already written. They can sing the melody while playing the exported MIDI, solo each part in a sequencer, then compare two possible routes at a difficult connection.

## References inspected 2026-12-01

- Samuel Brady and Chelsey Hamm explain SATB construction through spacing, range, chord content and doubling. The companion workbook actually assigns students four-part realizations. That demonstrates an educational activity, without establishing demand for this software or a market size. We fix the soprano and allow a specified chord bass to support such practice. [Chords in SATB style](https://viva.pressbooks.pub/openmusictheory/chapter/chords-in-satb-style/) · [Digital workbook](https://viva.pressbooks.pub/openmusictheory/chapter/digital-workbook/)
- music21's VoiceLeadingQuartet class analyzes two voices over successive sonorities, including contrary and parallel motion. We check every voice pair and show the implicated voices at the connection. Our chromatic intervals and simplified same-direction rule have a narrower scope than music21's spelled-interval analysis. [music21 voiceLeading](https://music21.org/music21docs/moduleReference/moduleVoiceLeading.html)
- Mido's file guide documents named tracks, delta ticks and synchronous Standard MIDI File type 1. A four-voice arrangement should open with independent parts sharing a timeline, so we give each voice a separate track and MIDI channel. Mido is also an independent way to inspect our output. [Mido MIDI file guide](https://mido.readthedocs.io/en/stable/files/midi.html)

The references informed the design. The implementation, exercise inputs, reports, tests and MIDI files are original. No source examples, recordings, fonts or music files were imported.

## Before the first experiment

A whole-phrase shortest path with fixed soprano and bass constraints should reach the minimum sum of the published local costs. On a three-event C–F–G phrase we will enumerate every path and compare its minimum with the dynamic-programming result. Any difference, infeasible reported note, or wrong number of realized events rejects the core spike. The alternative baseline is exhaustive enumeration, which is practical only for a tiny exercise. This checks the implementation of a particular objective and makes no claim about listeners' preferences.
