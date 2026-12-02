# Knotfolio

Compile an open braid into a printable pattern. Each row shows which labeled cord goes over its neighbor, its motion across numbered lanes and the uninterrupted top strand in the drawing. A second book starts at the actual finish and guides unbraiding in reverse.

[Print Undertow – make (2 A4 pages)](evidence/undertow-make.pdf) · [Print Undertow – unmake](evidence/undertow-unmake.pdf) · [Editable score](examples/undertow.json)

![Four actual printed leaves of the Undertow braid](evidence/previews/all-four.png)

## Make a folio

Use Python 3.10+ with the standard library. The compiler works offline. Run these commands in this directory. Give it a fresh output folder.

```sh
python3 -B knotfolio.py examples/undertow.json my-folio
```

```text
Undertow · 28 crossings · 2 sheet(s) per direction
Finish  C D B E A
Return  A B C D E
```

Open `my-folio/make/sheet-0001.svg` and print at 100% on A4. Lay out your labeled cords in the IN order, left to right, secure the anchored end, and follow the chart from top to bottom with its drawn face toward you. In “A over B  1 → 2”, lift A from lane 1 and cross it over B into lane 2. Mark the current row as you go. Compare OUT with the next leaf's IN before proceeding. To undo, keep the original face up and work from the loose ends using the `unmake/` leaves. The undo book numbers its own steps from 1. Beneath each undo row, M gives the original make row. The section and pass printed alongside it refer to the original make book; for example, undo 4 is make 25, Ebb pass 2.

To create one PDF per direction, install Inkscape and Poppler's `pdfunite` and use a fresh filename. The supplied PDFs are ready to print.

```sh
python3 -B print_book.py my-folio make undertow-print.pdf
python3 -B print_book.py my-folio unmake undertow-return.pdf
```

## Resume a braid on the bench

Read the loose ends left to right with the original face up. Use the cord letters, including any tags attached to cords of the same color. Search completed make rows in a compiled folio. For Undertow, the observed order E D C B A occurs twice.

```sh
python3 -B recover.py find my-folio EDCBA
python3 -B recover.py find my-folio EDCBA --last B A
```

| Completed row | Last visible crossing | Continue | Roll back |
| --- | --- | --- | --- |
| 10 · Flood pass 3 | D over C | Make sheet 1, row 11 | Unmake sheet 2, row 19 |
| 22 · Ebb pass 2 | B over A | Make sheet 2, row 23 | Unmake sheet 1, row 7 |

The second command uses B over A to select the second candidate. A remembered interval such as `--between 15 25` can also narrow the search. Different braids can have the same end order, even with a single matching position in this folio. Compare the last visible crossing against your work before choosing a row. When multiple candidates survive, the finder lists every one. An unknown orientation or unidentifiable cord needs to be resolved on the physical braid.

Save the chosen completed row in a new file. On a later day, reopen it alongside the original folio or a fresh compilation of the same score.

```sh
python3 -B recover.py mark my-folio EDCBA 22 my-pause.json --last B A
python3 -B recover.py open my-folio my-pause.json --card my-pause.svg
```

Print the A6 landscape SVG at 100%, or use the supplied PDF example. The card repeats the cord order, last move and both next sheet coordinates. The bookmark is bound to the folio's normalized inverse score, including thread labels and colors. A changed score, inconsistent ledger or bookmark order is reported before a card is created. The commands preserve existing files. Exit codes are 0 for a match or saved artifact, 1 for a valid search with no candidates, and 2 for invalid input or an inconsistent folio. Row 0 represents setup. A completed last row only offers rollback. [Printed card](evidence/recovery/row-22.pdf) · [Reopenable bookmark](evidence/recovery/row-22.json) · [Actual candidate searches](evidence/recovery/candidates.txt)

## Author a score

Each thread has a unique uppercase letter, a material or color name and a six-digit hex ink. The thread list gives the default starting order. Optional `start` and `expect_end` each list all letters once. A disagreement with the declared finish stops compilation and reports the calculated order.

```json
{
  "title": "One crossing",
  "threads": [
    {"id": "A", "name": "Madder", "ink": "#A23C31"},
    {"id": "B", "name": "Flax", "ink": "#BC8940"}
  ],
  "sections": [{"name": "Turn", "word": [1], "repeat": 1}],
  "expect_end": ["B", "A"]
}
```

For a positive generator `i`, the current cord in lane `i` goes over the one in lane `i+1`. A negative generator `-i` sends the right cord over the left. The index identifies the current lane pair. The letters stay attached to the physical cords. Each crossing swaps those neighbors. Sections run in file order, generators in array order and repetitions consecutively. A section with an empty word contributes zero crossings. The full inverse reverses section order and the generators in each section, and negates each generator. Repetitions retain their counts.

A folio supports 2–12 cords, 0–20,000 expanded crossings, up to 2,000 sections and 2 MiB of UTF-8 JSON. The 14-row A4 layout places page breaks mid-section when needed. Titles, section names and thread names allow up to 42, 22 and 14 display cells respectively. Repeated material colors are valid. The compiler preserves the specified crossing sequence, including cancellable pairs. Its endpoint check reports a permutation. Determining general braid equality, closed knots, tension and material length require other methods.

## Follow the data

| Output in the folio | How to use it |
| --- | --- |
| `make/` and `unmake/` SVG leaves | Print the direction being worked. Each sheet repeats the thread key and gives incoming and outgoing identities. |
| `ledger.tsv` in each direction | Audit every crossing, its section, repetition, signed generator, cord roles and resulting left-to-right order. |
| `threads.tsv` in each direction | Filter a cord's path by its letter and read each move, lane, role and partner in order. Cords keep their lane between listed moves. |
| `unmake/crosswalk.tsv` | Locate the corresponding make and unmake rows, sheets and original repeat pass. |
| `inverse.json` | Reopen or edit the return score. Compile it as a new score to reproduce the unmaking ledger. |
| `manifest.json` | Look up actual start, finish and restored orders plus page and crossing counts. |

## Evidence and reproduction

The audience is a pattern author working with identifiable free ends. Two craft-makers' accounts document alternating hand passes, shifting cord groups, and work with repeated colors. NRICH explicitly asks learners to exchange written instructions and inspect end orders. The layout also draws on SageMath's underpass gaps and orientation controls. Direct observations, inferences and the provenance of the four-crossing real-workflow exercise are recorded together. [Sources and comparisons](evidence/sources.md) · [Workshop exercise](evidence/inputs/potter-pass.json) · [Charter](docs/charter.md)

```sh
python3 -B verify.py
python3 -B verify_print.py
```

The first command needs only Python. The second also uses Inkscape, `pdfunite`, `pdfinfo`, `pdftoppm` and `pdftotext`. It checks fresh and retained folio PDFs and recovery cards. Tested with Python 3.12.14 and Inkscape 1.4 on Linux. The four PNG previews are rasterizations of the actual demo PDFs with PyMuPDF, assembled using Pillow. The compiler, checks and SVG renderer are original Python. Development used the Superpowers testing and verification workflows, public source lookup, local rendering and visual inspection. Results, milestones and remaining field limits are recorded in [the stage log](docs/stages.md).

Original project code, sample scores and illustrations are available under the MIT license. The source documents linked above retain their authors' terms. PDFs embed subsets of Liberation Serif and DejaVu Sans/Mono. [Liberation license](docs/font-licenses/Liberation.txt) · [DejaVu license](docs/font-licenses/DejaVu.txt). [License](LICENSE)

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
