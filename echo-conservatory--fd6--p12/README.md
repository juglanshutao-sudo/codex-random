# Echo Conservatory

A turn-based terminal puzzle in seven chambers. Ring a bell and a moth takes a step toward it while a newt takes a step away. A quieter echo follows if you wait. Bring both creatures to their habitats on the same beat and the room flowers.

![A terminal forecast shows a newt trying to enter the moth’s tile in The Narrows.](evidence/field-forecast.png)

## Play

Python 3.10 or newer. The game, solver and tests use the standard library.

```sh
python3 game.py
```

At the first prompt, type `look 1` to predict both movements, then `pulse 1` to commit. Type `next` after the room flowers. Uppercase `M` and `N` are the creatures. Lowercase `m` and `n` mark their habitats. Rocks are `#`. Numbers are bells. The lines below the board give the exact positions of creatures, habitats and bells even where their symbols overlap.

| Command | Effect |
|---|---|
| `pulse 2` or `2` | Spend one strike and one beat. Ring bell 2. |
| `wait` | Spend one beat. The last strike sounds once more with reach reduced by one. A second wait is silent. |
| `look 2` or `look wait` | Show each creature’s intended step, distance, and any collision. Free. |
| `hint` / `solve` | Reveal the first move or the whole shortest remaining solution. Free. |
| `undo` / `restart` | Recover the previous state, including its echo and budget, or return to this room's entrance. |
| `save "my garden.json"` / `load "my garden.json"` | Write or reopen the journey, including completed rooms and undoable moves in the current room. Saving again replaces the named file. |
| `map` / `help` / `journal` | Display the field map, rules or recorded inputs. |
| `next` / `quit` | Advance from a restored room or exit. Saving is explicit. |

Sound follows the shortest walkable path. A creature outside the source’s reach holds still. Inside it, the moth tries the nearest neighboring tile and the newt the farthest from the source. Each needs a strict improvement to move. Equal choices go north, east, south, west. They sense the same board. If both claim one tile or try to swap, both hold and the beat is spent. Following into a vacated tile works. Creatures on their habitats can still leave.

A room falls quiet once its beats are spent or all strikes and echoes run out. Undo and restart work after either outcome. Starting at a later room creates a shorter journey. For a scrollable transcript in a terminal, add `--plain`. Set `NO_COLOR=1` for monochrome interactive play.

## Replay and verify

```sh
python3 game.py --help
python3 game.py --room narrows
python3 game.py --room gallery --solve
python3 game.py --replay evidence/restoration.json
python3 game.py --load "my garden.json"
python3 -m unittest -v
python3 tools/audit.py
python3 tools/probe.py
```

The [campaign journal](evidence/restoration.json) replays all seven rooms from a fresh process in 41 beats. Its [turn log](evidence/restoration.txt) includes both positions, the stored echo, both budgets and terminal outcomes. The [audit](evidence/reachability.csv) covers all reachable states, including losses. Spoilers are confined to the journal, trace, and solver output. Room layouts and dialogue are in [rooms.json](rooms.json).

## Campaign

| Chamber | What the room asks the player to notice |
|---|---|
| First Light | One pulse can place both species at once. |
| Silt Stair | A free echo can carry the moth around a corner while dislodging the newt. |
| Compass Fern | Equal-distance branches follow the compass convention. |
| The Narrows | A stationary creature can block the other’s move. Preview bell 2 at the entrance. |
| Rain Gallery | Shelter can hold one species while the other traverses a longer route. |
| Bellmouth | The short central bell isolates a response. |
| Last Canopy | Five bells cover different parts of the floor. Reserve enough strikes to carry the moth home. |

[Design charter](DESIGN.md) · [Development and visual studies](NOTES.md) · [Screenshot actions and hashes](evidence/capture.json) · [Narrow monochrome session](evidence/pocket-echo.png) · [Campaign ending](evidence/canopy-restored.png)

Original maps, prose and code under the [MIT license](LICENSE). Art consists of ASCII characters rendered in the player’s terminal. The screenshots show Xfce Terminal with DejaVu Sans Mono. No fonts or runtime artwork ship with the game.

Type `survey` for a comparison of the legal next moves. It tries each action on a copy of the position, applies the simultaneous movement and collision rule, and searches the remaining beat/strike budget. The report gives the shortest total beats including the proposed move, or explains that restoration is unreachable. It leaves the journal untouched and omits the solution tape. Type `map` to return to play. [Silt Stair example](evidence/choice-survey.txt)
