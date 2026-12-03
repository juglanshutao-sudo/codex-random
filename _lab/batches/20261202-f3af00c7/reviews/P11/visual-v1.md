# P11 independent visual and interaction review

2026-12-02–03 UTC · reviewer /root/visual · V1 candidate 9568d826

## Blind inspection before opening source or running the app

The desktop proof sheet makes the four frozen sectors visible, with long aligned streaks around the mixed center. The crop marks, sheet dimensions and color chips read as a print studio. The mobile proof puts the artwork first, and the blank square holes in the slide frame distinguish it visually from the desktop fill frame. The seed, stage and palette are readable on both, but the download button's far-right glyph appears as an empty square. A user viewing the mobile controls needs to scroll back to inspect the preview after changes.

## Frozen build and direct use

Reviewed 9568d826ec0baf8404e0a97c6da06b2ff55998a8 using `python /tmp/f3-freeze.py 9568d826 P11`. I read app.js, print.js, weave.js, index.html, the README and the preregistered art/print goals. I ran `node tests/kernel.cjs`, `python /tmp/f3-visual-ui.py P11 <extracted-project>` and `python /tmp/f3-visual-extra.py P11 <extracted-project>`. The latter two were separate Chromium drivers on a loopback static server.

- The order-18 proof survived 18→17→18 byte-for-byte in the rendered SVG. The three phase panels showed 238 retained, 238 moved and 342 total tiles; 104 of the 342 were new. At the bounds, order 1 cut was empty and order 32 fill contained 1,056 dominoes. The shipped kernel checked the 2 and 8 equally weighted small outcomes and 480 generated full boards.
- Changed palette, birth-age coding, single-layer selection and seed. A whitespace seed gave an actionable error. Entering “霜 & 星” and reloading reproduced the entire plate. The browser-downloaded 180 mm age slice reopened independently as an SVG with the correct title and 33 tile records. At width 320, tapping stage and order produced order-19 slide, 250 moved and 65 holes, with zero horizontal overflow. No uncaught browser errors.

## Findings and repair criteria

1. **Digital compositing fails.** Exported all four directional layers at order 31, indigo palette, seed “霜 & 星”, then overlaid the four SVG contents unchanged in their common 480 × 480 viewBox. Chromium rasterization made the resulting stack pixel-identical to the last plate. The stack differed from the combined proof across bounding box (86,24)–(456,456). Every exported plate starts with an opaque paper rectangle. Provide compositable single-ink outputs with shared registration and no opaque paper background, and keep a paper proof available. Specify how interior incisions and registration marks reconstruct the intended proof and regression-test real compositing.
2. **An existing-tab replay link can disagree with the artwork.** From default order 18, navigate in the same tab to `#order=2&phase=cut&palette=lichen&seed=other&layer=all&color=dir`. The address changes immediately but the proof remains order 18, POLAR-071, 342 fill tiles. Reload then shows order 02, seed other, two surviving tiles. Apply parsed fragment state on external hash changes and test both same-document navigation and fresh loading.
3. **Changing the color basis collides on name.** A birth-age layer and a direction layer produced distinct SVG bytes under the identical suggested filename `arctic-weave-霜___星-n31-fill-indigo-0.svg`. Include color basis in the suggested name, and preserve the existing metadata for exact Unicode seed reconstruction.
4. An unapplied seed draft “test draft” reverted to POLAR-071 when clicking a step arrow. Preserve the draft during unrelated controls and replace it when a replay or explicit reset truly supplies a new seed.
5. The frozen preview shows a missing-glyph box for the download arrow; an inline shape or a common supported glyph would remove the fallback. The [UCLouvain visual shuffle explanation](https://sites.uclouvain.be/aztecdiamond/algorithm/) also suggests a concrete learning enhancement: at low orders, identify a surviving tile across one cut→move transition or mark its former position to make the direction visible. The current proof and counts already distinguish the phases.

**V1 disposition:** generated geometry, reversibility through controls, and independent SVG reopening passed. Single-ink compositing and same-tab reproducibility require correction and a frozen recheck.
