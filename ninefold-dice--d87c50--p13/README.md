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

The browser stores the current tour after each committed action and the last finished tour after its conclusion. It restores a revealed cast after reload. Uncommitted draft selections are temporary. **Download scorecard** saves a finished tour as JSON. **Scorecards** accepts an exported file or the last local tour. The Previous and Next buttons step through its 22 states, including every decision and resolved duel. **Exit replay** returns to the current tour. Local storage depends on browser permissions and origin. A downloaded scorecard is portable between browsers with this rules version.

## Can a decision actually change the winner?

Three complete scorecards use the same `TOUR-1` seed. Each uses the listed order at all three tables.

| Fixture | Order | Redraw policy | Tables won |
|---|---|---|---:|
| [Loss](evidence/loss.json) | Garnet, Jade, Ochre | Keep all casts | 1 |
| [Redraw win](evidence/redraw-win.json) | Garnet, Jade, Ochre | Spend on a nonleading cast if a redraw can win | 2 |
| [Draft win](evidence/draft-win.json) | Garnet, Ochre, Jade | Keep all casts | 3 |

The examples isolate the effects of draft and redraw. [Full order and policy results](evidence/strategy.json) include all 24 fixed orders under both policies on this seed. No first pick attains the best starting odds against all four openers. This leaves the question of a best adaptive tour strategy open.

## Mechanics and checks

The four original face lists are Garnet 2/2/3/10/10/10, Ochre 1/1/9/9/9/12, Jade 5/5/6/8/8/8, and Lapis 4/4/7/7/7/11. Garnet beats Ochre in 21 of 36 face pairs, Ochre beats Jade in 24, Jade beats Lapis in 21, and Lapis beats Garnet in 21. No ties occur along those four edges. Mirrors can tie. The interface rounds the pairwise count including half credit for ties to one decimal place. Redraw odds condition on the opposing face already showing.

Seed, table, duel and draw purpose address each pseudo-random draw. Keeping or redrawing never shifts an unrelated future face. A rejection threshold removes the index-reduction bias for six equally likely face positions. The seed is public and determines the whole single-player tour. Odds refer to ideal uniform dice and a fair coin. They are distinct from a prediction about a known seed.

- [Design directions and prespecified checks](DESIGN.md)
- [Exact 36-pair histograms](evidence/exact-odds.json) and [engine cycle](evidence/v0.json)
- [48 strategy runs](evidence/strategy.json), [engine test report](evidence/v1-tests.json), [actual browser runs](evidence/browser.json)
- Desktop [draft](evidence/desktop-draft.png), [decision](evidence/desktop-cast.png), [result](evidence/desktop-result.png). Mobile [draft](evidence/mobile-draft.png), [decision](evidence/mobile-cast.png), [result](evidence/mobile-result.png).
- [Iteration ledger](ROUNDS.md)

From this directory, reproduce the evidence in a temporary output directory.

```sh
mkdir -p /tmp/ninefold-check
node tests/v0.cjs
node tests/check.cjs /tmp/ninefold-check
python tests/odds.py
python tests/browser.py /tmp/ninefold-check
```

The game has zero package or network dependencies. Probability and replay tests use Node 24.22.3 and Python 3.12.14. The browser check uses Python Playwright 1.62.0 and system Chromium 156.0.8078.79 at /usr/bin/chromium. It starts its own loopback-only server, uses pointer, keyboard and emulated touch, checks both tour outcomes, reloads mid-duel, downloads, rejects a malformed scorecard, and steps through an imported scorecard. Desktop viewport is 1440 × 900, emulated phone 390 × 844. Physical-device behavior was not measured.

## References inspected on 2026-12-01

| Reference and material inspected | Capability pursued | Difference |
|---|---|---|
| [Efron's Dice, Wolfram MathWorld](https://mathworld.wolfram.com/EfronsDice.html), account of the equal-probability four-die cycle and tie handling in another set | An exact, checkable cycle | This quartet has unequal winning margins and resolves ties with a coin |
| [Non-transitive Grime dice, Maths Gear](https://mathsgear.co.uk/products/non-transitive-grime-dice), original designer's product description of the five-color cycle and paired dice | Distinguishable dice whose value depends on the particular rival | Our game drafts three of four dice into one-on-one duels and has no double-die mode |
| [AnyDice introduction](https://anydice.com/docs/introduction/), documentation for outcome tables, probability views and exported precision | Expose exact underlying counts and conditional odds | The game covers one ruleset and its own four dice. AnyDice accepts general user-specified mechanics |

References were read for comparison. The die face lists were found by a seeded search over four disjoint three-value sets and multiplicities. Club artwork is drawn locally with original Canvas geometry. Code, layout, writing, scorecards and screenshots were created for this project. Fonts are local browser fallbacks. No third-party artwork or source code is bundled. These origin notes make no separate license grant for the surrounding repository.
