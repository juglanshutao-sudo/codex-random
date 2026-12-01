# Swing Chamber

Vale holds one of nine votes. In the River council, changing the passing quota from five to six drops Vale’s share of voting power from one third to zero. Harbor and Hill each hold four votes. At quota five, either can combine with Vale to pass a motion. At six, only a coalition containing both Harbor and Hill can win.

This command-line lab lets civics students change the rules of a fictional assembly, find a decisive coalition, and explain the difference between voting weight and power. The project lead is P14, batch 20261201-d87c50, registration 462. It measures formal power in a single binary vote. Member preferences, attendance, party discipline and bargaining require further assumptions.

## Try the council

Run these commands in this directory with Python 3.10 or newer. The recorded runs used CPython 3.12.14 on Linux x86-64 with the standard library.

```sh
python3 swing.py report examples/river-council.json
python3 swing.py report --quota 5 examples/river-council.json
python3 swing.py sweep --first 5 --last 9 examples/river-council.json
python3 swing.py report --json examples/veto-council.json
python3 swing.py report examples/parity-council.json
```

The report displays each member's fraction of the seats, raw swings, normalized Banzhaf index, pivotal orderings, Shapley–Shubik index and veto or dummy status. The witness shows a losing coalition and its weight before adding a named member, followed by the winning coalition and its weight. CSV sweeps give one row per member at each integer quota. JSON also includes absolute Banzhaf and a histogram of swings indexed by the number of members present before the pivotal voter.

For your own assembly, copy the example, change the names and weights, and set an integer quota between 1 and the total weight, inclusive. A member carries their entire nonnegative integer weight together. Names must be unique and printable. A weight of zero is allowed. Use `-` in place of a filename to read JSON on standard input. For example, this is a valid input:

```json
{"name":"Three districts","quota":3,"members":[{"name":"East","weight":2},{"name":"West","weight":1},{"name":"South","weight":1}]}
```

## Read the two indices

For seat weights [2,1,1] and quota 3, East changes the result when the other yes-voters are West alone, South alone, or West and South together. East has three swings. West and South each have one. East's normalized Banzhaf share is 3/5. The absolute Banzhaf probability, 3/4, divides East's count by all four subsets of the other districts, including the empty set.

Imagine asking members in a uniformly random order to join a yes coalition. The first member whose arrival takes the running total up to the quota is pivotal. East is pivotal in four of the six possible orders, for a Shapley–Shubik index of 2/3. A veto member belongs to every winning coalition. A dummy changes zero outcomes. The equal-seat example gives all three districts 1/3 on both normalized indices. One can repeat the River council at unanimity (quota 9) to see equal power with unequal weights.

## How the count works

For each member i, begin with one empty predecessor coalition, then process every other member once. The table key (k,s) holds the number of coalitions with k members and s votes, and one representative member mask. Keeping the current totals and adding a copy shifted by (1,weight) counts every coalition once, including coalitions with zero-weight members. For quotas above the midpoint, count the complementary sets of other members at threshold q′ = total−q+1. A swing with k members in that representation corresponds to an original predecessor with n−1−k members, so reverse its size and complement its representative mask. Report each witness using the original vote totals. In both directions, discard totals at or above the counting threshold because every later weight is nonnegative.

A predecessor coalition swings when q−wᵢ ≤ s < q. For each of its k members there are k! arrangements before i and (n−k−1)! arrangements after i. Multiplying the count at (k,s) by both factorials yields pivotal orders. The number of orders is n!. All reported fractions use integer arithmetic.

Let t = min(q, total−q+1). For n members, each exclusion table has at most n·t pairs. Worst-case construction across all exclusions takes O(n³t) dictionary updates and O(nt) working pairs, excluding output and integer bit costs. Large weights with sparse reachable sums can be inexpensive. A sweep builds each positive member's table once, up to the largest effective threshold in the requested window. Each table entry adds to every threshold in [s+1,s+wᵢ] using two endpoint updates and prefix sums. The order factor is identical for complementary sizes. For m requested quotas, range accounting and output add O(nm) storage and work beyond traversing the tables and integer bit costs. The implementation accepts up to 64 players, 100,000 reachable pairs per table and 1,000 quota values per sweep command. Dense combinations can reach the pair limit earlier. Low quotas can allow both a coalition and its complement to pass. In that case the report describes separate yes-vote tests.

## Reproduce the study

```sh
python3 -B -m unittest -v
python3 -B experiment.py census > census.csv
python3 -B experiment.py scaling > scaling.json
```

The [prespecified protocol](PROTOCOL.md) defines the hypothesis, finite grid, counterexamples, baseline and timing cases. Each of the 700 five-member quota/weight combinations agreed with direct enumeration of coalitions and all 120 roll calls. In 116 combinations at least one positive-weight district had zero swings. The grid counts every ascending five-weight multiset in {1,2,3,4} once per feasible quota. It assigns no population frequency to real councils. The example at equal weights and the unanimity case show why the result is conditional.

| Recorded run | What to inspect |
|---|---|
| [Console report](evidence/demo.txt) and [exact JSON](evidence/demo.json) | A witness with both vote totals for each veto member and zero power for Vale |
| [Quota sweep](evidence/quota-sweep.csv) | Vale's reversals with the same seat weights |
| [All 700 games](evidence/census.csv) | Actual weights, quota, dummy positions and comparison result |
| [V1 scaling](evidence/scaling-v1.json) | Three timings per case, 8-member direct enumeration comparison and full 12-member sweep |
| [V3 scaling](evidence/scaling-v3.json) and [936 raw rows](evidence/scaling-sweep.csv) | Reuse of tables across a full sweep. Recreate the CSV with `python3 swing.py sweep examples/sweep-benchmark.json` |
| [Near-unanimity witnesses](evidence/binary-near-unanimity.txt), [high quotas](evidence/binary-high.csv) and [dual low quotas](evidence/binary-low.csv) | 18 independently weighted binary seats, with complementary quotas 1..4 and 262140..262143 |
| [Initial checks](evidence/v1-tests.txt) and [current tests](evidence/v3-tests.txt) | Exhaustive triples, seeded 4–7 member games, named witnesses, symmetry cases and invalid inputs |

The original prespecified rotating-weight, strict-majority DP runs took medians of approximately 0.19, 3.1, 21 and 66 ms on 8, 16, 24 and 32 members. The revised algorithm built 12 exclusion tables for the full 12-member sweep. V1 built 936. The 936 CSV rows matched byte for byte. The original three-run median was 65.86 ms and the revised three-run median was 2.97 ms, a factor of 22.1 on this input. Timing depends on both the distribution of weights and the machine. The tests verify arithmetic and witnessed outcomes. They do not evaluate classroom learning.

To reproduce the reviewed near-unanimity boundary, run `python3 swing.py report --quota 262140 examples/binary-council.json` and compare it to quota 4. The same raw power counts correspond to different losing and winning coalitions. At unanimity, all 18 positive members have one swing and exactly 17! pivotal orders apiece. At quota 1, all members have one swing again, this time from the empty coalition. The regression tests compute every histogram entry directly from the binary representation of a subtotal.

See [comparables and source terms](REFERENCES.md) and the [iteration ledger](ROUNDS.md). `chamber.py` implements the count, `swing.py` supplies the CLI, and `experiment.py` reproduces measurements.
