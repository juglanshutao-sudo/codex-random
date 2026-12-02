# Sprigtrace

Follow a stroke in a branching illustration back to the character that produced it. Sprigtrace compiles a small L-system into an SVG specimen plate. A numbered stroke query highlights the segment and prints its source history, even when hundreds of segments came from the same rule.

![Fen Plume at generation four, with stroke 128 marked in vermilion](evidence/fen-plume.png)

## Draw and inspect

From this directory, use Python 3.10 or later. The compiler and verifier use only the standard library. The release evidence was produced with CPython 3.12.14 on Linux.

```sh
python3 sprigtrace.py examples/fen-plume.sprig -d 4 --stroke 128 -o plume.svg
python3 sprigtrace.py examples/fork.sprig -d 0 --at 400 550
python3 -B verify.py
```

Open `plume.svg` in a browser or vector editor. The red ring marks stroke 128 of 240. The JSON report on stdout includes its endpoints and a five-row ancestry. Its first rewrite at generation 1 selects the second trunk `F` in line 6, column 20. Three later applications of `F -> FF` select the right-hand child at line 7, column 12. Changing line 6 changes which part of the design grows this trunk. Changing line 7 affects every use of the doubling rule. Green ink lightens with branch nesting.

### Pick the stroke you can see

Open the SVG directly in a browser and click or tap a stem. The crosshair and readout show a pair such as `--at 371 366`. Append those arguments to the same grammar and generation command. On a phone, the readout appears below the horizontal rule and supports browser pinch zoom. A keyboard user can Tab to the plate, move the crosshair one unit with the arrow keys or ten units with Shift+arrow. Pasting the readout runs an exact numeric query in the compiler.

```sh
python3 sprigtrace.py examples/fen-plume.sprig -d 4 --at 371 366 -o picked.svg
python3 sprigtrace.py examples/fork.sprig -d 0 --at 400 550 --radius 0
```

The first command selects stroke 128. At the fork junction the second command returns `ties: [1, 2, 3]`. The selected stroke is 3, which was drawn last. Its origin is line 2, column 12. To follow the vertical branch at the same point, rerun the fork with `--stroke 2`. The [junction report](examples/fork-junction.json) records the complete result.

The coordinate space is the SVG's 800 × 700 viewBox, with y increasing downward. Picking measures the shortest distance to the finite, emitted centerline of each segment. The default hit radius is 6 plate units. `--radius` with `--at` accepts 0–1100. Distances within 10⁻⁸ plate units of the minimum share a tie. A miss returns a diagnostic with the nearest distance and preserves any existing output. A hit includes the candidate IDs in drawing order and the selected segment's full source ancestry. A new SVG marks that segment in red.

The standalone SVG embeds a small local script that converts screen coordinates to viewBox units. An SVG shown as an image or opened in a script-free viewer is a printable plate. A vector editor's object panel and position readout also work. SVG object IDs run from `stroke-1` upwards in drawing order, and each object's `data-source` gives its line and column. Omit `-o` for a JSON-only query. Redirect stdout to keep the report. The plate title comes from the input filename.

中文速用：在本目录运行第一条命令，打开生成的 `plume.svg`。红圈标出第 128 笔。终端输出的 `selection.ancestry` 依次给出公理和每轮改写的源文件行、列与字符。

| Example | What to inspect |
|---|---|
| [Fen Plume](examples/fen-plume.svg) · [grammar](examples/fen-plume.sprig) · [trace](examples/fen-plume.json) | Compare the 240-stroke generation 4 with generation 2 using the same grammar. |
| [Wind Comb](examples/wind-comb.svg) · [grammar](examples/wind-comb.sprig) | Two asymmetric growing tips generate 642 strokes at generation 6. |
| [Fork](examples/fork.svg) · [grammar](examples/fork.sprig) · [trace](examples/fork.json) | A three-stroke hand check. The final red segment goes from (1, 0) to (2, 0) after the turtle restores its position and direction. |

## Source language

```text
# Stem with a side branch
axiom X
angle 30
step 1
heading 90
rule X -> F[+X]F-X
```

Use one directive per line. The axiom is required and nonempty. A rule replaces one ASCII letter with a contiguous word of ASCII letters and the symbols `+ - [ ]`. A blank right side erases its predecessor. Uppercase and lowercase letters are distinct. Leading/trailing whitespace and `#` comments are accepted. `angle`, `step` and `heading` default to 25°, 1 unit and 90°. Angles and initial headings range from −360° to 360°. Steps range from 10⁻⁶ to 10⁶ units.

At generation zero, read the axiom directly. Each later generation rewrites every eligible letter once. A letter with no production keeps its source origin through subsequent generations. A terminal `F` advances and draws one segment. A terminal `f` advances with the pen up. Other letters have no drawing effect. The turtle starts at (0, 0) with positive y upward, and 0° faces east. `+` adds the angle and `-` subtracts it. `[` saves position and heading. `]` restores both without drawing. Branches must balance in the final stream, including pairs formed across production boundaries. A fully erased or invisible drawing has zero strokes and zero ink dimensions.

