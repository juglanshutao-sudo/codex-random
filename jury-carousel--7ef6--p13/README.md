# 旋席剧场 · Jury Carousel

Five theatre jurors decide which productions reach the stage. You arrange the seats. Guide all three ballots to the season's printed mandate while spending at most one adjacent exchange per act. Opening Night gives you one exchange for the entire programme. Second Company gives you two and Curtain Call gives you three.

![Opening Night with all five jurors, their forecast and the three-act programme](evidence/desktop.png)

## Play

From this directory, run the following command, then open http://127.0.0.1:8000/ in a modern browser. All production files and illustrations load locally.

```sh
python -m http.server 8000 --bind 127.0.0.1
```

1. Read the three mandates in **Programme notes**. Three or more yes votes stage a play. Two or fewer shelve it.
2. Select a portrait to see which way that juror looks, whom they trust, and what makes up their vote. **All five reasons** opens the full ballot.
3. Rehearse an exchange with one of the selected juror's two original neighbours. Try another pair or use **Undo preview**. The ring and forecast update before you spend anything.
4. **Reveal ballot** seals the displayed arrangement and charges one exchange if the seats changed. Open the next act. Past ballots remain available in Programme notes.
5. Read the closing notice. Play another programme, inspect the fifteen votes, or reopen this one in **Replay desk**.

Tab moves between controls. Enter or Space activates the focused button. Escape closes a dialog. Portraits have named buttons and written vote labels. Reduced-motion preference removes the portrait hover transition. The mobile layout groups the ring, five named votes, exchange controls and reveal button within the opening 390 × 844 viewport.

## How the jury decides

Each vote uses the same pre-ballot snapshot. A juror sees the named neighbour in their own fixed clockwise or counterclockwise direction. A trusted neighbour adds 2 and another neighbour subtracts 1. Genre taste contributes −1, 0 or +1. The juror's own previous yes adds 1 and a previous no subtracts 1. Opening memory is 0. A strictly positive total is a yes, including a total of +1. A zero is a no. Once all five decide, every juror retains their new opinion. Only a sealed ballot changes the budget, memory or permanent seating.

In Second Company, load `JC1.2.001` and `JC1.2.010` in turn. Both leave seats in the same order for *The Last Witness*. Spending the exchange in Act III produces two yes votes. Spending that same exchange in Act II produces four. The intervening votes explain the difference in the ballot archive.

### Replay examples (contain solutions)

| Programme | Mandate in act order | Minimum exchanges | Winning code |
|---|---|---:|---|
| Opening Night | Shelve, stage, stage | 1 | `JC1.1.050` |
| Second Company | Stage, stage, shelve | 2 | `JC1.2.101` |
| Curtain Call | Shelve, stage, shelve | 3 | `JC1.3.222` |

The code grammar is `JC1.<programme>.<moves>`. The final field is a dash for an untouched programme or up to three digits. Digit 0 holds the ring. Digits 1–5 swap that clockwise seat with its clockwise neighbour, including the wraparound from seat 5 to 1. Every sealed ballot updates the URL fragment. Reloading or opening a code reconstructs the last reveal, including all earlier receipts. Switching between programmes in the same page keeps the selected juror, draft exchange and act. Refreshing discards unsealed rehearsals. Copy the code to another copy of the game or use **Copy link** when both players can reach the same server. Invalid or over-budget codes display an error.

## Verification and stage evidence

The play surface needs a static server and a browser. The complete verification additionally uses Python 3, Node, the Python Playwright package, and Chromium. The recorded run used Python 3.12.14, Node 24.22.3 and Chromium 156 on Linux. If needed, install Playwright with `python -m pip install playwright` and run `python -m playwright install chromium`. An installed system Chromium is used when present. Override its path with `CHROMIUM`.

```sh
python verify.py
```

| Stage | Goal and change | Observed outcome | Open question |
|---|---|---|---|
| V0 | Enumerate six choices in each of three acts, initially allowing up to three exchanges. Look for both losing lines and affordable winning mandates of increasing difficulty. | 648 full histories across three starting arrangements. All three chosen mandates require exactly the budgets printed above. The same final seating can yield distinct opinions. [Probe](tools/probe.py) · [Raw results](evidence/v0.json) | Enumeration cannot measure whether a person understands the carry. |
| V1 | Implement simultaneous ballots, directed seating, preview/undo, limited exchanges, outcomes and exact replay. Add independent checks against the V0 rule implementation. | 774 forecast/commit comparisons and five independent votes checked at each prefix. Six browser playthroughs reproduced the winning codes, checked all five displayed reasons before and after every reveal, and exercised budget errors, undo, reload, alternate endings and the archive. [Engine results](evidence/v1-engine.json) · [Browser results](evidence/v1-browser.json) | Human first-play comprehension and physical assistive devices have not been tested. |

