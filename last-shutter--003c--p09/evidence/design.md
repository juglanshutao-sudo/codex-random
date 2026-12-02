# Interface directions

Design decision, 2026-12-02. The player needs to recognize open numbers, see a roll, make a sum and understand why it mattered.

| Direction | Layout and surface | Gesture and tradeoff |
|---|---|---|
| Folding table | Wide horizontal ochre shutter rail inside dark teal felt, cream score slip in the right margin, oversized slab-serif masthead | Touch the actual number. The geometry teaches the relationship between dice and shutters. The 9-wide rail needs a different mobile layout. |
| Probability atlas | Large central triangular distribution of totals with subset labels to the left, pale graph paper and fine blue ink | Click a reachable total then one of its branches. Excellent for teaching the DP, excessive navigation for ordinary play. |
| Vertical adding machine | Tall red metal column, round keypad in a 3×3 grid above a white adding tape, condensed numerals | Compose a sum through keys, then pull a lever. Good on phones, but players cannot easily distinguish device keys from disappearing numbers. |
| Harbor signal flags | Nine bright pennants around a circular sky, dice in its center, past rounds as stacked horizon bands | Lower individual flags. A clear celebratory image but the circular order makes sums slower to scan. |

Selected folding table. The dice and shutters share one board, while the scorecard can be read separately. Number keys toggle shutters, Enter confirms or rolls. The board changes to two rows of shutters on narrow screens to preserve touch targets. The masthead, felt, ivory slip and vermilion action each serve a different role. The screen reader receives the same rolling and selection feedback. A reduced-motion query removes button movement.

Consulted the local Codex Designer native SKILL.md, design-methodology.md and wish-toolkit.md on 2026-12-02. Used the four-direction comparison and actual Chromium inspection approach. All game visuals are original CSS and inline geometric marks.
