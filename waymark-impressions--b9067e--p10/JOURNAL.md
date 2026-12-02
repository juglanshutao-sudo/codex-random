# Saltworks field press · production log

## V0 · prototype contract, 2 December 2026

Before drawing the plates, require three plausible first bridges per instruction; the entry-face mark shall reduce this to two. The relative turn and fixture together must leave exactly one complete two-leg walk. In reverse at least one decoy shall present the requested mark. All walks must connect from the previous find.

For the hidden box, four square printed stamps shall require different quarter-turns. Before reading the matching brass, a single incorrectly rotated stamp must produce a composite matching none of the five candidates. Removing any one stamp must leave at least two candidates compatible with the remaining positive impressions. The correct composite shall identify exactly one bridge face. These are finite checks over the printed game, not a claim about first-time human solve rates.

## V0 result

Ran `python3 marsh.py` and saved [the raw enumeration](evidence/v0-proof.json). All four survivor counts were 3 / 2 / 1. The single successful orientation among 256 and the two candidates per withheld layer met the preregistered conditions.

## V1 · complete playable edition

Built six printable field-book pages, two separate key pages and a screen-reader-friendly terminal journey. The plates carry an asymmetric triangle/ring registration pair. Their cell patterns differ in monochrome. A printed side can be traced or transcribed onto the bed without a transparency printer. Added a public Chinese route sheet and a replay containing a false find, a wrong impression and a recovery.

Ran `python3 play.py < demo/keeper-walk.txt`, `python3 printshop.py` and `python3 verify.py --paper`. Inspected rendered pages, then corrected the direction of the printed triangles and changed the hatch set to remain distinguishable after rotation. Rasterized the finished sheets in grayscale and read back every inked cell. The deliberately wrong first stamp changes six cells and the alternative fails every brass. Independent review pending; physical printing and first-time human play were not measured.
