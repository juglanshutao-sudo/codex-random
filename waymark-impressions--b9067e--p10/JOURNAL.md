# Saltworks field press · production log

## V0 · prototype contract, 2 December 2026

Before drawing the plates, require three plausible first bridges per instruction; the entry-face mark shall reduce this to two. The relative turn and fixture together must leave exactly one complete two-leg walk. In reverse at least one decoy shall present the requested mark. All walks must connect from the previous find.

For the hidden box, four square printed stamps shall require different quarter-turns. Before reading the matching brass, a single incorrectly rotated stamp must produce a composite matching none of the five candidates. Removing any one stamp must leave at least two candidates compatible with the remaining positive impressions. The correct composite shall identify exactly one bridge face. These are finite checks over the printed game, not a claim about first-time human solve rates.

## V0 result

Ran `python3 marsh.py` and saved [the raw enumeration](evidence/v0-proof.json). All four survivor counts were 3 / 2 / 1. The single successful orientation among 256 and the two candidates per withheld layer met the preregistered conditions.

## V1 · complete playable edition

Built six printable field-book pages, two separate key pages and a screen-reader-friendly terminal journey. The plates carry an asymmetric triangle/ring registration pair. Their cell patterns differ in monochrome. A printed side can be traced or transcribed onto the bed without a transparency printer. Added a public Chinese route sheet and a replay containing a false find, a wrong impression and a recovery.

Ran `python3 play.py < demo/keeper-walk.txt`, `python3 printshop.py` and `python3 verify.py --paper`. Inspected rendered pages, then corrected the direction of the printed triangles and changed the hatch set to remain distinguishable after rotation. Rasterized the finished sheets in grayscale and read back every inked cell. The deliberately wrong first stamp changes six cells and the alternative fails every brass. Independent review pending; physical printing and first-time human play were not measured.

## V2 · recoverable walking and a balanced brass register

Replayed the independent detour B2 > B1 > B2 > C2 > C3. The frozen game denied the winch. Its candidate plates contained 26/27/26/26/26 cells; their union was the 27-cell candidate. Changed eligibility to read the last two physical edges beginning at this leg's recorded start. The log retains the actual detour. An arrival from another start or with the wrong face, turn or fixture still fails.

Recut all five plates with one shared body and four teeth in five possible positions. Every plate now has the same amount of ink, sits one cell short of the union and differs by two cells from every other plate. This also removes a consensus-image or pairwise-distance shortcut. Ran `python3 printshop.py` and `python3 verify.py --paper`; the [V2 record](evidence/v2-verification.json) includes four ordinary return detours, eight rejected wrong walks, 256 orientations, two surviving brasses with one stamp withheld, and raster checks of the new PDF.

## V3 · the actual return to the bridge, 3 December 2026

The independent [gameplay review](../_lab/batches/20261202-b9067e688427/reviews/P10/gameplay.md) found that the brass index also printed the closing cut. Revisited the final walk against the LbNA field-log practice and Atlas Quest bonus-box reference. Page 5 now provides only plates and approaches. Page 2 carries ten original engravings at the physical ends of the five candidate bridges. The player follows the matched crossing from the fourth find, reads the engraving at the arrival post, then uses the separate crew register on page 3 to choose among three pockets. The separate key holds the fifth seal. Its caption and the closing line explain what was found. The text expedition uses the same observations, crews and final choice. Revisiting an intermediate post by retracing an edge now also preserves the original waybill evidence; raw logs keep the excursion.

Rebuilt both books and rendered all eight sheets. Inspected an eight-page overview and the map and pocket page at reading size. Replayed the complete expedition, including a walk-back, a rotated impression and a wrong pocket. The [V3 raw verification](evidence/v3-verification.json) decoded all ten far/near glyphs against their grayscale printed legend, confirmed that the plateau of five 32-cell brasses is pairwise equidistant, and found no cut names on the candidate sheet. Eight false walks, a reverse bridge, incorrect rotation, incorrect cut and incorrect pocket all failed. Reproduction uses `python3 printshop.py`, `python3 verify.py --paper` and `python3 play.py < demo/keeper-walk.txt`. Tested printed geometry via PDF rasterization. An actual physical print and a new human trial remain unmeasured. V3 is submitted for independent recheck.
