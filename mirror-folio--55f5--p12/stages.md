# Development record

## V0 · Boundary events

The risk was whether numerical hit selection could survive long, nearly parallel paths without double-counting the last boundary or inventing a reflection at a corner. The bounded spike implemented nearest positive ray/segment hits and reflected direction vectors for three fixed convex polygons. Reject the implementation if the analytic square orbit disagrees with its repeating edge sequence, an ambiguous corner or grazing launch passes through as an ordinary hit, deterministic inputs diverge, or either residual exceeds 1e−10.

Run `node tests/engine.mjs`. The observed 19,440 ordinary contacts across three polygons and four seeds gave maximum reflection residual 3.2795e−14 and maximum boundary residual 6.4920e−16. The axial square alternated analytically known hits for 1,000 contacts. Corner, grazing and almost-parallel tests passed. Results are in [the raw record](evidence/v0-model.json). Finite sample coverage and floating-point tolerances limit the inference.

## V1 · Current-frame print

The complete interaction starts with a finished pull. Choose an edge system, alter its seed or angle, replay, pause, scrub and pull. Nine event histories now become a print with two ray inks, translucent bands when adjacent rays strike the same edge, and a marginal register encoding the center ray’s hit order. SVG and JSON preserve the shown frame. The local parser validates the recipe and regenerates the plate from numeric values.

The first browser round found that imported metadata keys serialized in another order. A canonical recipe writer removed that byte-level difference. Source inspection of the desktop and touch captures found a missing glyph in the open-file button. A drawn arrow replaced the glyph, and the seed-shuffle control now uses a drawn icon as well.

Run `python tests/browser.py` with Python Playwright, Chromium, and loopback access. The 1440×900 desktop case operated alternate geometry, changed seed and angle, paused at contact three for 420 ms, scrubbed, downloaded both formats, reopened them to the identical SVG DOM, rejected a malformed recipe and showed an invalid-seed message. The 390×844 touch case selected Triangle and Garnet, opened and dismissed Studio notes, and captured the full composition without horizontal overflow. See [desktop](evidence/desktop.png), [touch](evidence/mobile.png) and [browser results](evidence/v1-browser.json). This is the owner’s operation and image check. Independent review is managed by the batch lead.

Current limits include nine rays, three convex tables and fixed print dimensions. Narrow mobile margins favor the picture; the lettering within the reproduced sheet reads best when the exported vector is enlarged. The point model omits friction, spin, finite ball size and physical ink.

## V2 · Seed and import consistency

The independent V1 reviewer reproduced two failed cases on Chromium. An invalid seed over the 32-bit maximum still permitted SVG/JSON downloads from the old seed, and arrays containing an allowed string passed the import membership checks. Our separate browser harness reproduced the stale downloads and the invalid draft being overwritten by a later geometry edit. The imported array changed the preview and prevented further comparisons with the baseline.

Seed validation now runs on every input, immediately applies valid seeds, displays an actionable error for invalid drafts, and disables both exports. Other settings can be explored without losing the invalid draft. Loading a valid print or rolling a new seed replaces the draft. The import boundary checks both string types and membership before any state change. Rejection preserves the existing SVG and controls.

Run `python tests/review.py`. All eleven malformed inputs preserved the preview and reported an error, neither export fired on an invalid seed, invalid text survived a geometry change, and a corrected seed of 7 was exported. See [V2 regression results](evidence/v2-retest.json). This is the owner’s separate reproduction and retest; the independent review is in the batch records.
