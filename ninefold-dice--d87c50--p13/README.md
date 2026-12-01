# Ninefold Dice

A solo, seeded browser game for tabletop players who like studying an opponent before committing their dice. Four custom six-sided dice form a cycle of favorable matchups. You draft three in order against a visible opener, play three duels at each of three tables, and spend at most two redraw tokens across the nine duels. Win two tables to take the tour.

## Play

Open **index.html** in a current browser, or serve this directory with Python.

```sh
python -m http.server 8100 --bind 127.0.0.1
```

Visit [the local game](http://127.0.0.1:8100/). Click three cards in order, then **Lock lineup & roll**. Select a chosen card again to remove it. Each duel reveals both original casts before you choose **Keep** or **Redraw**. A redraw replaces only your die. The higher face wins, with a coin deciding equal faces. All nine duels are played. Keyboard users can Tab between controls, press Enter or Space to activate buttons, and Escape to close a dialog.

**Rules & odds** has the full matchup chart and the club order. The Courier advances around that order. The Surveyor crosses to the opposite die. The Mimic chooses counters to your previous picks. Each rival uses a die only once per table. In **New tour**, enter a shared seed to reproduce its openers and face draws. The initial tour uses `CLUB-461`.

## Keep a tour

The browser stores the current tour after each committed action and the last finished tour after its conclusion. It restores a revealed cast after reload. Uncommitted draft selections are temporary. **Download scorecard** saves a finished tour as JSON. **Scorecards** accepts an exported file or the last local tour. The Previous and Next buttons step through its 22 states. Each recorded draft shows its three committed dice in order. The final card labels every tied result as won or lost on the coin. **Exit replay** returns to the current tour. Local storage depends on browser permissions and origin. A downloaded scorecard is portable between browsers with this rules version.

## Can a decision actually change the winner?

Three complete scorecards use the same `TOUR-1` seed. Each uses the listed order at all three tables.

| Fixture | Order | Redraw policy | Tables won |
|---|---|---|---:|
| [Loss](evidence/loss.json) | Garnet, Jade, Ochre | Keep all casts | 1 |
| [Redraw win](evidence/redraw-win.json) | Garnet, Jade, Ochre | Spend on a nonleading cast if a redraw can win | 2 |
| [Draft win](evidence/draft-win.json) | Garnet, Ochre, Jade | Keep all casts | 3 |

The examples isolate the effects of draft and redraw. [Full order and policy results](evidence/strategy.json) include all 24 fixed orders under both policies on this seed. No first pick attains the best starting odds against all four openers. This leaves the question of a best adaptive tour strategy open.

## What is a redraw token worth?

Open **Compare tour win chances** below a revealed cast. It estimates your chance of winning the complete tour for each available decision. The comparison assumes the same draft at later tables, optimal redraw decisions after this one, and fair future faces, coins, openers and opponent branches. The calculation receives only the public history, current cast, score and reserve. It averages over the rival orders that still fit the revealed dice.

In two playable positions on `ODDS-0`, the current cast is behind and redrawing gives a 50% chance of winning this duel. Both positions have just one token left.

| Position | Keep · tour win | Redraw · tour win |
|---|---:|---:|
| Table 2, duel 2. Jade 5 against Lapis 7, leading this table 1–0 after losing the first table. | **46.5%** | 40.2% |
| Table 3, duel 1. Garnet 2 against Jade 6, tour tied at one table each. | 42.3% | **54.2%** |

In the first position, keeping concedes the duel and preserves the option to redraw in the table decider or at the last table. In the second, winning the current duel contributes directly to winning the deciding table. The percentages are conditional on the stated model. A different future draft changes the model.

The [strategy runs and exact reproduction actions](evidence/v3/strategy.json) cover 384 simulated tours spanning 64 seeds, three fixed drafts and two redraw policies. A separate Python solver used rational arithmetic and dice-value histograms to check six positions, including a deciding tie, an empty reserve and a clinched tour. [Exact probability fractions](evidence/v3/rational-check.json) · [Desktop spending decision](evidence/v3/desktop-last-token.png) · [Mobile saving decision](evidence/v3/mobile-last-token.png).

## Mechanics and checks

The four original face lists are Garnet 2/2/3/10/10/10, Ochre 1/1/9/9/9/12, Jade 5/5/6/8/8/8, and Lapis 4/4/7/7/7/11. Garnet beats Ochre in 21 of 36 face pairs, Ochre beats Jade in 24, Jade beats Lapis in 21, and Lapis beats Garnet in 21. No ties occur along those four edges. Mirrors can tie. The interface rounds the pairwise count including half credit for ties to one decimal place. Redraw odds condition on the opposing face already showing.

Seed, table, duel and draw purpose address each pseudo-random draw. Keeping or redrawing never shifts an unrelated future face. A rejection threshold removes the index-reduction bias for six equally likely face positions. The seed is public and determines the whole single-player tour. Odds refer to ideal uniform dice and a fair coin. They are distinct from a prediction about a known seed.

- [Design directions and prespecified checks](DESIGN.md)
- [Exact 36-pair histograms](evidence/exact-odds.json) and [engine cycle](evidence/v0.json)
- [48 strategy runs](evidence/strategy.json), [engine test report](evidence/v1-tests.json), [V1 browser runs](evidence/browser.json), [review-fix retest](evidence/v2/browser.json), [current browser runs](evidence/v3/browser.json)
- Desktop [draft](evidence/v3/desktop-draft.png), [decision](evidence/v3/desktop-cast.png), [result](evidence/v3/desktop-result.png). Mobile [draft](evidence/v3/mobile-draft.png), [decision](evidence/v3/mobile-cast.png), [result](evidence/v3/mobile-result.png).
- [Iteration ledger](ROUNDS.md)

From this directory, reproduce the evidence in a temporary output directory.

```sh
mkdir -p /tmp/ninefold-check
node tests/v0.cjs
node tests/check.cjs /tmp/ninefold-check
python tests/odds.py
node tests/strategy.cjs /tmp/ninefold-check/strategy-model.json
python tests/tour_oracle.py /tmp/ninefold-check/strategy-model.json
python tests/browser.py /tmp/ninefold-check
```

The game has zero package or network dependencies. Probability and replay tests use Node 24.22.3 and Python 3.12.14. The browser check uses Python Playwright 1.62.0 and system Chromium 156.0.8078.79 at /usr/bin/chromium. It starts its own loopback-only server, uses pointer, keyboard and emulated touch, checks both tour outcomes, reloads mid-duel, downloads, rejects a malformed scorecard, steps through each committed order in an imported scorecard, and plays to two last-token positions to check the displayed tour odds. Desktop viewport is 1440 × 900, emulated phone 390 × 844. Physical-device behavior was not measured.

## References inspected on 2026-12-01

| Reference and material inspected | Capability pursued | Difference |
|---|---|---|
| [Efron's Dice, Wolfram MathWorld](https://mathworld.wolfram.com/EfronsDice.html), account of the equal-probability four-die cycle and tie handling in another set | An exact, checkable cycle | This quartet has unequal winning margins and resolves ties with a coin |
| [Non-transitive Grime dice, Maths Gear](https://mathsgear.co.uk/products/non-transitive-grime-dice), original designer's product description of the five-color cycle and paired dice | Distinguishable dice whose value depends on the particular rival | Our game drafts three of four dice into one-on-one duels and has no double-die mode |
| [AnyDice introduction](https://anydice.com/docs/introduction/), documentation for outcome tables, probability views and exported precision | Expose exact underlying counts and conditional odds | The game covers one ruleset and its own four dice. AnyDice accepts general user-specified mechanics |

References were read for comparison. The die face lists were found by a seeded search over four disjoint three-value sets and multiplicities. Club artwork is drawn locally with original Canvas geometry. Code, layout, writing, scorecards and screenshots were created for this project. Fonts are local browser fallbacks. No third-party artwork or source code is bundled. These origin notes make no separate license grant for the surrounding repository.
