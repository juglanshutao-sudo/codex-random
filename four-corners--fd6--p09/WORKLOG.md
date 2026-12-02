# Edition notebook

## Visual directions · 2026-12-02

| Direction | Reading experience | Decision |
| --- | --- | --- |
| Square seating diagram | Four parts arranged around a center, colored approaches to the subject | Strong entrance map, awkward to hold while sight-singing |
| Facsimile tune-book | A broad single system per oblong folio, dense serif running heads | Familiar part order, excessive page turns for this short work |
| Rehearsal strips | Large single-part vertical strips, a separate row of beat markers | Good for learning a part, loses the relation between simultaneous lines |
| Two-page singing edition | A facing pair of portrait leaves, two four-staff systems per leaf, small rust-colored entry names over their bars | Selected for readable full-square alignment on a home printer |

The ink carries rhythm and pitch; the accent ties section labels to entrance cues. The underlay is italic and the four full part names recur at every system. The printed work has no moving parts or dependence on color. The author used the Codex Designer native brief and design methodology for this comparison and actual-size raster checks.

## V0 · 2026-12-02

The initial question was whether the short dotted entry would still have an identifiable pitch when a second copy entered above it. The probe used two overlapping additive tones on an eighth-note grid, four pitches per entry, a 2-beat delay and two tonics. Each 2,100-sample window had to contain at least twice the response at the expected frequency as at either adjacent semitone. The smallest observed ratio was 38.21. This establishes recoverable harmonic content in a simplified signal. Perceptual recognition by a singer remains an open question. [Probe](evidence/probe.py) · [Raw results](evidence/probe.json)

## V1 · 2026-12-02

Wrote 16 bars, 173 pitched attacks and six bars of single-part rest. The two-bar subject appears at successive downbeats in bars 5–8. Distinct answers overlap with newly composed countermelodies. Wrote a two-page vector engraver, stereo guide synthesizer with preparatory pitch and re-entry taps, and Standard MIDI File exporter. The ending puts G4, B3, G3 and G2 on one downbeat. Omitting the fifth leaves the open center of this final chord to the singers' overtones.

Inspected both pages rendered from the PDF. The first pass put the low alto's opening syllable against its head. Moved syllable baselines according to the lowest note in each staff and spread the staves. Looking at the low D and six-flat editions revealed crowding near the next section heading and the tenor's upper stems. Adjusted system gaps and tenor position at low tonics, and centered the bass-clef dots on the F line. The final default pages were opened again at 918 × 1,188 pixels, or 108 pixels per inch on US Letter. [Page 1](evidence/page-1.png) · [Page 2](evidence/page-2.png)

Ran `python verify.py` with NumPy 2.3.5, ReportLab 4.4.9 and PyMuPDF 1.26.6. Five checks passed, including reading the drawn notehead paths and underlay in four keys, parsing the MIDI event stream, and measuring a bass-entry WAV. `python evidence/audition.py /tmp/four-corners-audition.wav` decoded all five distributed MP3s. The square is 882,000 stereo frames, and each part is 937,125 including the count-in. All five targeted fundamentals fall within 0.16 Hz of the specified pitch. A playback audition was attempted with the mix and each part. The available audio input returned “audio content omitted because you do not support audio input,” so subjective listening is unverified. No acoustic performance or participant evaluation has taken place.

## Comparative gaps

Sacred Harp Australia's account of a live hollow square informed the named parts, variable pitch and square mix. The stereo guide can isolate pitches but cannot reproduce the ensemble response. State College's guide informed voice order, tenor melody, shapes and syllables on every attack. Unlike a conventional hymn with verses, this edition stays in the shapes throughout. LilyPond's support for movable shapes informed the key-change checks. This renderer serves these 16 bars and their supported keys; it has no general beaming, accidentals within a bar, lyric verses or arbitrary pagination. [Source links and rationale](DESIGN.md)

## V2 · 2026-12-02 · print revision

The independent blind and music reviewers inspected V1 commit `c5da8c5acfc8b6a8d8d66cdf8cfaa092f46c87cf`. Both could identify the four entrances and the common ending. Both reported tight “sol la” in tenor bar 5, tight “la sol” in tenor bar 14, and a small octave mark. The music reviewer independently decoded all 173 attacks in the individual MP3s and found maximum absolute pitch error of 1.380 cents.

Replaced linear time-to-width engraving with spacing proportional to the square root of each interval between consecutive onset columns. Every staff uses the union of the four parts' onsets. This preserves simultaneous vertical alignment while giving eighth-note syllables more space. In the regenerated PDF, each flagged gap expanded from 3.56 to 9.38 printer points. Enlarged the tenor's octave 8 from 7.5 to 11 points and lowered it below the clef's tail. Opened both complete 918 × 1,188 page renderings after regeneration and checked the first pages at the low D and six-flat extremes. The syllables are visibly separate and the octave numeral fits beneath all four tenor clefs. The score remains two US Letter pages. [Before/after measurements](evidence/print-spacing.json) · [Page 1](evidence/page-1.png) · [Page 2](evidence/page-2.png)

## V3 · 2026-12-02 · one seat in the square

The original ensemble and solo exports left a gap between learning a line in isolation and sustaining it against other singers. Added a repeatable guided/open exchange over a specified passage. Each pass begins with the singer's pitch and three taps. The guided pass brings the singer forward in the ensemble and cues the fuging entrance. The open pass removes that voice and its entrance taps. Both halves share the same mastering gain. Repeated cycles stream the same rendered blocks into one portable WAV. A silent selected part reports the silent bar range as a rehearsal error and preserves an existing output file.

The supplied alto exchange covers the entries and the alto's second bar at 84 bpm. Decoding the new MP3 gave 756,000 samples per channel across 34.285714 seconds. The open pass reaches the alto's unplayed entrance at 28.571429 seconds while the other three voices continue. Subtracting the two passes recovered all seven pitches of the target line within 0.36 cents. The residual between the two accompaniment-only windows was −62.98 dB relative to the accompaniment. Eight CLI/export checks passed. The test at the tenor's solo entry found exactly zero PCM samples of sound in the open bar, the returning bass in the next bar, and identical repeated pass samples. The five earlier MP3s retain their V1 SHA-256 digests. These checks establish the musical contents and timing; a human listening and singing trial remains outstanding. [Rehearsal exchange](demo/alto-exchange.mp3) · [Acoustic measurements](evidence/rehearsal.json) · [Verification](evidence/verification.txt)
