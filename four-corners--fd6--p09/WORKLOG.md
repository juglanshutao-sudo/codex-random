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
