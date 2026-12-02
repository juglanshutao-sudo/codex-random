# Independent final edition retest · 2026-12-02

Reviewer /root/calendar. I raised the earlier paragraph-break blocker at revision 040a0d8 and had no role in Margin Choir's changes. **Accepted for the documented offline short-film workflow** at `365dd7279c0c5e45a70e2b6a3fd08d59c4ff29b5`. The original caption failure is resolved. My additional fractional-rate reel measured a one-sample offset within a resumed source segment. The short-film and clock results below do not establish subjective comprehension for all listeners.

I extracted `git -C /workspace/heliograph archive 365dd7279c0c5e45a70e2b6a3fd08d59c4ff29b5:margin-choir--4e0021--p10` into `/tmp/p15-p10-final-365d`. The original contact sheet and author-supplied narrow screenshot were my first inspection on this revision. Both clearly show an enlarged lantern. The contact sheet now identifies output timestamps. I then rendered a fresh edition and checked it with a separate player and my own cue sheet. Environment was CPython 3.12.14, NumPy 2.3.5, FFmpeg/ffprobe 7.1.5 and local Chromium.

## Reopened stock and custom editions

```sh
python -B choir.py render sample/edition.json --out fresh
diff -rq fresh edition
python -B -m unittest -v
python -B verify_edition.py
ffprobe -v error -show_entries stream=codec_name:stream_tags=language -of compact edition/described.mp4
python -B choir.py locate edition/timing.json 310
python -B choir.py locate edition/timing.json 349
python -B choir.py locate edition/timing.json 619
```

All six tests passed. All fresh edition files matched the archive byte for byte. The rendered movie SHA-256 was `0334b744f19153abcf65d044afca9b9ce9e9b46b68881f5c5953d38432`. The 619-frame H.264 edition, 48 kHz stereo AAC and mov_text stream reopened. Both audio and caption language tags are `eng`. The largest per-frame mean grayscale difference against the expected source frame was 0.0619/255. Four decoded voice recording correlations exceeded 0.9987 and the lowest protected stereo bell/radio correlation was 0.999527.

Using the previous exact failure, I replaced the beam cue text with `"The lantern opens.\n\nA gold beam finds a torn red sail."` in a separate sheet pointing to the archived assets. I ran `python -B choir.py render paragraph.json --out paragraph-result` and extracted `ffmpeg -v error -i paragraph-result/described.mp4 -map 0:s:0 -f webvtt paragraph-embedded.vtt`. All six cues survived. The beam text had both sentences in the same event at 8.833–12.406 s with a single internal line break. The following lamp, original radio and departure events were complete. The radio read “We see you.” at 16.792–17.659 s. The sidecar retained its source IDs.

I operated a Chromium media element with the fresh MP4 and sidecar. A pointer click advanced playback, and Space paused it. Seeks to 1.25, 6.50, 9.90, 13.20 and 17.20 s produced the expected opening, bell, beam, lamp and radio captions. The cue had finished at 24 s. I inspected newly captured paused images at 640×360 and 340×191 CSS pixels with native controls and the active English caption. The enlarged gold lamp and its rays are visible above the caption in both. The 340px desktop-browser simulation does not represent every mobile renderer or user-selected text size.

Frame lookup returned held source frame 257 at output 310, sample span [620000,622000) with reply clip samples [24000,26000). Output 349 returned resumed source frame 258, [698000,700000) with no voice. Out-of-range frame 619 exited 2 and reported [0,619).

## Physically encoded fractional timing

I ran `python -B fractional_reels.py --out fresh-clocks` and `diff -rq fresh-clocks evidence/fractional`. The two independently regenerated physical MP4s and measurements matched the archive. Both 24000/1001 and 30000/1001 outputs contained 162 optically labeled frames, 36 narration pulses, 35 boundaries and 37 embedded cues. Both reproduced zero lag at the probe points selected by the author. The 30000/1001 edit-level independent-duration rounding alternative drifted five samples, and single-frame rounded accumulation drifted 29.

I also authored a different 30000/1001 source under `/tmp/p15-p10-final-365d/reviewer-stress` and exercised the shipped CLI without importing its compiler. The MOV had 150 optically numbered 96×48 frames and a 48 kHz mono PCM pilot, `0.31*sin(2π*(321*t + 173*t²))`. I used the anchor sequence [0,1,1], every integer from 2 through 90, then [91,91,150]. The 95 zero-width extend cues cycled through 1600, 1601, 1602, 1603, 3202, 3203, 3204 and 3205 sample recordings, testing lengths around one and two frames. A separate minimal-fit oracle counted until the rounded end sample minus the rounded start sample contained the recording.

- All 95 recording start samples and inserted hold lengths agreed with that oracle. The 93 distinct boundaries produced 181 extra frames. The actual H.264 decoder returned all 331 source-frame labels in the predicted order, including the end-of-film hold. Decoding mov_text produced 96 events.
- Seven `locate` queries, including output 0 and 330, matched the optical source IDs and independently rounded PCM frame edges.
- At protected source frame 120, a 6,000-sample interior pilot waveform had best correlation 0.99999961 at lag −1 sample (20.8 µs). The resumed block starts at source frame 91 / output 269. Rounding those two segment edges and copying its PCM explains the measured one-sample difference from rounding frame 120 and its independently translated target frame. The observed distinction is relevant to sample-exact interior correspondence. No accumulated picture drift or dropped speech was found in these two stock fixtures and this additional stress run.

The original separate described-edition design remains consistent with the [W3C WAI description guide](https://www.w3.org/WAI/media/av/description/). Variable-frame-rate, HDR, feature-length scaling, assistive-technology compatibility across players and listener comprehension were outside this retest.
