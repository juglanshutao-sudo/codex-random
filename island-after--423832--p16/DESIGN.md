# Design notebook

The assigned mechanism is a short Amazons variant with a single beacon per player. Every slide leaves its previous cell open. The seal can land there or travel through it. A player loses only when their next slide is impossible. The pilot must demonstrate both the vacated-cell rule and a disconnected position with play remaining.

| Direction | Composition and materials | Tradeoff |
| --- | --- | --- |
| Nautical chart on a survey table | A navy sea plate, sandy contour lines, outside coordinates and two painted beacons. Left board, narrow right-hand log. | Open routes and receding land read at the same time. Selected. |
| Letterpress type specimen | Large black square frame, low relief wood blocks, lettered tokens and slab titling. | A strong physical game, but little distinction between holes and unavailable cells. |
| Stage-light duologue | Two pools of coloured light on a matte black floor, symmetric sidebars, condensed white titles. | Highlights actors well but consumes the colour channels needed for territory. |
| Woven textile | Over-under threads, hemmed edges, bright contrasting shuttle shapes, tightly stacked annotations. | Diagonals and barriers compete with the weave. |

Chart colours combine deep blue-green water, sand, coral orange and bottle green. An italic serif title, system sans labels and monospaced coordinates set the scale. Ray destinations are round during movement and crosses during sealing. The board handles direct taps, keyboard exploration and an optional reachability overlay.

## Sources consulted

- PlayStrategy’s Amazons rules describe the queen slide, subsequent ray, backwards shot and actual no-move ending. Island After uses one beacon per side, irregular smaller islands and no capturing. [Amazons rules](https://playstrategy.org/variant/amazons)
- Berkeley CS 188 explains why fixed-depth minimax requires a static evaluation and when alpha-beta pruning preserves the decision. The navigator searches short endgames exhaustively and ranks larger positions by mobility and space. [Minimax](https://inst.eecs.berkeley.edu/~cs188/textbook/games/minimax.html)
- Lichess Chessground distinguishes last-move highlights, destination marks, coordinates and touch input. Those distinctions inform an independently drawn board with separate slide and seal affordances. [Chessground](https://github.com/lichess-org/chessground)

The local Codex Designer tactile-paper reference informed the spacing and physical edges. The artwork, layouts and implementation are original. No artwork or code from the references is included.
