# Editorial workflow and external evidence

Observations checked 2026-12-01. These are published workflows and inspected scores. No arranger interview or physical rehearsal was conducted.

1. The LilyPond notation reference §1.3.4 explains the distinction through what a written C sounds like, and shows why wrong settings matter to MIDI and cue generation. That motivates a human-readable written/concert pair plus an interval source an editor can inspect. [Instrument transpositions](https://lilypond.org/doc/v2.26/Documentation/notation/displaying-pitches)
2. The W3C Music Notation Community Group specifies that numbered transpositions apply to one staff, unnumbered to the part, and attributes take effect in musical order. This determined both the ledger columns and the two-pass design. Diatonic spelling can matter when two names have the same semitone coordinate, which occurs in 72b. [Transpose](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/transpose/) · [Attributes](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/attributes/) · [Diatonic](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/diatonic/)
3. LilyPond's regression collection describes 72b's written-pitch variants sounding together and 72c's E-flat to B-flat clarinet change. Read the description and actual fixtures. 72b encodes one extreme shift as six chromatic semitones plus three octaves, and two parts supply no transposition. A hand reading of 72c gives E-flat 4 followed by B-flat 3 twice. These are independent regression expectations. [Suite and license](https://lilypond.org/doc/v2.27/input/regression/musicxml/collated-files.html) · [Pinned input files](https://github.com/lilypond/lilypond/tree/405723b0048c32c83f0eb17b1df27054287ae2d2/input/regression/musicxml)
4. MakeMusic identifies transposition in its Mozart example and identifies its Lee Actor excerpt as an orchestral example. Both are Finale v27 exports edited for the sample set. Direct inspection found 22 part IDs (including two with no pitched rows) and 1,951 pitched entries in the Actor edition. Observable transpositions include +12 for piccolo, −7 for English horn, −2 for B-flat clarinet and −14 for bass clarinet. Mozart's five-part trio excerpt has an A clarinet in its pickup at written C5, sounding A4, among 186 pitched entries. The editor's need for easily traced changes is our inference from those files and the cited notation workflow. [Publisher's sample catalogue](https://www.musicxml.com/music-in-musicxml/example-set/)

## Reproduce the two edition checks

The editions carry copyright notices (MakeMusic for Mozart, Polygames for Actor). This project distributes only counts, source fingerprints, and a few single-event arithmetic checks. Fetch the editions separately and run

```sh
mkdir -p /tmp/concert-page-editions
curl -fL https://wpmedia.musicxml.com/wp-content/uploads/2021/06/ActorPreludeSample.musicxml -o /tmp/concert-page-editions/ActorPreludeSample.musicxml
curl -fL https://wpmedia.musicxml.com/wp-content/uploads/2021/06/MozartTrio.musicxml -o /tmp/concert-page-editions/MozartTrio.musicxml
python3 -B evidence/check_published.py /tmp/concert-page-editions
```

The check hashes each edition, runs the public command and uses seven hand-derived intervals. The Actor first English horn note, written D-flat 4, sounds G-flat 3 after dropping a perfect fifth. The first bass clarinet A-flat 3 descends a major ninth to G-flat 2. The other three Actor checks cover piccolo, clarinet and double bass. The Mozart checks compare the first clarinet note to an unchanged violin. Captured run output lives in [published.txt](../evidence/published.txt).


## Octave-doubling reference checked 2026-12-02

The W3C MusicXML 4.0 element reference gives shared cello/bass staves as the default downward case and mixed flute/piccolo staves as an upward case. The worked measure has a written G2, zero chromatic transposition, an empty double, and two rests. Reading the measure by hand gives one notated pitch with two sounding coordinates, 43 and 31. The original two-staff exercise in this project uses those pitch facts at its opening and supplies new material to test staff-specific changes. An explicit `above="no"` agrees with the default. The inherited letter spelling should survive moving a doubled pitch by 12 semitones, including a fractional alteration. [W3C double element](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/double/) · [W3C worked score measure](https://www.w3.org/2021/06/musicxml40/musicxml-reference/examples/double-element/)