`bounds` lists minimum x, minimum y, maximum x and maximum y, measured over drawn endpoints. `dimensions` gives ink width and height in turtle units. SVG coordinates uniformly fit the ink to the plate and invert y. Within floating-point roundoff, horizontal or vertical spans can appear as tiny nonzero values. Stroke numbers, lines and columns start at 1. Replacement offsets and generation numbers start at 0. The last trace hop can precede the requested generation when its symbol survives unchanged.

## Limits and failure behavior

A dynamic program evaluates symbol multiplicities separately for each remaining depth. It estimates both final terminals and all symbol visits, including internal rewrites, before interpretation. Counts saturate once they exceed their respective budgets. That second count bounds costly unary chains and erasing productions. The maximum source is 65,536 UTF-8 bytes, depth is 0–64 and the default final-word limit is 100,000 symbols. `--limit` accepts 1–150,000. The independent work limit is 1,000,000 symbol visits.

An explicit stack of source-word cursors walks the derivation depth first. The active frame offsets recover a selected stroke's ancestry. A coordinate query projects segments onto the fitted plate, measures their serialized centerlines and replays the bounded symbol prefix to retrieve only the chosen lineage. Independent turtle frames restore branch state. The compiler retains the output segments for bounds and plotting, one origin per segment and the requested ancestry. Runtime after preflight scales with the tree visits and the output. Memory for traversal scales with rewrite depth and open branch count, plus storage for the vector drawing.

Syntax, bracket and budget failures return exit 2 and a terminal diagnostic. Invalid input is rejected before the temporary SVG is published. Input and SVG output paths must differ. The 2D language uses deterministic single-letter productions. A stroke's trace describes its drawn symbol. Position and heading may also have been affected by preceding movement, rotation or branch commands.

## Why these references matter

A generative illustrator choosing which rule to edit needs to distinguish nearby strokes that came from different expansions. A learner can hand-check a three-line drawing and then use the same operation on a large specimen. The following sources establish the teaching and visual-modeling contexts. User adoption has not been measured.

| Reference | Observed capability | Sprigtrace comparison |
|---|---|---|
| [Daniel Shiffman, The Nature of Code, chapter 8](https://natureofcode.com/fractals/) | The L-system examples build a next-generation string and interpret a turtle vocabulary, including save and restore. | The independent oracle also builds full generations. The compiler traverses a derivation lazily and records which sibling produced the selected segment. Our positive turns go counterclockwise in Cartesian space. |
| [Algorithmic Botany, L-studio user's guide](https://algorithmicbotany.org/lstudio/whatis.html) | Its cpfg and lpfg simulators read model files to produce visual representations. L-studio includes model editors, sample plants and environmental simulation tools. | A single text file and local command produce a static 2D plate and a source query here. Direct manipulation inspired the plate crosshair. A click on the illustration yields a coordinate query that resolves nearby and coincident geometry to source history. |
| [Python Software Foundation, turtle graphics](https://docs.python.org/3/library/turtle.html) | Forward and relative turn commands draw a path, and position and heading can be inspected. | The fork fixture exposes both saved coordinates and restored direction through its endpoints. SVG output and JSON work headlessly. |

## Reproduction and ownership

The [iteration record](ITERATIONS.md) gives commands, outcomes and outstanding questions. [V0](probes/v0.py) compares all terminal origins in three small rewrites. The [acceptance suite](verify.py) uses an eager annotated-string oracle with complex-number rotations, fixed-seed cases, exact hand plots, repeated renders and publication-failure checks. Raw summaries are in [evidence](evidence/). Regenerate the preview with Inkscape 1.4 using `inkscape examples/fen-plume.svg --export-filename=evidence/fen-plume.png --export-width=800`. Font availability can change raster appearance. SVG byte equality is tested with the same interpreter and math library.

Owner `/root/p13`, batch `20261201-3b56c536`, slot P13. The implementation, example grammars, original drawings and documentation are released under the [MIT license](LICENSE). Reference sites retain their own terms. The samples use locally generated geometry and system font substitutions. No reference images, model files or example code are bundled.

### Additional release checks

The standard verifier includes the independent SVG line-distance oracle, three title-layout regressions and the full original semantic suite. For actual glyph extents, run `python3 probes/title_layout.py` with Inkscape 1.4. For the browser workflow, run `python3 probes/browser_picker.py --screens /tmp/sprigtrace-screens` with Playwright for Python 1.62.0 and a local Chromium executable on PATH (or set `CHROMIUM` to its path). This optional probe serves the examples over loopback, drives a mouse, keyboard and two Chromium mobile viewports with touch at 320 and 390 CSS pixels, and queries the CLI using the resulting coordinates. [Measured text sizes and touch results](evidence/v4-mobile.json) · [Desktop capture](evidence/picker-desktop.png) · [390-pixel capture](evidence/picker-mobile.png) · [320-pixel capture](evidence/picker-mobile-320.png) · [Compiler checks](evidence/v3.json).
