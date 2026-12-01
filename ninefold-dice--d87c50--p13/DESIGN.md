# Ninefold Dice · production notes

P13, sequence 461, led by /root/p13. Solo browser game for tabletop players who enjoy reading a matchup before taking a risk. A seed sets the tour. Each of three rivals challenges the player to three duels. A draft locks three different dice into order before the rival shows the rest of the lineup. Two redraws last the whole tour. Two duels take a table, two tables take the tour. Play all nine to establish the final scorecard.

## Design comparison, before implementation

| Direction | First action | Strength | Cost |
|---|---|---|---|
| Bracket newspaper | Inspect a fixture, then open the draft | Emphasizes series progression | Adds a navigation step |
| Round tavern table | Drag dice into three chairs | Visually literal | Dragging and radial labels complicate touch and keyboard |
| Probability ledger | Sort pairs by exact odds | Excellent for comparing faces | The risk decision gets lost in numbers |
| Printed traveling dice club | Pick from four illustrated die cards beneath a rival's opening clue | Players can compare distinct silhouettes, face distributions and odds before committing the lineup | Needs an alternate stacked composition for small screens |

Chosen direction is the printed club. Show face numbers beside the illustrations. Show the opponent's tell before committing anything. A click on a die appends it to the lineup. A second click removes it. The live lineup exposes its order in text. Reveal a cast before permitting a redraw. Fonts are local serif and sans-serif families. Keyboard navigation uses native controls and a strong focus outline. Information survives in text independently of color.

## Prespecified checks

- Count all 36 face outcomes by independent histogram accumulation and compare all 16 ordered pairs against the engine. Split ties equally with a fair coin. Predicted strict cycle is Garnet over Ochre, Ochre over Jade, Jade over Lapis, Lapis over Garnet.
- A single order cannot maximize the first-duel chance across all possible openings. Exhaust every three-of-four permutation and every opening. Check same-seed completed win/loss counterexamples, including one with fixed drafts and only the redraw choice changed.
- Test rejection of invalid game actions and truncated/invalid replay files. Reconstruct every step of saved campaigns. Run interactive desktop and mobile campaigns, checking scoring, reload and replay.
- Baselines are best/worst opening draft by first-duel chance and always keeping the original cast. This checks for tactical variation. It does not establish an optimal tour policy.
