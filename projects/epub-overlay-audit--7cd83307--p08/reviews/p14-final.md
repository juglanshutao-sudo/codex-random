# Independent release retest — Readalong Atlas

Reviewer task `/root/p14`; frozen revision `058409ef` in `/tmp/final-review/P08`. Linux, CPython 3.12.14, FFmpeg/FFprobe 7.1.5. Source SHA-256 atlas.py `fdcca570a27358a885e36a3779dcfdf25c5d7d666661686b4f11f7ad00db17c1`, media_extent.py `bbac43db7393b7c7da9f452864d1261150dc8db3db31a6dc38d392092a1c0575`.

**Decision: pass for the documented static editorial audit and optional local-audio measurement.** Both findings in my V1 review closed. No new blocking issue was observed.

## Previous failures and interoperability

From the frozen project, ran `python -B checks/test_atlas.py` (11 tests passed), `python -B checks/w3c_trials.py /tmp/external-fixtures/w3c-navigation.epub` (all assertions passed), then `python -B atlas.py INPUT -o OUTPUT` with and without `--probe-audio`. All outputs were reopened as JSON. The inputs were the clean fixture, my retained V1 regressions `/tmp/p14/p08/wrong-media.epub` and `/tmp/p14/p08/block-boundary.epub`, and the upstream W3C package.

- Clean fixture returned 0, three passages and 9.000 seconds in both modes.
- The substituted nav.xhtml audio URIs now yield exit 1, three errors, zero recorded runs, and unknown duration. V1 credited all five runs.
- The compact two-paragraph section now exports “River Closing” in both modes. Its two runs remain separately represented.
- W3C `mol-navigation`, source `w3c/epub-tests@37a569fc3748cb42d6b0013ff113385422267699`, archive SHA-256 `41d9c00280c062dc9618c9e442cdfadc5ffcd0c4f07040126f66fb47c1ad47fa`, returned six passages, 36.266 seconds and the two source-confirmed warnings in either mode. The author's reproduction output SHA-256 was `a649c18cf2c03bcc858b61e7d60f9987ea08fa10c6af5a7fcf7bdd8283b314f0`.

## Independent measured-duration test

I generated a fresh two-second, mono, 44,100 Hz MP3 using `ffmpeg -y -loglevel error -f lavfi -i sine=frequency=523.25:sample_rate=44100:duration=2 -ac 1 -codec:a libmp3lame two-seconds.mp3`. Independent PCM decoding (`ffmpeg -v error -i two-seconds.mp3 -f s16le -ac 1 -ar 44100 pipe:1`) returned 88,200 signed 16-bit samples. The container reports 2.037551 seconds with padding. Atlas reported 88,200 decoded samples and a 2-second extent.

The reproducer was `python -B /tmp/p14/p08-final/independent.py`. It packed variants of the same W3C source, invoked the release CLI in both modes and reopened each JSON.

| Chapter 2 mutation | Metadata-only | Measured |
| --- | --- | --- |
| Replace track with the 2-second tone, retain the original 7.048-second clip end | Reports 36.266 seconds and two recorded chapter runs | Invalid final clip, one recorded chapter run and unknown total |
| Remove the final end on the short track | Unknown total | End resolved to 2 seconds, two chapter runs recorded, book total 31.218 seconds, both stale OPF duration declarations identified |
| Set final start to exactly 2 seconds and omit its end | Two runs credited | Invalid final clip, one run credited, unknown total |
| Replace chapter 2 MP3 bytes with prose while keeping its audio manifest entry | Two runs credited | Both clips rejected, no recorded chapter runs, unknown total |

This verifies the sample-count path and distinctions between chapter coverage, clip metadata and decoded media. I did not assess spoken-word accuracy, reader highlighting or physical playback.
