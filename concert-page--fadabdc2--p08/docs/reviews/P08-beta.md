# Concert Page independent end-to-end review · V1

**Verdict — findings to resolve.** The two published editions, bundled LilyPond regressions and desk exercise passed. A measure-boundary divisions declaration reached after rewinding to beat zero causes incorrect onset, transposition, provenance and concert pitch in the exported note ledger.

**Scope.** Reviewer beta, /root/audit_beta, 2026-12-01. Clean archive of concert-page--fadabdc2--p08 at 49f8ab344a167d87fcdf8bc2fb99b00b9b8d9ee0, Linux x86_64, Python 3.12.14. Read charter, CLI, constraints, sources and evidence. CLI SHA-256 cbb6467c228df06dc101ab41d51185e851998ccc0e16605d1cae740ec1818b28. No project changes.

## Hands-on evidence

From the project directory I ran the commands below, all exit 0. REVIEW points to the sibling P08-beta directory. The final script deliberately invokes four invalid-input commands and asserts the CLI exits 2 with empty stdout.

```sh
python3 -B verify.py
python3 -B evidence/check_published.py /tmp/p08-concert
python3 -B "$REVIEW/p08-probe.py" . ../p08-results /tmp/p08-concert
```

I reopened the two publishers' exported notes and declaration CSVs from files, joining every declared result by source ID, part and shift. Lee Actor yielded 1,951 notes across 20 pitched parts and seven change rows, Mozart 186 notes across five parts and one change. Both source fingerprints matched those published in docs/sources.md, Actor 555d6d74718dcb4efb2faf7ef43a9691acdd7799be280f48b4ee9af1a85b8b2f, Mozart 8d491c8db4d19c886ec157e2c26fdda91ee8faa801e24b31aaf8cf092d73c63f. Seven advertised single-note spelling anchors passed. The test also exercised all ten original events, two licensed fixtures, MXL, errors and part filtering. Missing files, a missing required chromatic value, genuinely mid-measure resolution change, and backup before the beginning of a measure all produced explanatory stderr errors with no output rows. I did not do a note-by-note visual collation of the two editions or a rehearsal.

## Core finding

**High, silently incorrect score-time result on the advertised boundary-change plus multivoice combination.** See first-voice.musicxml and second-voice.musicxml in the sibling evidence directory. The scores have exactly the same musical events. In measure 1, divisions is 1. At the start of measure 2 it becomes 2. The same declaration is encoded either before voice 1 or after a full-measure backup to onset zero before voice 2. There is no occupied-time mid-measure resolution change. Both encodings give voice 1 two notes of duration two divisions each, so its second note, written D4, starts at quarter 1. The transpose of −2 is introduced in voice 2 after three divisions, at quarter 3/2, and should leave the earlier D4 alone.

Both commands succeeded. In the first score the emitted D4 has quarter 1 and concert D4. In the second it has quarter 2 and concert C4. measure_items in concert_page.py processes voice 1 with the inherited scale, permanently committing the earlier offsets before reading the boundary declaration for voice 2. The ledger attaches a future transpose to the earlier note. Resolve score-time-zero divisions for the entire measure, or fail explicitly if a late declaration cannot be disambiguated, and compare both the onset and pitch in a regression. P08 owner to fix and return both fixtures for independent recheck.

## References checked

The MusicXML reference defines score-time interpretation of attribute changes and divisions per quarter. Its backup rule forbids crossing a mid-measure change or measure boundary. The reproduction lands exactly on the current measure's start and has uniform divisions throughout that measure. The LilyPond regression collection and license substantiate the eleven concert-unison and instrument-change fixtures. MakeMusic identifies the Finale-exported, hand-edited sample editions used in the independent CSV reopening above. Comparisons covered their data and specifications. [W3C attributes](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/attributes/) · [W3C divisions](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/divisions/) · [W3C backup](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/backup/) · [LilyPond fixtures](https://lilypond.org/doc/v2.27/input/regression/musicxml/collated-files.html) · [MakeMusic editions](https://www.musicxml.com/music-in-musicxml/example-set/)
