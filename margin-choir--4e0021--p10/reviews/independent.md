# Independent edition and authoring review

Reviewed 2026-12-02 by /root/calendar. I developed P15 and had no role in P10. The coordinator supplied a clean archive of the P10 directory at commit `040a0d8871fbb18190ad6e0400e7ce3a1ea171bb`, unpacked at `/tmp/p15-review-p10`. Temporary observations, scripts and fresh editions were kept under `/tmp/p15-p10-observations`. Disposition for this revision is **fix required**. The supplied film reproduces and plays. A paragraph break in a user-authored description silently removes later embedded captions, including dialogue.

## Blind visual pass

Goal supplied before inspection was to understand an original short film through an extended spoken description. I opened the actual six-frame contact sheet first and wrote a dated-session observation before reading the brief, cues or implementation. The red sail, lighthouse and gold beam made the boat's approach legible. I could barely distinguish the boat's lamp from the hull in the fourth frame. The fourth and fifth pictures appeared almost identical at sheet scale, so the radio event depended on sound. The last wide shot read as separation. The timeline labels did not identify which cut supplied the times.

Subsequent full-size decoding at 13.2 seconds revealed a gold circle with rays at the base of the sail. The narration identifies its location. The radio reply follows a deliberate frame hold. A paused 340-pixel-wide Chromium player places its default caption bar immediately over the tiny lamp. Desktop subtitles at 640 pixels fell below the boat. A foregrounded lamp or alternate sidecar cue placement would improve small-screen reading; native controller behavior varies.

## Media, controls and text

I ran the following from the clean archive with Python 3.12.14, NumPy 2.3.5, Debian FFmpeg/ffprobe 7.1.5 and local Chromium. These commands use a fresh destination.

```sh
python -B choir.py plan sample/edition.json
python -B choir.py render sample/edition.json --out /tmp/p15-p10-observations/fresh
python -B -m unittest -v
python -B verify_edition.py
ffprobe -v error -show_streams -of json edition/described.mp4
ffmpeg -v error -i edition/described.mp4 -map 0:s:0 -f webvtt -
sha256sum edition/* /tmp/p15-p10-observations/fresh/*
```

All four supplied tests passed. Each of the three new files matched its committed counterpart byte for byte. The MP4 SHA-256 was `29460ab137c3b55a1083978657279e1e972300e8bb44e799cda063beb8803dc7`. The picture is 640×360 at 24 fps. There are 619 decoded frames across 25.791667 seconds, compared with a 528-frame source. The 40- and 51-frame extensions share the last displayed source frame, index 257. Decoded stereo is 48 kHz AAC. Independent ffprobe and subtitle extraction found six embedded events, including the radio at 16.792–17.659 s. The author's decoded audit reproduced bell correlations of 0.999933/0.999970 and radio correlations of 0.999556/0.999527 (left/right). All four recorded narration clips matched the appropriate decoded sections with correlation above 0.9987. Peak magnitude was 0.565. This verifies actual audio placement and protected sound preservation. I did not run a listener comprehension study.

In a temporary standards-based HTML media player I loaded the verified MP4 and its VTT as in-memory media after localhost delivery. Chromium reported duration 25.791667 s. A real pointer click on the play control advanced playback to 0.55 s and Space paused it. Seeking to 1.25, 6.50, 9.90, 13.20 and 17.20 s showed respectively the opening description, bell, beam, lamp and boat radio text. At 24 s the last cue had ended. I inspected actual desktop lamp/radio screenshots and the 340×191 narrow presentation. The shipped VTT identifies the two original events. ffprobe reported the embedded audio/caption language tags as `und`. Setting an explicit English language for this sample would improve discovery in players that select tracks by language.

## Counterexample and failure paths

In a separate temporary copy of the sample sheet with paths pointing to the archived assets, replace the beam cue's `text` with the JSON string `"The lantern opens.\n\nA gold beam finds a torn red sail."`. All spoken words match the recording. Run `choir.py render` to a fresh directory, then use the same ffmpeg WebVTT extraction command on the result. Render exits 0. Embedded extraction yields three cues, ending at 12.406 s with the truncated text “The lantern opens.” The later lamp, protected radio and departure captions disappear. `compile_sheet` only checks that text is a nonempty string and `write_vtt` emits it verbatim. Blank lines in WebVTT delimit blocks. Normalize paragraph breaks into a supported cue representation, or reject them with the cue ID before any output is published. Require all six complete recovered texts/timings on this input, or a clean rejected command with no edition, and test later dialogue survival.

Independent invalid-input probes also changed the beam cue to inline (exit 2, exceeds window by 40 frames), overlapped the first cue with the 6-second protected bell (exit 2, protected interval), and duplicated the beam ID (exit 2, unique IDs). A header-only source VTT and empty cue sheet rendered successfully. I inspected interval arithmetic, the protected-boundary check and serialization in `choir.py`. Asset provenance identifies original drawn scenes, an authored score, CMU Flite voices, DejaVu typography, CC BY 4.0 media and MIT software. The separate revised movie and captions follow the example in the [W3C WAI description guide](https://www.w3.org/WAI/media/av/description/) and [Able Player extended-description demonstration](https://ableplayer.github.io/ableplayer/demos/desc4.html).

The original sample's decoded picture, audio and captions are reproducible at this hash. After repair, rerun the paragraph counterexample, verify all subsequent dialogue in the reopened file and check ordinary single-line and intentional supported multiline text. If the sample or mixing changes, repeat visual, audio and timing checks on that revision.
