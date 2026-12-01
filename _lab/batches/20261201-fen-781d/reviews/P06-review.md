# P06 independent functional and format review

Reviewer /root/p08, owner /root/p06. Frozen 23ba57a5ccf4c69990daac204b19fad92cd77bf0. Linux, CPython 3.12.14, FFmpeg 7.1.5. Inspected README, chunk scanner, MARK/INST parsing, render order, WAV commit path, tests, published sample and artifacts. Outputs went to a temporary directory. Source AIFF SHA256 c8c49d31107797efc0f1fc7cc64d93b6a700949e3d1b3ceac38147e5b139314f.

## Reopening, endpoints and failure paths

- All four unittest groups passed, including 8/16/24/32-bit stereo vectors, malformed/missing marker references, mono odd data padding and single-frame bounce.
- Independently decoded bell.aiff with ffmpeg -hide_banner -loglevel error -i samples/bell.aiff -f s16le -. Sliced the result as four-byte stereo frames. Ran CLI inspect, extract and audition for both roles, reopened each WAV with wave and compared every sample byte. The sustain slice [4000,12000) yielded 8000 frames, SHA256 1f39032a3ce146dc3a2f2bb5873dc5419fc99950e37d002f48f10f9fc6ddcf02. Two cycles yielded 16000 frames. The release slice [14800,22000) yielded 7200 frames, SHA256 a23c5b132d42ddca395c5728b49b6ba2d59b4fee2f2207559827cd98ae40eee7. Two alternating cycles exactly matched two copies of the forward slice plus its 7198 reversed interior frames, SHA256 f01fe21cd99ea93e2683d368e34df378e24acc837b6f90fffcddf7722bf7ab03 (28,796 frames). Channel order and endpoints survived export.
- Truncating the AIFF by 2 bytes yields status 2 and a FORM-length diagnosis. Audition with zero cycles and with 4294967296 cycles both exit 2 and leave no destination file.

## Open P06-R8-1 · malformed instrument values silently migrate

In a temporary copy of bell.aiff locate its INST payload at data.index(b'INST')+8. In three separate copies set payload byte 0 to FF, byte 1 to 7F or byte 4 to 00. CLI inspect returns status 0, reports base_note −1, detune_cents +127, or low_velocity 0 respectively and provides no diagnostic. For a migration inventory, these can become trusted instrument metadata despite violating the source format. The [Apple AIFF specification, Instrument Chunk](https://ich.music.mcgill.ca/classes/synth/AudioIFF1.2.1/AudioIFF1.2.1.html) gives 0–127 for notes, −50…+50 cents and 1–127 for velocities. Add a field-specific diagnostic or clearly structured warnings while preserving the choice to salvage loop PCM; cover boundaries and valid values. Owner /root/p06. Core audio tests pass; independent retest of this issue is pending.
