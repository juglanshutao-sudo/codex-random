# Cairn Pass

A Kalah board for a terminal. Challenge the computer, share the keyboard with
another player, or rewind a saved game to examine the capture that changed it.
The board and its spoken-order view both work offline with Python 3.10+ and
the standard library. From this directory, run:

```sh
python3 play.py
```

You play South. Type `3` for an opening that reaches your store and earns
another move. The number of seeds in each pit appears on the board. The
numbers labeled **Pit** are the moves you can enter. Read North from right
to left and South from left to right: pit 6 is always next to its own store.

| Start a session | Command |
| --- | --- |
| Two people at one keyboard | `python3 play.py --seat both` |
| Short, three-seed opening | `python3 play.py --start short` |
| Six-seed opening against Expert | `python3 play.py --start deep --level expert` |
| Human plays North, opening move goes to South | `python3 play.py --seat north` |
| North opens a two-player game | `python3 play.py --seat both --first north` |
| Counts in spoken order for a screen reader or narrow terminal | `python3 play.py --linear` |

### Rules

Pick a nonempty pit on your side. Sow toward your store, dropping one seed
per hole. Continue down the other side, skipping the opponent's store on
every lap. Landing in your store earns another sow. When your last seed
lands in a previously empty pit on your side and the opposite pit holds
seeds, take both the opposite seeds and the landing seed into your store.
As soon as either bank empties, sweep the remaining seeds into the store
on their own side. The higher score wins. Equal scores draw. The terminal
sweep takes priority over a bonus move.

### Study a position

Type `preview 2` to inspect where pit 2 lands and what it captures. `hint`
searches before suggesting a move. Scout, Guide and Expert search 2, 5 and
8 individual sows, respectively. A bonus sow keeps the same maximizing or
minimizing player. Alpha-beta search orders bonus and capture moves early
and caches positions with exact values or window bounds. The evaluation
uses stores, bank counts and available store landings. Opening choices are
depth-limited estimates.

`undo` rolls back your last decision and all subsequent computer replies.
`redo` restores them. In a shared-keyboard game, each step is one sow.
After rewinding, entering a fresh move replaces the future line. `history`
shows the moves up to your current position. `help` lists all commands.

```text
South > save my game.json
```

```sh
python3 play.py --load "my game.json"
python3 play.py --replay evidence/match.json --at 7
python3 play.py --replay evidence/match.json
```

`save FILE` creates a new file. To update a saved match, type
`resave FILE`. Resave first validates that the destination is a Cairn Pass
replay.

Saving includes the start, seats, difficulty, move list and current cursor.
Loading validates every move from the start, including any redo line. Full
replay shows all recorded moves, even if the saved cursor was rewound.

### Solve the endgame

Type `study` during a game with eight or fewer seeds still in the pits. The
analyst examines every possible continuation through the final sweep,
including bonus turns. It lists each legal move's final score under optimal
play and gives one line you can play out. A star marks every equally best
move. Scores include seeds already in the stores. The regular search hint
remains available earlier in the game.

```sh
python3 play.py --endgame evidence/endgame.json
python3 play.py --load evidence/endgame.json
```

In this saved position from a three-seed opening, North trails 13–15 with
eight seeds in play. North 5 forces a 20–16 win, North 3 wins 19–17, and
North 6 gives South a 20–16 win. Compare the [exact lines](evidence/endgame.txt)
or read the [operated session](evidence/endgame-terminal.txt). From the prompt,
try `study`, `5`, then `undo` to return to North's decision.
`--endgame FILE` uses the saved cursor; `--at N` selects another move count.

### A recorded game

Expert South faced Guide North from a four-seed opening. South won 35–13
in 22 sows. At move 21 North took eight seeds. South then captured two,
emptied North's bank and swept South's 13 remaining seeds. Read the
[annotated replay](evidence/match.txt) or inspect it one position at a time
with the commands above. The [80-column session](evidence/wide-terminal.txt)
and [40-column linear session](evidence/linear-terminal.txt) are transcripts
of operating the real console.

### Verification and sources

```sh
python3 -B -m unittest -v
python3 -B evidence/v0_ring.py
python3 -B evidence/record.py
```

The last command recreates the three recordings and the complete replay using a
POSIX pseudo-terminal. Playing the game and running the unit tests require
only standard Python. Tests compare every move in 240 seeded full games
against a second sowing calculation. A separate exhaustive solver checks
final scores and every step in each printed endgame line for all 2,802
nonterminal layouts and sides with two to four live seeds, plus 48 sampled
five-to-eight-seed positions. See the [development record](STAGES.md)
and [test transcript](evidence/v3-tests.txt).

* GoProgs gives two worked examples: the four-seed opening from South 3 and
  a five-seed capture using a single stone from South 1. Both are concrete
  test fixtures. Its documented saves stay in the browser. Cairn Pass
  stores a portable move list and replay cursor. [GoProgs rule guide](https://games.goprogs.com/guides/mancala-kalah-rules/)
* Board Game Arena provides a network opponent pool and a public played-game
  count. Its rules include a majority stopping condition and optional pie
  rule. Cairn Pass plays through to a bank sweep and offers local seats or
  an offline opponent. [Board Game Arena rules and activity](https://en.boardgamearena.com/gamepanel?game=kalah)
* The published research compares heuristic choices with minimax and
  describes a full empty-bank ending with nonempty-opposite capture in
  section 3.1. Cairn Pass adopts that ending and tests its alpha-beta
  decisions against exhaustive same-depth minimax. The article's human
  tournament results belong to that study. [Kalah strategy and research, Informatics 7(3), 34](https://www.mdpi.com/2227-9709/7/3/34)

[MIT license](LICENSE).
