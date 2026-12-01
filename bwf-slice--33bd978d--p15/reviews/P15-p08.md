# P15 independent review by P08

Reviewed 9b7a12036ca5856baeb1afa9d64c2ee86946f88a, using git archive into /tmp/tray-p08/review15, on 2026-12-01, Linux and ffprobe 7.1.5. I did not write P15 implementation.

From extracted project:

    python bwfslice.py inspect examples/foley-reel.wav
    python bwfslice.py split examples/foley-reel.wav /tmp/tray-p08/pkg15
    python bwfslice.py verify /tmp/tray-p08/pkg15
    python bwfslice.py join /tmp/tray-p08/pkg15 /tmp/tray-p08/rejoined.wav
    cmp examples/foley-reel.wav /tmp/tray-p08/rejoined.wav
    ffprobe -v error -show_entries stream=codec_name,sample_rate,channels,duration_ts:format_tags=time_reference -of json /tmp/tray-p08/pkg15/take-0002.wav

Three clips, 205126 frames, source and join digest bf772b6816de088fa793904b16e5d1098c7e5637f172ae6d4799d88d78bad2f2. Second clip PCM s16le, mono, 96k Hz, 83734 frames, time_reference 4294948686.

Independent Python probe /tmp/tray-p08/probe15.py; raw /tmp/tray-p08/probe15.log. Generated 8-bit mono 5-frame BWF v2 with unusual odd JUNK bytes, nonzero padding, duplicate positions, EOF marker, uint32 clock carry. Segments [0,1), [1,2), [2,5) validated with ffprobe at 4294967295, 4294967296, 4294967297. Second contains both cue IDs and EOF cue remains in source markers. All slices zeroed derivative UMID and wrote unknown loudness. Joined bytes match original. Existing output refused, 64-bit overflow rolled back split directory, corrupted PCM rejected join and left no result.

Findings sent to P15 author:

1. Manifest inspection output integrity. Editing global markers[0].frame to 789 in five-frame source and replacing segment[1].cues with an unrelated ID/label makes read-back metadata wrong. verify returns 0 and reports all 5 frames verified. Compare source-derived cues from original layout to both representations. Source layout integrity and PCM checksum alone do not protect the published cue sheet.
2. Derivative metadata. Independently editing the first five BEXT description bytes of take-0001.wav to WRONG also passes verification. Check expected derivative headers, including source-derived BEXT and derivative fields. Otherwise a verified deliverable can label the recording incorrectly. Both defects preserve restored PCM and original checksum. V2 retest pending.

## Independent retest

2026-12-01, fresh git archive of 005729eaa7c7b987a347c98bce5c0c291f196a2d. Ran python /tmp/tray-p08/p15-v2/probe.py, raw /tmp/tray-p08/p15-v2/log.txt. On the 5-frame independent fixture, corrupted global cue sheet now returns 2; restored fields return 0. Independently editing the derivative description now returns 2 (derivative BWF metadata mismatch); restoring metadata returns 0. Explicit isolated mutation of only the first derivative cue label in the official manifest returns 2. The official 205126-frame source again round-tripped byte-for-byte; ffprobe confirmed 32-bit carry, odd sized clips, rollback and corrupted PCM rejection still pass. Both original findings closed independently.

## V3 format coverage

Fresh archive 35a50a9. Ran independent /tmp/tray-p08/p15-v3/check.py, raw /tmp/tray-p08/p15-v3/verified.txt. Created 10 frames of six distinct channels, each using a 24-bit container and 20 valid bits, WAVE_FORMAT_EXTENSIBLE PCM GUID, speaker mask 0x3f, 48 kHz. Cue frame 3 split into 3 and 7 frames. Compared independent 18-byte/frame interleaved payload slices and complete fmt bytes in each take. Both agree. ffprobe reports six channels, 5.1, durations 3 and 7 and BEXT sample references 4294967294 and 4294967297. verify and byte-identical join passed. V3 multichannel change independently accepted.
