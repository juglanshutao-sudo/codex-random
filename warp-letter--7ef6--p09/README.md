# Warp Letter · 名字织谱

Turn a phrase into a printable four-shaft weaving study. Each mapped letter keeps its place in the threading. The printed plate pairs a repeated face-color drawdown with the count of inserted shafts and the longest float. The companion work order tells you how to thread, tie and treadle. Inspect the two original studies below.

![Bracken Tide, green and apricot](evidence/bracken.png) ![芦月回舟, lilac and plum](evidence/reed.png)

## Make a plate

Use Python 3.9+ with the standard library. From this directory, run:

```sh
python warp.py name "Wren Alder" my-wren
python warp.py build examples/reed.json my-reed
python warp.py reopen my-reed/plate.svg recovered
python verify.py
```

Open or print `my-wren/plate.svg` in a browser. Follow `instructions.txt` in working order. Edit `recipe.json` to change the phrase, letter-to-shaft groups, four treadle lift sets, pick sequence, two yarn colors or horizontal repeat count. Run `python warp.py build my-wren/recipe.json revised` to preview the result. Output directories must be new or empty. To move a study between machines, carry the SVG and reopen its embedded JSON recipe. Editing graphic shapes by hand does not update the recipe.

The default four groups cycle A–Z over shafts 1–4. Four custom disjoint Unicode alphanumeric groups support names in other scripts; see `examples/reed.json`. NFC normalization combines decomposed letters; comparisons use case folding. Spaces and punctuation are ignored, other unmapped symbols are reported. Limits: 64 phrase characters, 1–64 picks, 1–12 horizontal repeats. The plate fits a whole number of vertical repeats at square cell aspect. Start at the bottom-left crossing. Text instructions and JSON use the same orientation.

## Read the structure

When adjacent encoded shafts share parity, insert the next shaft in cyclic order after the left neighbor (4 wraps to 1). Inspect the last-to-first edge as well. Every original conflict requires at least one insertion within that edge, and the chosen bridge solves both new adjacencies. This is minimum insertion count with the input fixed. It is a design convention, not a full overshot threading generator. Tie-ups model rising sheds; treadle t lifts exactly the shafts in lift set t.

`draft.json` records mapped letters, encoded shafts, repaired threading, insertion positions, the front-face Boolean drawdown, and a float ledger. True = warp on top. Each entry lists yarn direction, face, 1-based line, start, length and whether the run crosses the repeat seam. A warp line is an end and its start a pick; a weft line is a pick and its start an end. Both faces include runs of length one. A constant cyclic line has length null, meaning that yarn stays on the same face indefinitely. Periodic analysis assumes continuous tiling in both axes. Actual edges, yarn, sett, finishing, drape and strength require physical sampling.

## Context and provenance

References inspected 2026-12-01. Observation: Janet Dawson demonstrates that a name can alternate parity internally yet conflict across a repeat. Inference: identifying exactly where the added end belongs helps the handweaver check a personalized repeat before threading. The Academy teaches several creative fixes. Warp Letter makes one declared minimal choice and supplies the ledger. [Namedrafts and how to create them](https://handweavingacademy.com/how-do-you-create-a-namedraft/)

Schacht describes a thread-by-thread draft as instructions for setting up the loom and weaving the cloth. Here the work order is derived from letters and exposes both the original encoding and the added ends. [What is a weaving draft and how do I use it?](https://schachtspindle.com/blogs/faqs/what-is-a-weaving-draft-and-how-do-i-use-it)

WeaveDraft exposes interactive threading, tie-up and treadling, rising-shed coloring and longest-float statistics. This project takes a phrase as its source and exports a reconstructible plate plus an explicit cyclic ledger for both faces. Inverse-weave approaches start from target pixels and infer a draft; this forward pipeline maps letters into shafts before computing any pixels. [WeaveDraft drawdown](https://weavedraft.app/weaving-drawdown/)

Both phrases, palettes, recipe combinations, SVG layouts and examples were authored for this project. Sources were consulted for concepts only; no third-party patterns, images, source code or sample files were imported. Standard weave structures serve as fixtures.

## Development evidence

- V0. Prespecified risks and rejection criteria in [V0.md](evidence/V0.md). Run `python probe.py`. [Raw result](evidence/v0.json) covers 1,364 shaft rings and 510 binary rings.
- V1. Added recipe validation, recoverable SVG, loom work order, per-face records and two original studies. Run `python verify.py` for plain weave, straight twill, unbound yarns, bad inputs, checked-in examples, same-file refusal, recovered bundles and coordinate-by-coordinate SVG fill comparisons. [Raw verification](evidence/v1.json). Rendered both sample plates with `inkscape examples/bracken/plate.svg -w 400 -o evidence/bracken.png` and the equivalent reed command; visually inspected both.
- Remaining scope: fully periodic four-shaft simulations with one warp and one weft color. Bridges solve parity only and may leave long or unbounded floats. Work orders were checked computationally; no sample was physically woven.

## Review response and loom worksheet

V2 addresses [review finding P09-01](reviews/v1-practice.md). At 64 W characters the earlier title measured 1,130.48 units across the 800-unit sheet. The header now splits longer names over multiple baselines with a conservative character budget. Rendered maximum-length Latin, Chinese and mixed names retained all 64 characters, nine complete text bounds and byte-identical recovered outputs. Reproduce with Inkscape 1.4 and `python title_check.py /tmp/warp-letter-titles`. See [original title measurement](evidence/v2-baseline.txt), [updated measurements](evidence/v2.json), [Latin](evidence/title-latin.png), [Chinese](evidence/title-cjk.png) and [mixed](evidence/title-mixed.png). Glyph shapes and line widths depend on the installed fonts.

V3 adds `loom.svg` to every bundle. Print the colored plate for the overall pattern and the numbered loom sheet for setup. At the upper left, the brown index counts original letters, a plus marks a bridge, and the second index counts actual warp ends. Shaft 1 sits at the bottom of the threading. The upper right lists the four treadle lift sets. The lower right gives treadling in pick order, read from bottom up. The lower left shows one full repeat. Large legal drafts produce large vector worksheets suitable for zoom or tiled print.

The worksheet prints the longest seam example for each face, yarn direction and finite/unbounded class, choosing the earliest line on ties. Read a finite witness across the vertical bar into the next repeat. The complete ledger remains in `draft.json`. In the [seam fixture](examples/seam/loom.svg), front warp end 1 spans picks 4–6 and then pick 1. Front and back wefts also have completely unbound lines. The test recipe repeats A four times; its purpose is to expose binding problems.

Run `python verify.py` to recreate all three five-file bundles, reopen their engraved recipes from `plate.svg`, and compare their files byte-for-byte. The independent worksheet reader uses physical coordinates to reconstruct 416 printed cells and checks 11 printed seam witnesses against maximal runs in three tiled copies. The plate reader separately checks 176 vector crossing colors. [V3 results](evidence/v3.json) · [Rendered worksheet](evidence/seam-worksheet.png). The review stages use the same computational four-shaft model; physical sampling remains open.
