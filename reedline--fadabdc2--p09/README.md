# Reedline

A playable edition of Fanorona, the Malagasy strategy game of approach and withdrawal. In the first study a single Ivory stone faces five Basalt stones. Move **d3 → e3**. Approaching captures f3 and g3, while withdrawing captures c3. Choose a line, then decide how to bend the relay. The second study rewards a different decision on the same opening step.

![The original Fork study in Reedline](evidence/desktop.png)

## Play

Open **index.html** with its sibling files in a modern browser. For a local server run the command below in this directory and visit <http://127.0.0.1:8000/>. The game runs offline and fetches no external assets.

    python3 -m http.server 8000 --bind 127.0.0.1

Choose an Ivory stone and a marked destination. For a double-sided capture, select **Approach** or **Withdraw**. Continue along a different direction with the same stone or choose **End relay**. Arrow keys move focus among points, and Enter or Space selects. Use **Move ledger** to step through earlier board states and see the captured coordinates. **Back to live board** restores the current game. Restart and board selection replace the current position. A reload starts a new session.

The board selector holds two authored one-turn clear studies and a full 22-versus-22 game against Basalt. The opening follows the 9 × 5 Fanorona-tsivy rules. In this edition, a player without moves loses. Three identical turn-start positions including side to move, or 80 consecutive quiet turns, draw. Studies end when the player clears the board or ends the first relay.

## Save and reopen a game

Use **Save record** in the move ledger to download the entire game to date, including a relay you have started. Use **Open record** to read the JSON file in a later session. The ledger arrows and slider let you review each move. **Return to my game** restores the position you were playing. Imported records are read-only.

Records contain the edition, alternating turns and each move’s origin, destination and capture mode. A completion flag distinguishes stopping a relay from saving one while it is still in progress. On opening a file, Reedline checks each step against the legal moves from the named starting position, rebuilds every captured line and derives the result. An illegal move or malformed file leaves the open board intact. A record can document legally possible play by either side. It carries no player identity or digital signature. [Download and open a 29-step full-game record](evidence/full-game.reedline.json)

## The opponent

The engine enumerates complete turns including every voluntary stopping point. Basalt ranks its turns by material and intersection quality, then compares the opponent’s possible replies to its best 18 candidates. It uses a two-ply search and deterministic tie breaking. It has no endgame database. A tactical fixture has an immediate capture of three that concedes three back. Basalt chooses to capture two and concedes at most one. The game’s one-turn study certificates come from a separate exhaustive Python program. [Algorithm and regression cases](verify.cjs) · [Study solver](oracle.py)

## Reproduce

    python3 -B verify.py

Acceptance uses Node, Python, the Python Playwright package and an installed chromium executable or Playwright Chromium. Tested with Node 24.22.3, Python 3.12.14, Playwright 1.62.0 and Chromium 156.0.8078.79 on Linux. The browser check starts a temporary loopback HTTP server. It solves both studies through the controls, completes a study with the keyboard, tests both capture controls at 360 × 640, plays a full game, downloads and reopens the record, rejects an illegal first move, and checks horizontal overflow and page errors. A verification-only setup can install Playwright with `python3 -m pip install playwright` and `python3 -m playwright install chromium`. Use `python3 -B browser_check.py --capture` to refresh the evidence.

Sample results from this edition:

    The fork · unique one-turn clear · d3–e3A e3–d4W d4–e5W
    Crosscurrent · unique one-turn clear · d3–e3W e3–f4W f4–f5W f5–g5A g5–g4A
    Chromium desktop and touch passed: Basalt wins in 29 individual steps; 21 human clicks.

[Full game and public-control transcript](evidence/browser-run.json) · [Short-phone capture controls](evidence/mobile-choice-360.png) · [Mobile board](evidence/mobile.png) · [Capture choice](evidence/capture-choice.png) · [Full opening](evidence/full-board.png)

## Sources, tools and materials

The printed rulebook supplies the initial setup, capture diagrams and relay restrictions. Schadd and colleagues document tactics on weak and strong intersections and give interrupted capture examples. The GNOME implementation’s manual shows legal highlights and discusses the difficulty of inspecting a computer relay. These sources inform independent code. [nestorgames rulebook](https://nestorgames.com/rulebooks/FANORONA_EN.pdf) · [Best Play in Fanorona Leads to Draw](https://dke.maastrichtuniversity.nl/m.winands/documents/Fanorona.pdf) · [Fanorona for GNOME](https://www.thibault.org/fanorona/docs/)

Codex Designer’s native workflow was read on 2026-12-01 and used to compare four directions, capture both screen sizes and correct a clipped mobile selector. Web search and direct document inspection informed the rules. Python, Node and Playwright ran the checks. The board geometry, grain, stone drawings, tactical compositions, interface and code were created for this project. Rendering uses system fonts. No third-party art, font files, source code or rulebook pages are redistributed. [Original charter and four directions](docs/charter.md) · [Stage evidence](docs/stages.md)

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
