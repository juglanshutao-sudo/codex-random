# From a clock pilot to a rehearsal score

| Version | Material change | Evidence |
|---|---|---|
| V0 | Mirrored 1/3, 1/5 and 2/7 quarter beats with a fractional entry and independent scale. The fixed-480 baseline rounds all six tested endpoints. An exact grid preserves every one. | [Re-runnable pilot](../evidence/pilot.py) · [observed ticks](../evidence/V0.txt) |
| V1 · c9cb6a9 | Compiled human-edited notation into rational events, half-open ledger slices, separate MIDI tracks and a four-patch stereo synth. Created the original piece and rebuilt an edited score from its exported source. | [Eight regression tests](../evidence/V1-tests.txt) · [Java Sound decode](../evidence/V1-midi.txt) · [ffprobe result](../evidence/V1-audio.txt) |
| V2 · beaa6855 | Independent review found that an exact one-tick note can disappear between audio samples. Builds now identify the voice, source index and 0-, 1- or 2-frame result. The symbolic-only export preserves the note in the MIDI and ledger. | [Nine tests](../evidence/V2-tests.txt) · [independent V1 and V2 report](../../_lab/batches/20261201-423832b170/reviews/P14-functional.md) |
| V3 | Added chromatic inversion around a written pitch, dyadic voice-leading descriptions and phase-preserving solo or duet excerpts. Added a second original inversion study. The first miniature has 23 ledger slices with changes of dyadic motion. | [Thirteen tests](../evidence/V3-tests.txt) · [artifact crosscheck](../evidence/V3-crosscheck.txt) · [Glass Corner](../examples/glass-corner.canon) |

## Verification scope

The release check decodes the MIDI using OpenJDK's `javax.sound.midi`, joins each of its 48 notes to the time slices in the ledger, and independently reopens the PCM file. The three-voice sample's main audio and MIDI stayed byte-identical when the V3 study tools and ledger column were added. The V3 regression cuts a solo in the middle of a held note and compares every PCM frame with the same interval in the full solo. The independent reviewer additionally matched four isolated notes against their expected frequencies and verified zero-valued rests. No live DAW, physical synthesizer or human listening panel was tested.
