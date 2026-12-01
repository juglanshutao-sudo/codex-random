# Studio brief and design comparison

P10 · 20261201-fe49a5ab · owner /root/p10. A printmaker can compose a fictional basin by ordering processes. The artistic question is whether the age of a fault can be read in the way a younger layer drapes over it. Divide Atlas uses drainage as its mechanism. Strata Press edits temporal contacts to produce a reusable print. Input is a seed and a chronological sequence. Deliverables are an editable JSON recipe and the displayed SVG plate.

## Four directions considered

| Direction | Structure and material | First gesture and trade-off |
|---|---|---|
| Survey folio | Warm paper, narrow serif headline, framed horizontal plate with a separate upright history column, olive and rust | Select an event by its specimen swatch. The print retains its identity when removed from the editor. Selected. |
| Dark seismic trace | Near-black background, narrow green traces, monospace numbers around a full-bleed section, tiny toggles along its x-axis | Scrub a waveform under the section. Strong time reading, weaker lithology color and printable contrast. |
| Cut-paper theatre | Bright monochrome silhouettes and tall stacked bands, broad gaps between pieces, stage operated with a row of handles | Drag a layer onto the stage. Encourages confusing sedimentary beds with events that modify multiple beds. |
| Vertical drill core | Long thin central column and depth ruler, clipped lithology hatching, ledger-serif annotations branching sideways | Scroll down to expose older beds. Represents order well but removes the horizontal context needed to see the two sides of a fault. |

The selected folio uses Instrument Serif for the plate title's hierarchy, a sans for action names and a mono face for numbers. Olive marks the primary output and clay red identifies the publisher's mark. Edit controls sit in a keyboard-accessible dialog. The only timed movement is a user-started 850 ms step replay. A range control addresses exact stages.

## Three references actually studied on 2026-12-01

1. The US National Park Service's Grand Canyon geology page sequences ancient crystalline basement, sediment deposition, plateau uplift and later downcutting and widening. We translated the time-order argument into editable accumulation and removal, with visible truncation of older contacts. NPS documents actual locations and ages. This studio generates neither surveyed sections nor dated strata. [NPS geology](https://www.nps.gov/grca/learn/nature/grca-geology.htm)
2. Read D3 Shape v3.2.0's area generator, especially its saved first boundary, reverse iteration when closing each run, and defined/undefined breaks. A bed here is also a filled area between two sampled boundaries. Original contacts are retained separately so incision clips internal lines. The implementation is original native JS and does not import D3's curve factory or generalized streaming API. [D3 area source](https://github.com/d3/d3-shape/blob/v3.2.0/src/area.js)
3. Read the SVG 2 painting chapter, particularly fill, stroke joins, layering of strokes above fills and painting with referenced pattern servers. The print uses six material swatches and paths, hatches and clip paths in one document. The exported plate retains its graphic construction for vector editors. Typography inside the SVG uses generic available system faces, so a different viewer can choose different glyph outlines. [W3C SVG 2 painting](https://www.w3.org/TR/SVG2/painting.html)

Read Codex Designer native branch 8485e3bc873d5c6395afc0cfbcbae52560ca8ce3, including design-methodology, wish-toolkit, craft-patterns and the daylight editorial example. Applied its visual divergence, original mechanism, screenshot inspection and export validation. No viewer template or generative-art library is used. Two Instrument Serif files were obtained from Google Fonts under the [SIL OFL](../fonts/OFL.txt). The artwork, original patterns, interface icons, model and starting recipe were created for this project. No images, map data or external services are used at runtime.
