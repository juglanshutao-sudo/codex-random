# Composer's brief

**Retrograde Room · 20261201-423832b170-P14 · D · owner /root/p14.** A composer enters a short phrase once and rehearses differently timed answers against it. Moving the answer or changing the subject requires editing one line, recompiling and opening a new take. The work focuses on duration-preserving reversal, a reversible source-to-event trace and rational vertical sonorities. Paper roll and font sequencers encode a performance directly. Here the same subject generates every part.

## Observed workflows and comparisons

Documentation and discussion were read on 2026-12-01. No reference executable was benchmarked. The material below informed behavior, and no external music or source code was copied.

| Source | What was examined | Capability to compare |
|---|---|---|
| [LilyPond 2.26 Notation Reference §1.2.4](https://lilypond.org/doc/v2.26/Documentation/notation/changing-multiple-pitches.html) | The expression and its retrograde share a definition. The reference explains directional marks and spanner difficulties. | A copied voice reads the same source in reverse. Rests keep their durations and source IDs. Full staff engraving and spanners are outside this phrase language. |
| [music21 mensural canon demonstration](https://music21.org/music21docs/testsAndInProgress/devTest_unconvertedExamples.html) | The example scales duration and transposes notes/rests into parallel parts. | Independent exact scale, delay and transposition can combine in one voice. The output stays editable without writing a Python score. |
| [New Retrograde for MuseScore](https://musescore.org/en/project/new-retrograde) | Plugin author lists reversing selected notes, chords and rests. | Our monophonic subject includes rests. Hear the resulting layered parts and identify each transformed event in a ledger. The plugin's chord selection has wider scope. |

A composer described a workflow for copying a passage, reversing the copy, and placing it elsewhere while retaining the original, specifically for writing canons. A later contributor described a MIDI round trip to carry out the operation. This supports the particular authoring workflow. It is anecdotal historical evidence. [Composer discussion](https://musescore.org/en/comment/25582)

## Acceptance

The V0 pilot tests three co-prime durations and a fractional entry time against fixed 480 PPQ. A reverse voice must preserve the interior rest and agree exactly with the mirror of each original boundary. The compiler must flag an unavailable SMF grid. V1 covers a new notated source, a saved take, a reopened source and identical exported audio, MIDI and ledger. A second MIDI implementation must decode the demo's independent tracks and note pairing. The audition needs distinct attacks in three registers, a left-to-right image and an exposed augmented ending. No external service or synthesizer is needed to run the score.
