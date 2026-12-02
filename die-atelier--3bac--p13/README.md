# Die Atelier

在五份仪器订单里改造同一枚骰子。每次投两枚结果，选一个交付黄铜或玻璃，也可以熔掉整对结果换垫片。换面会留下来。下一份订单想要黄铜，再下一份却可能缺玻璃。

A complete, local, single-player die-crafting game. Seal three of five instrument commissions to earn the guild charter. A campaign takes at most 44 decisions. The interface and field guide are in English.

![The live casting bench](evidence/desktop.png)

## Play

From this directory, start a static server with Python 3.

```sh
python3 -m http.server 8713 --bind 127.0.0.1
```

Open [the casting bench](http://127.0.0.1:8713/). The browser loads the included ES modules and canvas drawings. There is no build, remote service, external font, package install or runtime network dependency beyond the local server. The default seed is `GILD-24`. **Run ledger → Generate seed → Start this seed** opens another campaign.

1. **Cast.** Each order allows four pairs of independent rolls of your six-sided die. Each socket is equally likely. Use A or B to deliver one face, or melt both rolls for one shim. Excess material is lost.
2. **Seal.** Deliver both material targets before the four pairs run out. A sealed order awards a shim. An unfinished order still scores its delivered units. Materials clear between orders.
3. **Refit.** Start with two shims. Between orders, spend two to replace one socket, or keep the die. Twin faces deliver up to two of one material. A prism delivers one of either. All later rolls use the replacement until you fit another face there.
4. **Plan.** The die rack shows the fraction of single rolls offering each material. A prism can contribute to either count. The order percentage assumes optimal choices for that order. It updates after the pair appears. At the refit bench, the order book compares all remaining commissions with the current and proposed die, assuming no further refits.
5. **Finish.** Three or more seals earn the charter. Workshop points equal delivered units + three per seal + unspent shims. The two measures reward different decisions.

## Save and replay

Each legal decision saves to this browser on this origin. Close the tab and reopen the same address to resume, including a pending pair. The ledger stores the seed, format version and decisions. The engine validates and replays each decision to reconstruct the die, shims and outcome. Review mode steps through a run without spending or overwriting anything.

Use **Run ledger → Transfer run file** to copy a save between browsers. Paste [the complete NORTH-17 run](examples/north-17.json) and choose **Restore pasted run** to see four seals, 34 points and 44 replay steps. The seed alone reproduces orders and socket draws. Your choices determine materials, purchases and score. Starting or restoring a run replaces the current bench. One live run fits in local storage. A denied storage write leaves a visible export reminder.

## Verification

The portable rules check runs offline with Node.js 20 or newer.

```sh
node tests/rules.test.mjs
```

It checks every prefix of the sample campaign, legal and illegal actions, zero/insufficient funds, prism allocation, capped double-face delivery, the 44-decision limit, an all-failure ending, deterministic casts and the five strategy baselines. A second odds implementation enumerates the 1,296 two-pair roll histories for 125 die/target combinations.

```sh
node tests/risk.mjs
node tests/strategies.mjs 256
node tests/strategies.mjs example NORTH-17 adapt
```

On seeds PANEL-0 through PANEL-255, the stock policy earned 91 charters, twin-brass 202, twin-glass 217, prism 168 and an adaptive refit policy 232. These are deterministic strategy probes with a shared allocation heuristic, not human playtesting or a proof of campaign-optimal play. [Policy and results](evidence/strategies.csv) · [Rules output](evidence/rules.txt)

For the optional browser test, install Python 3.10+, Playwright and its Chromium. Use `CHROMIUM_PATH` to select an existing Chromium executable if desired.

```sh
python3 -m pip install playwright==1.62.0
python3 -m playwright install chromium
python3 -B tests/browser.py
```

Pass `--evidence evidence` to regenerate the images. The script starts a temporary local server, operates the UI, closes and reopens the browser profile, checks import failure and playback, and uses a 375 × 812 touch viewport. The captured desktop viewport is 1280 × 860. [Touchscreen](evidence/mobile.png) · [Casting](evidence/casting.png) · [Refit comparison](evidence/refit.png) · [Browser results](evidence/browser.txt)

## Design and limits

The goal is to make the cost of a permanent change visible while the player still has a choice. Two material lines, five commissions and one die keep a run small enough to replay by hand. Eight named instruments supply five different commissions per seed. Each contract independently draws from a tier-specific requirement mix. The forecasts treat future roll slots as unknown uniform draws. They optimize sealing one commission, ignoring future shim value and overall campaign score. Identical seeds reuse the same order and cast schedules even when a prior order ends early.

[Design, references and iteration record](DESIGN.md) covers the four visual directions, the three inspected games, the odds checks, strategy evidence and remaining gaps. The code, materials, names and canvas illustrations are original to this project and released under the [MIT license](LICENSE). Referenced games and their assets belong to their respective creators. No third-party art, fonts or excerpts are bundled.

Project owner: P13 Die Atelier. Authoring used the Codex Designer native workflow, the browser search connector for original references, vanilla browser JavaScript, Canvas 2D, CSS and Node.js. Checks here used Node 24.22.3, Python 3.12, Playwright 1.62.0 and Chromium 156.0.8078.79.
