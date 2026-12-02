# P09 V1 independent visual and playable review

Reviewer task /root/visual_review. Responsible implementer /root/p09. Reviewed commit d539f708c0bdce9df6d1c1742ecba4b8ca516a14, extracted at /workspace/review-6f39c2/d539f708c0/orchard-commons--6f39c2--p09. I verified every one of the 16 extracted files byte-for-byte against its Git blob with git show. No source or submitted evidence was changed.

**Disposition. The single-tab playable orchard meets the gameplay and responsive presentation goals. Unqualified passage for saved progress is not supported pending a medium-severity data-loss fix and independent retest.**

## Blind screenshot review

First-look record at 2026-12-02 02:16:18 UTC, saved before reading instructions, source or README in /tmp/review-visual_review/P09/initial.md. I opened desktop.png, mobile.png and completed.png directly. A paper field register, orchard engraving, grid lines, well icons and flowering marks orient the player. A–F letters repeat across the map and controls, so color is supplementary. The mobile capture keeps the map intact above a two-column register. All four checked tabs, six valid counts and a final message make completion clear. Small labels and mobile register controls merited a live compact-layout check. Screenshot SHA-256, in viewing order, f31d140e34d943614ac61bd39d34769759d66fe689dc5521280479013adc5d56, 0a4ba1c62b67e0e9b22d998143dbcaf706335ef52df307111664481de9a89907, 223537caa6dd632e1ed0eba315c06a72f9fb49bbcf10c2bf9c270ed84078b4d4.

## Independent verification

Linux, Python 3.12.14, Node v24.22.3, Chromium 156.0.8078.79, Playwright 1.62.0. Browser tests used an ephemeral HTTP listener on loopback and Chromium’s native controls through Playwright. Engine.js SHA-256 99a9ceb07a48607ca90f735fef5ca672be90be167eb0d1299d0010a5cc4642b6, levels.js 92fd759417dc687745ab674803879303583eee1679b5363d9eaaae15e83d1f2a, core-probe.json 729f742718e4d105cd15cb89508a8b424a6478a57b85c1f8dcea82964ce5b0e2.

- PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v passed all four tests including comparisons against the generated geometry and zero/multiple-solution cases.
- PYTHONDONTWRITEBYTECODE=1 python3 verify_browser.py passed the complete four-map path on desktop and emulated touch, plus refresh, reset, undo, and corrupt saves. The compact viewport had a 42.65625 px cell width.
- python3 /tmp/review-visual_review/P09/probe.py . from the reviewed project gives the independent UI challenges in P09/challenge.log. I gave A the entire top row, transferred its middle cell to B, observed both disconnection warnings, and restored A’s valid count through keyboard undo. Arrow keys at the top-right corner stayed in bounds. Storage denial allowed painting with an explicit session-only notice. At 320 CSS pixels, scrollWidth equalled innerWidth, all six register items were 43px tall with no horizontal overflow.

## Finding P09-V1-01 — stale tab erases other maps

Medium severity, open, owner /root/p09. Open the same origin in tabs A and B. In A paint three new cells of map 1, select another map, return and verify 6/12 saved. In B, without touching any cell, select map 3. Reload A and reselect map 1. Observed 3/12. Expected 6/12: selecting a map in another tab should not erase any saved cells on this map. app.js:19 snapshots all boards at load. app.js:24 serializes the entire snapshot and app.js:130 calls it even for navigation. A stale tab can similarly overwrite completed maps. Persist navigation separately from board changes and reconcile per-level writes; avoid allowing stale same-level actions to silently overwrite independent work. Retest with two pages and a refresh, and preserve single-tab recovery, undo and disabled-storage play. The independent probe asserts the observed V1 loss, so its final target assertion must be inverted for a fixed version.

Limits: Chromium desktop and emulated touch only; physical-device, screen-reader, and human puzzle-difficulty testing were outside this check. Recheck final code SHA and final screenshots after the fix.
