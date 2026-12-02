# Iteration record

## V0 · Can one cursor stack recover a sibling's origin?

**Goal.** Keep shared productions from overwriting each sibling's replacement offset. Check what happens when a letter survives several generations or disappears entirely.

**Change.** Implemented a stack traversal and a separate eager rewrite that attaches an origin list to every character. Both receive the same three grammars and depths.

**Test.** Run `python3 probes/v0.py` and compare with [the raw output](evidence/v0.json). The square, a repeated branching rule with an untouched final F, and a system with an erasing rule produced 7, 65 and 17 final symbols. All character/ancestry pairs agreed. The untouched F retained a single axiom entry.

**Remaining.** The prototype stores origin lists for every character and lacks a growth budget, turtle interpreter, source parser and publish step.

## V1 · Compile and query a complete specimen

**Goal.** Draw bounded, deterministic generations and identify the exact source of a plotted stroke.

**Change.** Added the source language, saturating terminal and work preflight, generation-limited frame traversal, separate branch-state stack, selective ancestry capture, source diagnostics, atomic SVG publication and JSON output. One specimen emphasizes nested shoots, another uses two tip symbols, and a hand-plotted fork isolates branch restoration.

**Test.** Run `python3 -B verify.py`. The [recorded result](evidence/v1.json) covers 105 oracle cases, 332 endpoint/source checks, 121 ancestry queries and 33 publication-failure checks. The square closes within 10⁻⁸. The hand fork restores its eastward heading. Three example SVGs reproduced byte-for-byte. Opened all three rendered plates after rasterization with Inkscape 1.4 and checked the branch restoration, selection marks and margins.

**Remaining.** The visible object ID is currently the bridge from illustration to query. A source inspection feature for a plate coordinate could bring L-studio's direct model manipulation closer to a static file workflow while retaining the headless CLI. Independent review is pending.

## V2 · Restore the printed title margin

**Goal.** Resolve the independent studio review's only open finding. The review's long willow filename produced a 913.6-unit heading starting at x=36.36 on an 800-unit plate. I reproduced the measurement with its supplied probe.

**Change.** Wrapped longer headings into two rows and chose a font-size budget from the longest row. Very long display titles gain an ellipsis while the accessible SVG title keeps the complete name. Printable Unicode filenames and XML escaping remain supported.

**Test.** Run `python3 probes/title_layout.py` with Inkscape 1.4 for independent glyph measurements of the reported filename, 90 consecutive wide letters, a long CJK name and a short example. The original willow title now occupies 282.716 units from x=36.207. The [measurements](evidence/v2-layout.json) place all four titles within the margins. The full original verifier and independent studio probe passed again.

**Remaining.** Selecting a segment in the printed image still requires finding an object ID.

## V3 design decision · Picking a source from the illustration

Four interaction sketches were considered before implementation. A separate split-pane source editor would show the rule beside each drawing but require a second viewer. A magnifier lens would clarify dense lines but obscure intersections under the pointer. An always-on numbered overlay would clutter the 642-stroke comb. A movable crosshair on the specimen plate keeps its full shape visible and gives the command-line compiler the exact coordinates for an ancestry lookup. The selected design uses the existing vermilion ink for the crosshair, a single coordinate readout below the ink area and keyboard arrows for fine adjustment.

## V3 · Resolve a point on the plate to a rule lineage

**Goal.** Start from visible ink in the specimen and preserve ambiguity where strokes meet or coincide.

**Change.** Added `--at X Y` and a configurable pick radius. A shared plate transform and finite segment projection measure the actual SVG centerlines. The nearest tied stroke drawn last is selected, and every tied ID is returned so each can be traced. A bounded second traversal follows the selected stroke without constructing a new drawing. Standalone SVGs embed a crosshair with mouse, touch and keyboard controls to supply viewBox coordinates to this query.

**Test.** The [offline verifier](evidence/v3.json) compared 30 queries against a separate endpoint/triangle-altitude calculation on the serialized SVGs. It checked a three-way junction, two coincident segments with different source histories, 47 publication/error cases and three title regressions alongside the V1 checks. Chromium 156.0.8078.79 returned stroke 128 and source 7:12 from mouse and touch picks on the Fen Plume. Shift+Right followed by Up moved a keyboard-only pick to (410,372). Captured and inspected the actual [800 × 700 desktop](evidence/picker-desktop.png) and [390 × 844 narrow touchscreen window](evidence/v3-picker-mobile.png) views. On mobile the plate fits horizontally and the readout sits above the footer. [Browser results](evidence/v3-browser.json).

**Remaining.** ViewBox selection follows stroke centerlines. Stroke width does not affect the nearest-distance rule. Interactive readout requires a standalone SVG viewer with scripts enabled. The standard CLI and a vector editor's coordinates work headlessly. The independent ending review is pending.


## V4 · Read the coordinate on a phone

**Finding.** The first V3 browser probe enabled touch in a narrow viewport but omitted Chromium's mobile layout mode. The independent studio retest reproduced a 980-CSS-pixel layout on a 390-pixel device. The plate occupied about 318 pixels and the coordinate text measured 5.57 pixels after scaling. I confirmed this behavior before editing.

**Change.** Added the XHTML viewport declaration directly to the standalone SVG and enlarged its coordinate text for narrow screens. Moving the interactive readout into the bottom row keeps the metadata and selected branch visible. The renderer keeps the 800 × 700 viewBox. I compared the 885 serialized stroke elements across all three samples to their V3 counterparts, including their endpoints, paint and source attributes.

**Test.** Run `python3 probes/browser_picker.py --screens /tmp/sprigtrace-screens`. Both `is_mobile` and `has_touch` are enabled for the phone contexts. At 320 × 640, the plate fills 320 pixels and text measures 16 pixels after the SVG and visual viewport transforms. At 390 × 844, it fills 390 pixels and text measures 19.5 pixels. Each tap returned stroke 128, source 7:12, through the real CLI. The desktop click and keyboard checks and `python3 -B verify.py` passed. I inspected the [320-pixel capture](evidence/picker-mobile-320.png) and [390-pixel capture](evidence/picker-mobile.png). [Raw typography measurements](evidence/v4-mobile.json).

**Remaining.** The mobile checks use Chromium emulation. Physical-device browsers have not been tested.
