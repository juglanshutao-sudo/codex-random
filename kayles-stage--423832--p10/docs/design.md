# Footlight oracles and the stage

Kayles Stage is a local game for two people sharing a screen or one person playing the house. Choosing a pair can split one run into two different games. The teaching question is whether a player can learn to see those separate runs without a solver playing their turn for them. The house provides a real adversary and hints disclose the calculation in steps. This is a game-design premise. No user study or demand survey was performed.

## Four design directions

| Direction | Type and palette | Spatial organization, material and interaction | Tradeoff |
|---|---|---|---|
| Theatre footlights | Oversize serif bill, monospaced cue marks, ochre light and red ink on warm paper | Centered physical brass rails on a dark, ribbed stage; each lamp has a permanent socket. A narrow printed sheet holds the moves. | The glow shows what remains and the socket shows the split. Chosen for play. |
| Transit schematic | Condensed station type, violet and signal cyan | A horizontal timetable with colored paths and hollow stops, large blank interchanges; tap a stop or consecutive section. | Reads well as a network but suggests routes can connect across banks. |
| Paper-cut silhouette | Wide slab lettering, cobalt ink and uncoated blue stock | Broad strips stretch across a flat page; punched apertures expose an underlayer. Tap one or two teeth to tear out paper. | Tactile cuts are legible but look like destructive editing and obscure replay. |
| Constellation atlas | Small-cap astronomy captions, deep navy and spectral white | Independent constellations occupy free space; double stars have faint links. Touch a star and the sky chart records its extinction. | Attractive at many scales, but proximity could imply extra legal pairs. |

## Design and engineering decisions

The first screen contains the full opening position. Aligned socket numbers never shift after a move. A selected pair shares two marked bulbs with a dedicated confirmation button to prevent accidental touches. Georgia, sans-serif and monospace each use local fallbacks. Stage light is drawn from CSS gradients and layered HTML with no downloaded media. The dark lamps retain a visible housing and readable socket number. Replay uses multiple cues in one JSON document so every saved move can be independently checked. Six authored acts test odd banks, symmetry, component values, four-way combinations and a longer finale. Every opening has a winning route against optimal opposition.

## References studied

| Reference and scope viewed | Capability pursued | Local result and boundary |
|---|---|---|
| [GamesCrafters’ published Kayles rules](https://gamescrafters.berkeley.edu/games/puzzles/software.php?game=kayles), read conditions and definition of adjacency | Follow normal play and preserve original neighbors | Engine checks permanent coordinates and includes tests across gaps and bank ends. Six composed bank sets extend their variable single starting line. The Gamesman interface was not run. |
| [CP-Algorithms’ Sprague–Grundy theorem and applications](https://cp-algorithms.com/game_theory/sprague-grundy-nim.html#application-of-the-theorem), read the recurrence, XOR combination and split-strip example | Solve and explain independent games exactly | Computes a Kayles-specific single-/double-removal recurrence and checks every transition for small boards. The article’s crosses-crosses example has different rules. No code copied and no unbounded periodicity claimed. |
| [Simon Tatham’s Portable Puzzle Collection, common features](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/common.html), read Save/Load, Undo, Solve, descriptive game IDs | Preserve move history and make earlier turns independently reproducible | Validated JSON, timeline inspection and a deliberate fork cover rehearsal. There is one linear active line. No arbitrary parameter generation, redo tree, or benchmark against a running copy of that collection. |

The project uses original code, UI, act arrangements, and names. The mathematical rules are established. The style and teaching apparatus are the design contribution. Runtime requires only a modern browser. Python Playwright and Chromium are developer verification tools.
