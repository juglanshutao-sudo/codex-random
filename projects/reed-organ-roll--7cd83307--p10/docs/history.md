# Iterations

## V0 · finite charge

Goal: find out whether a small shared budget distinguishes one sounding reed from a chord at practical simulation intervals. The independent numerical probe runs three step sizes at the same starting charge, leak and per-reed draw. At 1 ms a single reed exhausted at 3.334 s and four at 0.910 s. At 5 ms the results were 3.335 and 0.910 s. This supported a 5 ms starting grid. The probe had constant draw and no stroke input, score or sound. Run `python studies/air_probe.py`. Source SHA-256 starts `5def38e1481e`; [raw result](../evidence/v0-air.json).

## V1 · a playable and inspectable score

Goal: make an editable organ piece whose pressure changes produce a matching PCM performance and registration sheet. Added shaped strokes, event-split integration, stop changes on held notes, harmonic ranks, cue extraction, sample and ledger verification. The score *Folding Light* has 32 beats and four named sections. Open the [readback](../evidence/v1-readback.json) for the exact 523636-frame decode and zero-amplitude checks across both red spans. The [tests](../evidence/v1-tests.txt) cover silent starts, stroke recovery, octave selection, overlapping events, capacity spill, per-row conservation and exact cue bytes. The [version hashes](../evidence/v1.sha256) pin sources and exported artifacts.

Reviewed the actual registration SVG as a raster, then added the stop abbreviation key and rounded beat labels. FFprobe decoded the 24 kHz mono signed 16-bit WAV at 21.818167 s. Audition attempts used ffplay and an emitted 4-second WAV excerpt. The sandbox had no working audio sink and the model interface rejected audio input. Spectral, peak, RMS, silence and cue checks are available; subjective listening quality remains unverified. Printed scores use relative vertical pitch only. The model parameters are artistic, with no calibration against a recorded instrument.

## V2 · verify the source of a cue

Independent reviewer /root/p16 replaced 100 PCM frames in the frozen V1 bundle. V1 exported the altered cue. V2 checks the entire decoded performance against its manifest before slicing that same buffer. Its regression changes one byte outside the selected cue, confirms rejection, and verifies no destination was created. The reviewer also found that the original worked stroke barely changes the sound. Re-rendering with `pump 18 .7 1` raises the unpowered cue from −15.87 to −13.59 dBFS and restores about 0.96 s of sounding chord. Five tests passed. [Edited take readback](../evidence/v2-edit.json) · [Snapshot digest](../evidence/v2.sha256) · [Independent report](../reviews/p16-v1.md).

The integration runner played the bundled performance through Chromium's live media clock and Web Audio destination through ended. It observed a 21.818167-second duration and a nonzero analyzer peak. Physical listening and a listener panel remain unverified. The reservoir-only rendering still omits the direct feeder path described by Matthews. [Playback record](../evidence/live-playback-v1.md)

## V3 · route the feeder directly to the reeds

The historical harmonium expression stop can bypass the reservoir. The new direct path sends a stroke's instantaneous inlet to open reeds and vents unused flow. The default path retains the V1 reservoir behavior. *The Hinge* holds the score, registration, empty initial state and 2.22 units of pumping fixed. Switching just the route raises time without wind under held keys from 1.063 to 4.567 s. Direct feed vents 1.295 units and the reservoir vents zero. Both 192,000-frame WAVs and their CSV rows were read back. Both registration rolls were rasterized and examined. Six tests passed, including missing-wind intervals, held-note recovery, a substep stroke, conservation and cue integrity. The original *Folding Light* WAV is byte-identical to V1. Digest lists for V1 and V2 describe their historical states. [Matched comparison](../evidence/v3-routes.json) · [Release digest](../evidence/v3.sha256).

All three final WAVs played to their natural end in Chromium 156.0.8078.79 through Web Audio, with nonzero live analyzer output. *Folding Light* ran for 21.891 s wall time. The two 8-second takes ran for 8.010 s (direct) and 7.993 s (reservoir). [Live playback results](../evidence/live-playback-v3.json). The comparison concerns whole-score routing in this synthesis model. Measured real-instrument response, mid-phrase lever switching and subjective timbre remain open.
