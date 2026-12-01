# Independent review · P08 of P07

Reviewer `/root/p08`, author `/root/p07`. V1 supplied by the integrator as `2a03295`. `sha256sum -c evidence/v1.sha256` matched all four files. Reviewed on Linux with Python, libFLAC.so.14 and FFmpeg. The independent reviewer checked RFC 9639 §8.2 and §8.7, including the time base of lead-in, INDEX 00, track-relative offsets and the unknown sample count. [RFC 9639](https://www.rfc-editor.org/rfc/rfc9639.html#section-8.7)

## Control

Executed the actual JSON CLI through stdin, all seven V1 tests and the supplied libFLAC/FFmpeg oracle. The reference library accepted the embedded CD sheet. Full PCM decode yielded 705600 bytes, MD5 `bf03eb75debb4885b021c7cab0e07587`, matching STREAMINFO. Independently ran `ffprobe -v error -show_chapters -of json examples/two-pulses.flac`. It returned chapter boundaries in 1/44100 units at 0, 88200 and 176400. The CLI's individual index sample positions were 0, 5880, 88200, 99960 and 111720. The 11760-sample relative offset for track 2 index 1 places it at 99960, or exactly 34/15 seconds.

## V1 findings

1. With a non-CD sheet declaring audio tracks, a zero STREAMINFO rate passes (exit 0, status ok, all five seconds null). RFC 9639 §8.2 permits 0 Hz for non-audio. A declared audio program track supplies a useful discriminator without reading encoded frames. Use the original demo, zero bytes `18:20`, mask byte 20 with 15, zero sheet bytes `128:137` (sheet starts at 46), and change the final track number from 170 to 255. Keep the original encoded audio frames. A valid data-only companion should continue to support sample positions at an unknown time scale.
2. Changing just file byte 440 (last byte in the sheet's reserved area) to 7 yields exit 1 as expected but reports `cue.reserved @182`. That address points 258 bytes before the byte needing repair. The same combined-fields technique is used for track reserved storage. Return the actual first nonzero byte or an explicit field range in diagnostics.

Both cases were executed with the JSON CLI on temporary in-memory copies. Findings delivered to the author for correction and recheck.
