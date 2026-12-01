# Iterations

## V0 · finite charge

Goal: find out whether a small shared budget distinguishes one sounding reed from a chord at practical simulation intervals. The independent numerical probe runs three step sizes at the same starting charge, leak and per-reed draw. At 1 ms a single reed exhausted at 3.334 s and four at 0.910 s. At 5 ms the results were 3.335 and 0.910 s. This supported a 5 ms starting grid. The probe had constant draw and no stroke input, score or sound. Run `python studies/air_probe.py`. Source SHA-256 starts `5def38e1481e`; [raw result](../evidence/v0-air.json).

## V1 · a playable and inspectable score

Goal: make an editable organ piece whose pressure changes produce a matching PCM performance and registration sheet. Added shaped strokes, event-split integration, stop changes on held notes, harmonic ranks, cue extraction, sample and ledger verification. The score *Folding Light* has 32 beats and four named sections. Open the [readback](../evidence/v1-readback.json) for the exact 523636-frame decode and zero-amplitude checks across both red spans. The [tests](../evidence/v1-tests.txt) cover silent starts, stroke recovery, octave selection, overlapping events, capacity spill, per-row conservation and exact cue bytes. The [version hashes](../evidence/v1.sha256) pin sources and exported artifacts.

Reviewed the actual registration SVG as a raster, then added the stop abbreviation key and rounded beat labels. FFprobe decoded the 24 kHz mono signed 16-bit WAV at 21.818167 s. Audition attempts used ffplay and an emitted 4-second WAV excerpt. The sandbox had no working audio sink and the model interface rejected audio input. Spectral, peak, RMS, silence and cue checks are available; subjective listening quality remains unverified. Printed scores use relative vertical pitch only. The model parameters are artistic, with no calibration against a recorded instrument.
