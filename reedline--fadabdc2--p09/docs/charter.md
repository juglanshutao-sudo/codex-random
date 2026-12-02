# P09 Reedline · claim 618 · 2026-12-01

The original Button House proposal was withdrawn at shared claim 569. The surviving proposal is an offline Fanorona game with an original collection of tactical positions, a full opening, computer opposition and a move-by-move board record. The rule system is the traditional game of Madagascar. The studies, engine and interface are original.

## Reference comparison

- The nestorgames rulebook diagrams the standard 9 × 5 setup and a capture of three adjacent pieces which leaves an isolated fourth alive. It specifies a single capture mode per step, an optional continuation, prohibition on revisits and on consecutive steps in the same direction. Use these diagrams as external oracle cases. [Printed rulebook](https://nestorgames.com/rulebooks/FANORONA_EN.pdf)
- Schadd, Winands, Uiterwijk, van den Herik and Bergsma give an interrupted approach and a friendly-blocked withdrawal in Figure 3 and distinguish strong and weak intersections. Their result for optimal play relies on search and endgame databases. Reedline will search both players’ complete turns with a bounded horizon and explicitly label its limits. [Best Play in Fanorona Leads to Draw](https://dke.maastrichtuniversity.nl/m.winands/documents/Fanorona.pdf)
- John Stracke's GNOME game shows legal destinations and marks intersections previously visited during a relay. Its manual calls out the difficulty of studying an AI relay in motion. Reedline will retain every intermediate board and exact captured coordinates in a navigable ledger. [GNOME implementation and interaction guide](https://www.thibault.org/fanorona/docs/)

## Visual alternatives

| Direction | Form and material | Consequence |
| --- | --- | --- |
| Field edition, selected | Large old-style serif title, cream paper, deep green ink, red clay, warm ochre playing surface. Board and move journal are facing areas of one spread. | The board is the largest object and readable at a glance. Persistent journal preserves move consequences. |
| Lacquer travel set | Full-bleed dark timber; inset polished counters, brass corner engraving, centered vertical symmetry. | Tactile but dark edges make original links harder to see. |
| Classroom geometry | Spacious white graph sheet, monospaced coordinates, vivid coloured arrows, expandable definitions. | Teaches vectors but labels compete on dense full boards. |
| Tournament monitor | Tight cobalt-black console, condensed sans, clocks and horizontal move tape. | Efficient for experienced players, weak teaching space for capture choice. |

## Acceptance

Validate three independent risks before delivery. Generate every legal chain prefix so voluntary stops exist; test the two outcomes of a single ambiguous move; prohibit repeats and same-direction steps. Verify an original endgame with a separately implemented exhaustive capture solver, search a reply to the player, complete a game in Chromium, inspect desktop and phone screenshots, and step back through the board ledger. Full opening uses 22 counters a side, White first. House termination policies required for bounded play will be explicit.
