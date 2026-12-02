# Spore Toll

A pencil solitaire for one grower. The two colonies feed on the same patch. Can you afford a detour for nutrients before the rival takes your last fruit?

Print [the six A4 field sheets](campaign/field-sheets.pdf) one-sided in black and white. Each contains a complete game, numbered cells, rules and a turn ledger. Start with **First flush**. Circle cells for your colony and cross them out for the rival. The printed YOU and RIVAL already belong to the two colonies. Grow from any cell you own, including the original YOU. FRUIT is captured exactly like a blank cell. Your last fruit ends the game immediately. To retry, use a fresh sheet or erase your marks. [Solution book, including losing openings](campaign/solutions.md).

**Worked turn on First flush.** From D2, circle C2. Pay one of four enzyme and collect three on FEED, leaving six. The rival at B3 touches A3, B2, C3 and B4. A3 has the smallest number (1), so cross it out. Your next move may grow from either D2 or C2. You may preview either colony's future moves before committing.

## Generate and check a fresh game

Python 3.10+; game and solver use only the standard library. PDF generation and the full verification suite require ReportLab (verified with 4.4.9, BSD license). The full verification suite also uses Poppler’s pdftotext to check the actual PDF bounding boxes. The bundled printed campaign needs only a PDF viewer.

```sh
python3 spore.py generate 20 --tier 2 > patch.json
python3 spore.py print patch.json patch.pdf
python3 spore.py replay campaign/01.json C2
python3 spore.py hint campaign/02.json
python3 spore.py hint campaign/02.json --reveal
python3 spore.py solve patch.json
./verify.sh
```

For help without the solution book, pass your pencilled moves to **hint**. It counts how many legal moves still admit a win. Add `--reveal` to see one move and the expected rival reply. If your colony is already cut off, the coach gives the most recent recoverable turn so you can erase only the necessary entries.

Replay returns enzyme, rival replies and legal next moves. Illegal coordinates or unplayable moves exit nonzero. A legal, incomplete replay is valid and returns `won: false`. Solve supplies a shortest win plus which openings still allow victory. Generate tier 1 offers at least two openings; tiers 2 and 3 require a losing opening as well. Tier 3 adds a third fruit. These criteria measure choices and tempo. Human difficulty has not been measured.

JSON boards contain width, row-major terrain, an initial enzyme budget, title and a permutation of all claimable cell offsets in rival priority order. `.` costs one, `~` costs two, `+` costs one then feeds three, `F` is fruit, `#` rock, and `P/R` the two starts. The parser supports rectangular custom boards of 9–20 cells and widths 3–5. A finite four-thousand-attempt generator budget bounds rejection sampling. Exhaustion returns an error.

## Evidence and design

Breadth-first search merges identical (your territory, rival territory, enzyme) states and returns a shortest route since each transition consumes one turn. Cells claimed never become free. Independent set-based recursive search checks all six issued shortest lengths; [raw seed checks](evidence/core.jsonl), [verification](evidence/verification.txt), and [actual rendered sheet](evidence/first-flush.png) are included. Use `python3 campaign.py OUTPUT_DIRECTORY` to regenerate the fixed edition. [Design and three source comparisons](DESIGN.md) · [iterations and limits](STAGES.md).

Original game, generating rules, puzzle layouts and typesetting. No code or assets copied from the three comparison games. The design process used the codex-designer wish-native print design method. ReportLab supplies PDF commands and the embedded Bitstream Vera typeface ([font license](FONT-LICENSE.txt)). No human playtest or physical printer validation has been claimed.
