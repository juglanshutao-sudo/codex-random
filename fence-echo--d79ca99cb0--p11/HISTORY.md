# Production notebook

## V0 · Can the row carry a note?

The fixture placed one post at the top of two 3–4–5 triangles, with a six-metre direct route. The reflection arrived at 29.154519 ms. Depositing a unit hit at 48 kHz put weight on samples 1399 and 1400. The amplitude centroid recovered 1399.416909621. A separate one-sided uniform row increased the neighboring arrival interval from 0.1874 to 2.0843 ms. This established the digital placement and showed why the far end can give a lower pitch. Reproduce with `python -m evidence.v0`. [Captured output](evidence/V0.txt)

## V1 · Three scenes and a listener's edition

Wrote, timed and synthesized three original percussion scenes. Exported three stereo masters and six level-matched studies, score JSON, printable maps and playback playlist. Full WAV regeneration uses the same score and gain. Performed second-movement cue correction after comparing the reduced cycle to its six-event parent. The printed map was rasterized and the three pages inspected.

* Ran `python render.py --format mp3 --out listen` and `python render.py --out /tmp/d79-p11/pcm`. Full-file stereo levels for both renders appear in [the render log](evidence/V1-render.txt).
* Six automated checks cover geometry, fractional placement, route interpolation, PCM recombination, invalid routes, saved/edited score reproduction, existing outputs and a mid-render release overrun. The last case verifies removal of staged partial files. [Test log](evidence/V1-tests.txt)
* Decoded every shipped MP3 to interleaved stereo PCM. ffplay separately ran timed excerpts of each file through SDL's disk audio device. Captured channel levels from the playback sink distinguish each mix from its two studies. All nine files have side-channel energy; no decoded peaks hit full scale. [Decode and actual player output](evidence/V1-playback.txt)
* This environment supplied a file-backed audio device. Physical headphone monitoring and subjective listener reports remain unverified. The playback check documents decoded sound and signal arriving at the player output.

Verification dependencies are FFmpeg, ffprobe and ffplay with the SDL disk driver; these are separate from the listening edition itself. The saved scores, synthesis and geometry were authored for this edition. No recordings, melodies or figures were copied from the research sources.

## V2 · A player can follow the two routes on paper

Independent playback and score review found that the times on the walking map could not be recovered from the printed edition. The rebuilt score gives each walking keyframe in seconds and both performers’ positions in metres. Movement 2 distinguishes holding at the opening from restarting the long pattern at 14.24 s. In movement 3 the walking turn occurs at 13.10 s and the reversed percussion cue occurs at 13.43 s. The three pages were regenerated and their text extracted with pdftotext; the rasterized third page showed the timing table alongside the map. All six existing geometry, playback and failure-path tests passed. [Tests](evidence/V2-tests.txt) · [Performing score](walking-score.pdf)

## V3 · Hear what the walking route contributes to one strike

The score now lets a listener move the very same impact to another position, audition the two full mixes and their isolated returns, and check each ear's first and last reflection times. The four-second edition of Missing Teeth uses score times 0.54 s and 16 s. An equal-position control produces identical samples in both versions. A changed-position control checks first measured PCM arrivals against the geometric prediction in both ears. Three audition tests plus six existing tests passed. ffplay drove the entire shipped edition into a stereo SDL disk device. [Numerical timing](evidence/V3-timing.txt) · [Tests](evidence/V3-tests.txt) · [Playback receipt](evidence/V3-playback.txt)

## V4 · Make room for a longer walk

The independent reviewer's River Knot had 16 legal positions. Its 14 s table row shared a baseline with the percussion legend, and the last rows crossed the strike marks. The original three short movements retain their single-sheet plan, timing table, percussion staff and cues. Larger routes now have numbered, repeating-header tables. Each page in a movement carries its local sheet number. Coordinates keep extra precision when rounding to hundredths would change them.

Instructions wrap using their measured print width, including long unbroken text. A cue can continue onto later pages under its original timestamp. The map includes all row and actor coordinates, including elevations outside the original 0–4 m tick range. One stress score also exposed a CJK font that printed in Poppler and appeared blank in MuPDF. Embedding that font through Cairo restored visible, selectable characters in both readers.

The release score and four custom inputs produced 25 actual A4 pages. River Knot's 16th row now ends on its dedicated second sheet. Tidal Walk exercised 43 nodes, 21 timed cues, a long single token and negative coordinates. High Bank retained both 1.001 s and 1.002 s in its short table, plotted a 48 m listener position and carried one instruction over three further sheets. Delta exercised 83 nodes and a 2,103-character Chinese passage. PDF extraction recovered the final cue in each case. MuPDF rendered 24,325 dark pixels in Delta's last-page cue area after font embedding. The rasterized pages and selected full-size samples were opened for visual inspection. All fourteen print, geometry and audition tests passed.

Rebuild any of the four input examples with `python make_score.py --score evidence/V4-inputs/river.json --out river.pdf`, substituting the desired file. River Knot is the independent review fixture; the other three are original print-stress examples. [Inputs](evidence/V4-inputs/) · [Rendered proof](evidence/V4-print-proof.jpg) · [Page and decoding measurements](evidence/V4-pdf.txt) · [Regression tests](evidence/V4-tests.txt)
