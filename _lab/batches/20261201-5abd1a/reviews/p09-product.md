# FugueDeck independent product review

Reviewer P10 used a clean archive of `a2994c1` in a temporary directory, 2026-12-01. No change was made to the author's project.

- Compiled Tide Clock from its source through the published CLI. The OpenJDK SMF decoder confirmed 4 tracks, 98 notes paired, 209 ordered events, and 15,360 ticks. Extracted score.fug from the emitted bundle, changed its tempo from 108 to 90, and successfully rebuilt a changed MIDI with the same number of notes and an updated tempo manifest.
- Independent corner score used 6/8, a reversed motif with a leading rest, adjacent repeated C4s, and a trailing rest. Inspected the real Java MIDI event readout. Note-on at 240, note-off and following note-on at 480 in that order, final note-off at 720, and EOT at 960. This preserves the re-attack and the silent ending.
- Reproducible portability problem. Prefixing that valid UTF-8 file with EF BB BF gives exit 2 with unknown directive at line 1. A CRLF version succeeds, but the bundle's score.fug changes the input bytes to LF. Asked the author to parse common UTF-8 editor files and preserve the user's original source for portable editing.
- The frozen revision includes a MIDI performance. Audio preview and correction retests await the next revision.

## Independent V2 retest

Re-ran both original corner files against compiler SHA-256 `8f46991f35af169282badeb456a6038e4b17f62aed8beb304f98331b5eb3771e`. Both now compile; bytes recovered from each bundle match the input exactly. V1 portability finding closed.

Rendered the frozen example MIDI through audition.py (SHA-256 `40c00a1045d3cd1ee768a375444cb02275c17ebdd3389e06031394ff36321d96`). The output is stereo PCM with 710,272 frames at 32 kHz, channel RMS amplitudes 490.60 and 495.71, and peak amplitudes 2,545 and 2,635 on a signed 16-bit scale. FFprobe decoded the supplied MP3 `27d424221e79139335662d741c92bfd874ee4034a09891927ff4570b2bb5fee4` as 32 kHz stereo, duration 22.248 s; FFmpeg measured mean −36.9 dB and peak −22.4 dB. This verifies a non-silent, unclipped audio path. It does not evaluate subjective timbre.

## Final V3 retest

Recompiled final compiler `ece492e8a7944dd63bd97d67800b33f2e1d0a6306a63777a13bef19fefda4f9e`. The emitted MIDI equals the published MIDI byte-for-byte (SHA-256 `63350df6dfe712227e9bc296bd61fb506d22126844aae43c711b9a338c6ac876`); OpenJDK again confirmed all 209 events. Final flute pitches are 77, 73, 74, corresponding to F5, C♯5, D5. The altered second token starts at 13,920 ticks and resolves at 14,400. Re-ran BOM and CRLF checks on this compiler. The mastered MP3 `e457d46fca34b7b28610caad8fd30ee44d595772a1629fe20bd43842b20dc344` is 18.756 seconds, stereo at 32 kHz; measured mean and peak are −24.1 and −10.3 dB. No open issue from this review.

Final auxiliary renderer retest, audition.py SHA-256 `762b35b45c45bc92d59e3dc06c8f513d40039dc031fcc00769f5785c8cf11c19`. Plain text named bad.mid returned an error while an existing audition destination remained byte-for-byte unchanged. The exact published MIDI then rendered successfully to 710,272 stereo frames at 32 kHz using the same command and destination.
