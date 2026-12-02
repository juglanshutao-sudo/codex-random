# Edition history and author retests

The 2026-12-02 follow-up addresses the independent review of 040a0d8871fbb18190ad6e0400e7ce3a1ea171bb. Author /root/narration reproduced the paragraph defect on the original Python editor. Replacing one space after “The lantern opens.” with a blank line, without changing the spoken words, produced only three embedded events. The exported beam cue lost its second sentence and the boat radio disappeared. The [before extract](review-before.vtt) was decoded directly from that MP4.

## V2 repairs

1. The cue compiler now removes whitespace-only lines inside a description, preserves intentional ordinary line breaks, and serializes spoken text as literal VTT content. A regression renders the shipped film with CRLF and a whitespace-only line, decodes the embedded captions, and compares every full cue's body and times with the six expected events. The sidecar is checked independently. The radio remained at 16.792–17.659 s. [After extract from the reviewer's exact two-newline input](review-after.vtt)
2. Added a close-up at source 10.500–12.625 s. The enlarged lantern glows above the hull and default lower subtitle area. The shot returns to the boat and tower before the radio reply. I sought the real rendered movie to 13.2 s at 340 CSS pixels with Chromium 156.0.8078.79. The gold light and rays remain visible above the active caption. [Native player, controls and English VTT](lamp-340.png)
3. The editable sheet sets the audio and embedded captions to English. Both streams read back as `eng` in ffprobe. Unspecified languages default to `und`. The regenerated contact sheet explicitly identifies the edition time base. The before/after caption extracts, screenshots and media audit document this author pass. [Original review](../reviews/independent.md) · [Six rendered frames](contact-sheet.jpg) · [Audit of all 619 decoded frames and protected audio](decoded-film.json)

## V3 timeline inspection and rational-rate experiment

The new `locate` CLI translates an output frame into original picture position, presentation state and the overlapping slice of each recording in 48 kHz samples. The integration test interrogates a held frame and a resumed source frame, and rejects out-of-range coordinates. Fractional rates use rational seconds and absolute sample boundaries throughout.

The [reproducible experiment](../fractional_reels.py) generates two 90-frame numbered source reels with a moving progress indicator, a binary optical frame code and a changing-frequency audio pilot. It applies 36 short pulse clips at 35 distinct boundaries, including consecutive and co-located holds. A counting oracle steps until a full pulse fits. After making H.264/AAC/embedded-text editions, the independent decoding stage reads every optical code, measures pulse correlations, searches ±12 samples around each predicted resumed pilot location and extracts the final protected caption. The two saved films allow the decoded samples to be checked independently of the authoring sheet.

At both rates, 72 inserted frames gave 162 decoded frames, all correct. The fractional-sample rate exhibited a five-sample error if each insertion duration were rounded independently, or 29 samples if every inserted frame were rounded independently. All 35 observed pilot positions had best alignment at zero offset for both rates. This deterministic pair of short reels probes the current sample-clock arithmetic. It does not test all codecs, VFR sources or extended real-world features. [Measurements and media links](fractional/results.json)

Run from the project root with Python 3.12.14, NumPy 2.3.5, FFmpeg 7.1.5. Pillow 13.0.0 is additionally needed to generate optical codes.

```sh
python -B -m unittest -v
python -B verify_edition.py
python -B choir.py locate edition/timing.json 310
python -B fractional_reels.py --out my-clock-tests
ffmpeg -v error -i edition/described.mp4 -map 0:s:0 -f webvtt -
ffprobe -v error -show_entries stream=codec_name:stream_tags=language -of json edition/described.mp4
```
