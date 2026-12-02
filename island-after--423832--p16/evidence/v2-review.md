# Review and regression

P15 first viewed the desktop opening, touch opening and sparse endgame without seeing source. Their review found a faint shared-region texture, an unexplained last-seal ring and a missing New game glyph. The revised chart has stronger hatching and small patterned flags on shared squares, a ring key with the sealed coordinate, and a CSS-built arrow. The Seal-phase screenshot shows crosses and the original square's dashed circle.

Independent engine and browser review also identified a temporary-position error. After sliding F3 to D5 in The Hinge, the chart had displayed counts for the previous position. Territory and accessible marks now use the provisional beacon positions throughout the seal phase. The completed-turn record stays unchanged until the player seals. A browser regression now verifies Coral only 1, Tide only 0, Shared 5 with the relocated beacon unshaded; cancel restores the prior state.

Re-ran tests/browser.py in Chromium. The desktop, mobile, keyboard, touch, import/export, replay reload and provisional-position assertions passed. The standalone HTML also finished the human and navigator turns with every other HTTP request blocked. This managed Chromium denies file URL navigation by administrator policy; the localhost test serves only the single bundled file.
