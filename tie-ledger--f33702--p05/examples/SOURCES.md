# Sample scores

The three XML files and LICENSE come from LilyPond’s independent MusicXML regression suite. The MIT notice is reproduced in full in LICENSE. Retrieved on 2026-12-01. Git blob IDs identify the exact file contents.

| File | Upstream blob | Upstream description checked |
|---|---|---|
| 33b-Spanners-Tie.xml | eb792f2c81c9b94edc87b1dfd723f92485c8a254 | Two whole notes joined across a bar |
| 33i-Ties-NotEnded.xml | c13f3e23b9fa7f1d0136c44b777b6933a0d6f9ff | The tie starting at C stays open, D closes at E |
| 33k-Tie-Types.xml | 3035268b1d5e8a14f2353a0a24ee0b42626bcbb0 | A cross-voice tie, an enharmonic tie, three arpeggio ties and a laissez-vibrer marking |

[LilyPond score sources](https://github.com/lilypond/lilypond/tree/master/input/regression/musicxml) · [LilyPond test-suite catalogue](https://lilypond.org/doc/v2.27/input/regression/musicxml/collated-files.html)

The additional repertoire check in evidence/faure.txt used the W3C MusicXML tutorial’s four-measure excerpt of Gabriel Fauré’s *Après un rêve*, MusicXML Git blob 2f26406122568d62ba76f53f2ae8372220e9bc6e. The file credits Finale v27.0 for Mac + Manual Changes and MakeMusic, Inc. The repository contains the measured output. To repeat the additional check, obtain the score at the source link and run the same CLI on it. The three bundled cases are fully offline. [Score source](https://github.com/w3c-cg/musicxml/blob/e058b6271740fa948b9c97bd2580fcab9ad850fe/docs/src/data/examples/musicxml/tutorial-apres-un-reve.musicxml)