Recreate raw evidence with the commands below. The V0 survey enumerates all 216 possible full histories per programme before applying the advertised exchange budget. Its path totals include lines that exceed the budget. The engine comparison deliberately raises each survey budget to three to exercise the same space. The three winning codes and browser playthroughs obey the actual budgets.

```sh
python tools/probe.py
python tools/probe.py --ballots | node tools/engine-test.mjs
python tools/playthrough.py --capture
```

The visual pass compared four directions, then used an illustrated playbill. The first desktop capture showed the vote forecast and exchange controls running together. The narrow masthead split the title across lines. The revised ticket separates those controls with a rule, gives the title its own line on phones and displays the active mandate on the ring. The revised captures were inspected at 1360 × 960 and 390 × 844. The phone opening image is full page. [Design notebook](evidence/design.md) · [Desktop exchange](evidence/desktop-exchange.png) · [Phone opening](evidence/mobile.png) · [Phone exchange](evidence/mobile-exchange.png)

## V2 and V3 review follow-up · 2026-12-02

**V2.** The independent visual and functional reviews measured the first mobile reveal button at y=1008 px on a 390 × 844 viewport. Juror labels were hard to read, the tally chips were anonymous and switching programmes lost a draft. The mobile masthead, jury circle and ballot now use less vertical space. Every forecast chip pairs a name with the written vote, portrait vote labels are 11 px, and the inspector still exposes all three numerical contributions. Returning through the programme selector restores the unsealed rehearsal during the current page session. The browser checks the whole reveal button fits in the initial viewport and switches programmes with a draft open. [V2 phone viewport](evidence/v2-phone.png)

**V3.** Open **Read ahead** beside the holding or preview message. Select an adjacent pair to compare that proposal against a hold. The table shows this ballot and the next act if both branches hold their resulting seats in that next act. The juror notes show whose neighbour or memory would change and the resulting vote in each branch. A separate count enumerates *every legal continuation* within the real remaining budget, including future exchanges. The count distinguishes move histories, even when two histories reach the same seating. It measures how many endings meet the full mandate, including sealed acts. In the final act the comparison contains a single row.

For an example, open Opening Night at the beginning. Holding leaves one winning continuation among eleven legal endings. Rehearsing Etta ↔ Ada spends the one exchange and stages the first production, violating its mandate. Choose **Use this preview** to bring the pair back to the live ballot, or close to keep your draft. Only **Reveal ballot** spends the exchange. [Desktop comparison](evidence/desktop-read-ahead.png) · [Phone comparison](evidence/phone-read-ahead.png) · [Final phone viewport](evidence/v3-phone.png)

The V3 verification compares all 424 legal non-empty move prefixes against an independent Python vote oracle. It compares winning and total continuation counts and checks that the input state stays unchanged. Real desktop and phone interactions switch counterfactuals, dismiss and adopt them, inspect the last-act comparison and finish each of the three campaigns. The tests cover the shipped English interface on Chromium. New-player strategy discovery and physical assistive technology remain unmeasured. [Branch results](evidence/v3-branches.json)

## Comparators and provenance

The following project READMEs and license files were inspected on 2026-12-01. They document the comparison. The game has no runtime dependency on any of them.

- **boardgame.io** describes move functions, game phases and logs with time travel. This game has a fixed solo campaign, a compact move code and an exhaustive bounded proof for the authored mandates. boardgame.io serves broader multiplayer games. MIT license. [Source](https://github.com/boardgameio/boardgame.io/blob/HEAD/README.md)
- **PuzzleScript** describes an HTML5 puzzle game engine with authoring documentation. Here the designer authors a directed trust graph, cross-act memory, genre order and target ballots. The player manipulates a small fixed ring. A general-purpose puzzle authoring editor is outside this game's scope. MIT license. [Source](https://github.com/increpare/PuzzleScript/blob/HEAD/README.md)
- **VotingWorks VxSuite** lists separate ballot marking, central scanning and election management applications. That distinction informed separating the five juror receipts from the production tally. VxSuite supports paper election infrastructure. This game operates on fictional scripted characters. GPL-3.0-only. [Source](https://github.com/votingworks/vxsuite/blob/HEAD/README.md)

The five jurors, nine production titles, preference tables, scenarios, code and printed playbill graphics are original work for this project. Cameos and masks are drawn from original procedural paths with Pillow. The checked-in PNGs allow offline play and require no Python imaging package. To regenerate them, run `python tools/illustrate.py` with Pillow installed. The interface uses local system fonts. The evidence images are real captures of this implementation.
