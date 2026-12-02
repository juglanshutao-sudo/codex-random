# Seed Home

一款可离线游玩的单人播种棋。抓起一坑种子，逐格撒下。最后一粒落进已有种子的坑，会触发连续播种；落进家仓，才轮到你重新选择。九个残局包含一次性逆向播种、双解局，以及需要举证的无解局。

![A clockwise game after its first sow](evidence/v3-desktop.png)

## Play

Run this command from the project directory with Python 3, then open [the local game](http://127.0.0.1:8011/).

```sh
python -m http.server 8011 --bind 127.0.0.1
```

The browser loads plain HTML, CSS and JavaScript from this directory. There is no build step, remote font, account or network service. All nine plots are open. A campaign entry gets a completion mark after a harvest or a correct diagnosis.

1. Click or tap a filled pit. Letter keys A–E also choose the corresponding pit. Every seed travels to the next space along the arrows. Passing Home deposits a seed there. Continue around the loop with the rest of the handful.
2. If the final seed lands in a previously occupied pit, lift the entire pit immediately and continue. If it lands in Home, choose another filled pit. If the final seed lands in a previously empty pit, that attempt ends. A harvest banks every seed.
3. Choose **Undo** (or **Z**) and try a different pit. **Move log** keeps every branch, including previous harvests. Select a row to return to it. **Replay this sow** lists the lifts and every drop, with an animation option when motion is enabled. **Compare choices** reveals the number of harvests and the shortest winning continuation for each legal sow.
4. In a **Diagnosis** plot, harvest the board or declare its **opening** impossible. A correct declaration provides a downloadable closed-set proof. In the last three plots, **Reverse next sow** arms one counterclockwise move, including its forced relays. Click it again to cancel before picking a pit. Direction resets to clockwise after that move.

The count below each pit is exact. For large piles the board draws six seeds and a plus sign. A double ring marks the final landing. **Finish sow** skips to the outcome. A system preference for reduced motion skips the animation and keeps the complete static trace available.

## Start at a strategic decision

Use **Import journal**, choose [the demonstration journal](evidence/demo-journal.json), and confirm. The final plot opens at turn five, with six of twelve seeds home and one reverse token left. Compare the legal choices in the move log, or finish the game unaided. The first plot in the same journal contains a completed harvest and a failed sibling. Journals save automatically in this browser's local storage. **Export journal** makes a portable copy, and importing validates each move before replacing the current journal.

![The fifth turn in Last light with a reverse sow armed](evidence/v3-turn-token.png)

## Verify the puzzles

The following commands need Node.js 18 or later and no packages. Run them from this directory.

```sh
node tests/probe.js
node tests/campaign.js
node proof.js list
node proof.js check evidence/closed-field.json
node proof.js check evidence/winter-solution.json
```

Generate a shortest solution or impossibility proof for any plot by passing its ID from the list. The output is deterministic.

```sh
node proof.js make wind > wind-proof.json
node proof.js check wind-proof.json
node demo.js > seed-home-demo.json
```

A decision state contains all pit counts, Home and the remaining reverse token. The solver memoizes each state and tries every legal choice. A successful, nonfinal choice banks at least one seed; this orders the decision graph by Home count. Within a single move, the cursor advances one space per drop in a fixed direction. Each complete circuit necessarily deposits in Home. Since banked seeds cannot leave, a legal infinite relay is impossible. The engine also checks repeated board-and-cursor states at relay boundaries.

A winning certificate is an action sequence. The checker replays every action. An impossible certificate contains an invariant set of positions including the start. The checker rejects a winning position, winning edge or continuation outside the set, and checks every legal choice from each listed position. Certificate checking does not rerun the search. It shares the move rules with the solver; the campaign test additionally checks those rules with an independent one-grain-at-a-time implementation.

The six original plots and three turn-token plots have eight harvestable starts and one closed start. All three turn-token starts become impossible when their token is removed. Their unique harvests spend it on turns 1, 2 and 5. The campaign test checked 496 outgoing transitions, both sowing directions, conservation during every visible frame, rejected altered certificates and round-tripped branched journals. [Campaign evidence](evidence/v3-campaign.json)

## Browser checks and review

Install Playwright's Python package and supply a Chromium executable to rerun the browser journey. The test starts a temporary loopback server. Its default Chromium path is /usr/bin/chromium.

```sh
python -m pip install playwright
CHROMIUM_PATH=/usr/bin/chromium python tests/browser.py
```

The journey checks normal and reduced motion, 320/390 px compact layouts, touch input, a won game and a failed branch, a downloadable proof, comparative strategy, a reverse-token harvest, export/reopen in a fresh browser context, and rejection of an invalid import. Physical mobile hardware and browsers outside Chromium were not tested. [Browser run](evidence/v3-browser.txt) · [Compact landing](evidence/v3-stranded-mobile.png)

The four visual directions, actual reference reading and study boundaries are recorded in the [design notes](DESIGN.md). The classical opener and relay rules come from Tchuka Ruma. The turn-token campaign, proofs, original board art and branching replay are implemented here. [Independent screenshot review](../_lab/batches/20261201-423832b170/reviews/P11-blind.md) · [Independent functional review](../_lab/batches/20261201-423832b170/reviews/P11-functional.md)
