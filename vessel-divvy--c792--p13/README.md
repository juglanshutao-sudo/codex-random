# Vessel Divvy

Allocate indivisible goods among people who value them differently. Each person reports an additive score for each item. Vessel Divvy returns their bundles, the sequence of gifts and exchanges, and a checkable reason for every ordered pair's envy-freeness up to one good (EF1). The five-person expedition is a synthetic classroom exercise.

## Run the exercise

Use Python 3.10 or newer. The program uses the standard library and runs offline. From this directory:

```sh
python3 divvy.py allocate examples/expedition.json -o my-certificate.json
python3 divvy.py verify examples/expedition.json my-certificate.json
python3 divvy.py replay examples/expedition.json my-certificate.json --step 13
python3 -m unittest discover -s tests -v
```

The verifier prints `Verified 12 goods, 15 steps and 20 ordered EF1 comparisons.` The three rotations include a four-way exchange of two-item bundles. Bao ends up with Lead line, Chronometer and Anemometer, worth 17 to Bao. Bao values Ada's three items at 20. Hypothetically removing Chart, worth 9 to Bao, leaves 11. The allocation itself keeps the Chart with Ada. Read the [complete generated certificate](examples/expedition.cert.json) or try the [three-way ring](examples/ring.json) by hand.

### Trace a whole-bundle exchange

At step 13 Bao receives Dee’s Lead line and Chronometer in exchange for the Logbook and Telescope that pass to Eli. From Bao's own values the change is 15 to 16. The other three traders' utilities rise from 10 to 14, 10 to 12 and 6 to 10. Each comparison uses one person's own score scale.

Omit `--step 13` for the [complete narrated replay](examples/expedition.replay.txt), including every gift, each changed holding, final bundles and the arithmetic for all 20 ordered witnesses. Replay verifies the entire certificate before printing even one selected step. A step outside the trace exits 2. A falsified trace or witness exits 1.

## Enter another instance

```json
{"agents":["Mira","Lev"],"goods":["Clock","Map"],"values":[[4,2],["3/2",0.25]]}
```

Rows match the listed agents, columns the listed goods. Give each agent and good a unique, nonblank printable name within its list. Supply at least one agent. An empty goods list has an empty row for every agent. Values can be nonnegative integers, decimals or quoted fractions such as `"3/2"`. Arithmetic is exact. Numeric tokens have a 300-character application limit and decimal exponents must be within ±300 after decimal placement. Duplicate JSON keys and unexpected fields are errors.

`allocate INSTANCE` prints JSON. Add `-o FILE` for an atomic file replacement. Use `-` for stdin or stdout. `verify INSTANCE CERTIFICATE` exits 0 for success, 1 for an invalid certificate and 2 for a malformed instance, usage or file error.

## Read the trace

1. Draw an edge from a person to anyone whose current bundle that person strictly prefers to their own. Before each gift the graph is acyclic. The recorded sources have no incoming edges. Give the next good in input order to the first source in agent order.
2. After the gift, rotate any cycle before proceeding. Each listed agent receives the whole old bundle of their successor, with the last receiving the first agent's old bundle. Rebuild the graph after each rotation, including after the last good.
3. For reproducibility, start a cycle at the earliest input agent belonging to a cycle. Select the shortest cycle through that agent, breaking ties lexicographically by the input agent indices. The producer uses breadth-first search.
4. Inspect the final `ef1` rows. Each uses the observer's values for both bundles. A null `remove` means the observer already weakly prefers their own bundle. Otherwise the certificate removes the observer's most valuable item in the other bundle, breaking ties in good input order. The resulting `after` must be at most `own`.

Assigning a good to someone who was unenvied preserves EF1 because the new good itself can be removed in every new comparison against that person. A rotation strictly improves each participant's own bundle and permutes the set of bundles everyone sees. All prior one-good comparisons therefore remain available. Between gifts each rotation improves at least one agent and makes nobody worse off, so a fixed finite set of bundles cannot rotate forever. Induction gives EF1 for the final complete allocation. This guarantee permits residual envy and unequal bundle sizes. The model assumes additive goods, without chores, capacities or complementarities.

## What verification covers

The certificate binds the ordered names and reduced rational scores with SHA-256. The verifier starts from an empty good-to-owner map, recomputes utilities directly, obtains the canonical cycle by reverse distances, and replays every event. It checks completeness, final acyclicity, all bundles and every numerical witness. It shares the file model and normalization with the allocator. A matching digest binds data to this computation and does not identify its author. The independent test oracle tries literal single-item removals on every pair.

[Research and classroom demand](RESEARCH.md) · [Stage evidence](STAGES.md) · [MIT license](LICENSE)
