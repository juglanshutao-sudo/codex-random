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

Open `my-folio/make/sheet-0001.svg` and print at 100% on A4. Lay out your labeled cords in the IN order, left to right, secure the anchored end, and follow the chart from top to bottom with its drawn face toward you. In “A over B  1 → 2”, lift A from lane 1 and cross it over B into lane 2. Mark the current row as you go. Compare OUT with the next leaf's IN before proceeding. To undo, keep the original face up and work from the loose ends using the `unmake/` leaves. The undo book numbers its own steps from 1.

To create one PDF per direction, install Inkscape and Poppler's `pdfunite` and use a fresh filename. The supplied PDFs are ready to print.

```sh
python3 -B print_book.py my-folio make undertow-print.pdf
python3 -B print_book.py my-folio unmake undertow-return.pdf
```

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
| `inverse.json` | Reopen or edit the return score. Compile it as a new score to reproduce the unmaking ledger. |
| `manifest.json` | Look up actual start, finish and restored orders plus page and crossing counts. |

## Evidence and reproduction

The audience is a pattern author working with identifiable free ends. Two craft-makers' accounts document alternating hand passes, shifting cord groups, and work with repeated colors. NRICH explicitly asks learners to exchange written instructions and inspect end orders. The layout also draws on SageMath's underpass gaps and orientation controls. Direct observations, inferences and the provenance of the four-crossing real-workflow exercise are recorded together. [Sources and comparisons](evidence/sources.md) · [Workshop exercise](evidence/inputs/potter-pass.json) · [Charter](docs/charter.md)

```sh
python3 -B verify.py
python3 -B verify_print.py
```

The first command needs only Python. The second also uses Inkscape, `pdfunite`, `pdfinfo` and `pdftoppm` and checks fresh and retained PDFs. Tested with Python 3.12.14 and Inkscape 1.4 on Linux. The four PNG previews are rasterizations of the actual demo PDFs with PyMuPDF, assembled using Pillow. The compiler, checks and SVG renderer are original Python. Development used the Superpowers testing and verification workflows, public source lookup, local rendering and visual inspection. Results, milestones and remaining field limits are recorded in [the stage log](docs/stages.md).

Original project code, sample scores and illustrations are available under the MIT license. The source documents linked above retain their authors' terms. PDFs embed subsets of Liberation Serif and DejaVu Sans/Mono. [Liberation license](docs/font-licenses/Liberation.txt) · [DejaVu license](docs/font-licenses/DejaVu.txt). [License](LICENSE)
