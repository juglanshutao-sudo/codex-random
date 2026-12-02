# Concert Page

When an arranger calls a concert F, a D printed on one reed player's staff may be correct. Concert Page follows the MusicXML transposition in force at each written note and exports a CSV an editor can check against the conductor's score. It keeps an explicit unison distinct from a part whose transpose was never declared.

## Run a desk check

Requires Python 3.10+ and the standard library. Tested with Python 3.12.14 on Linux. From this directory run

```sh
python3 concert_page.py examples/desk-check.musicxml > notes.csv
python3 concert_page.py examples/desk-check.musicxml --changes > changes.csv
python3 concert_page.py examples/72c-TransposingInstruments-Change.xml --part P1
python3 -B verify.py
```

Open the CSV as UTF-8, importing fraction and measure-label columns as text. Pick a part and find the measure label printed on the score. In the desk example, reed desk R, measure A, note 3 reads D4 on staff 1. Its CSV row gives F4, coordinate 65, at quarter offset 1. The source ID `R:m1:x7.1` points to declaration 1 in XML child 7 of measure 1. Look it up in the changes CSV and find shift +3 at quarter offset 1/3 on staff 1. Moving to staff 2 keeps the earlier shift −2. In measure B an explicit zero on both staves restores unison. The string desk has an empty source and an undeclared unison assumption. Saved reports are in [events.csv](evidence/events.csv) and [changes.csv](evidence/changes.csv).

An actual instrument switch is included in the LilyPond 72c sample. The three written C4s yield E♭4, B♭3 and B♭3. The printed part label changes with the instrument. `--part` takes an XML part ID, consistent across label changes. Output goes to stdout. A parse or unsupported-input error exits 2 with a message on stderr, before writing rows.

## Check a shared octave-doubled part

A conductor’s cello/bass staff can contain a single written G2 that calls for both G2 and G1. Export the two sounding pitches on the same note row and look up the direction of the doubling in its declaration.

```sh
python3 concert_page.py examples/octave-desk.musicxml
python3 concert_page.py examples/octave-desk.musicxml --changes
```

| Measure | Quarter offset | Staff | Written | Concert | Doubled concert | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 1 | G2 | G2 (43) | G1 (31) | D:m1:x1.1 |
| 1 | 1 | 1 | D5 | C5 (72) | C6 (84) | D:m1:x6.1 |
| 1 | 1 | 2 | G3 | G3 (55) | G2 (43) | D:m1:x1.1 |
| 2 | 1 | 1 | E4 | E4 (64) |  | D:m2:x2.1 |

For a part with a double declaration, the CLI appends `double_concert` and `double_semitone_C4_60` to the event CSV and `double_direction` to the changes CSV. Each row still corresponds to one notated note. Dropping a double from a subsequent declaration clears the second sound for that scope. An unnumbered declaration also replaces earlier staff overrides. The original column layout applies to undoubled input and to undoubled parts selected with `--part`. Pass `--doubling-columns` to request the extended layout for every input in a batch. [Example events](evidence/octave-events.csv) · [Example changes](evidence/octave-changes.csv)

## Reading the ledger

- `measure_index` and `note_index` are one-based source indices. Notes include rests and unpitched entries in their source index. They produce no pitch row. `quarter_onset` counts quarter-note units from zero at the start of this printed measure. It preserves tuplets as exact fractions, independently of time signature and pickup numbering.
- Rows follow musical position within each part. Chord tones share the anchor onset. Grace rows have zero score duration, and cue rows are labeled. Each tied notation event has its own row. Repeats are read once in printed order.
- A declaration adds `chromatic + 12 × octave_change` to the written pitch coordinate (middle C = 60). If supplied, `diatonic` sets the concert letter spelling. For chromatic-only intervals, the fallback uses the next lower or equal natural with a positive alteration. An unchanged chromatic component preserves the written spelling across octave shifts. Microtonal alterations are exact, e.g. `F(+1/2)4`.
- Part-wide changes clear earlier staff overrides. At a shared position the part-wide entry applies first, then the numbered staff entry. Two declarations for the same scope and position are diagnosed as ambiguous. Source IDs remain attached to notes in later measures while the declaration is in force.

## Supported scope

Inputs are partwise MusicXML and MXL archives whose first declared rootfile contains a partwise score. XML members are limited to 32 MiB. Supports measure-boundary divisions changes, backup, forward and multiple voices/staves. Mid-measure resolution changes produce explicit errors. Octave doubling adds a second sounding pitch one octave below the transposed principal pitch by default, or above it when the declaration specifies `above="yes"`. Both pitches share the onset, letter name, alteration and source declaration. Omitted divisions use one division per quarter. Concert scores already encode their notes at concert pitch. Extraction instructions under `for-part` do not change the current written note. Clef display shifts and performance instructions such as bends, tremolo, octave-shift lines and tempo are outside this written-to-concert ledger. The output covers the declared instrument interval, not a synthesis of performed notes. A score-part name or a key signature alone never establishes transposition.

## Evidence and reuse

The small desk example and V0 experiment were authored for this project. LilyPond regression files 72b and 72c are unchanged copies from commit `405723b0048c32c83f0eb17b1df27054287ae2d2` with the [upstream MIT notice](examples/LILYPOND-LICENSE.txt). The separate commercial sample editions remain at their publisher. Test observations, download links and reproduction commands are in [source notes](docs/sources.md). Goals, test results and development history are in [the charter](docs/charter.md) and [the stage log](docs/stages.md).

Source retrieval used the web search tool and read-only HTTPS downloads. Development used Python's ElementTree, Fraction, zipfile, csv and subprocess modules. The score-order spike and ordinary CLI rechecks are reproducible offline. The two publisher-edition checks require the original files.

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
