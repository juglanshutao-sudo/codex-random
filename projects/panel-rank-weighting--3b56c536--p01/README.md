# Panel Rank Weighting

**Does a panel of thirteen assessors carry thirteen independent pieces of evidence?** This offline research CLI compares equal weight per ballot with equal total weight per group. It reports the best possible Kemeny loss conditional on each first choice and can recover multiple winning names. A researcher with a profile and group labels can inspect exactly which consensus changes when the unit of evidence changes.

## Run a comparison

Use CPython 3.12.14 (the tested runtime) and its standard library. Run from this directory.

```sh
python3 -B panel.py analyze examples/profile.json
python3 -B panel.py simulate --seed 17028 --regime shared --sizes 13 1 1 1 | python3 -B panel.py analyze -
python3 -B experiment.py /tmp/panel-held-out
python3 -B verify.py
```

The first command analyzes the saved profile. Its planted top candidate is A. The thirteen-member group helps E win under ballot weighting. Under group weighting A wins, incurring exactly 11 weighted pair reversals. The second command reproduces a case in the same regime where group weighting changes a correct unique win for A into a tie with E. The `--help` for `simulate` lists the number of candidates, prototype and jitter proposal counts and group sizes.

Supply a UTF-8 JSON object with these fields. For example, an analyst can rank named research proposals with this two-panel profile.

```json
{"candidates":["Soil","Canopy"],"ballots":[
  {"group":"North","order":["Soil","Canopy"]},
  {"group":"North","order":["Soil","Canopy"]},
  {"group":"West","order":["Canopy","Soil"]}]}
```

Each ballot lists all 2–14 distinct names once from first to last. Group IDs and names are nonempty strings. An optional full permutation `truth` adds evaluation metrics. Invalid profiles print a diagnostic to stderr and exit with code 2. Scores are exact fractions encoded as strings. Lower is better. Scores for different methods use different total weights. Compare the candidates within a method. `witness` is the lexicographically earliest optimal order by Unicode code point. `winners` lists every name that heads any optimum.

## Held-out results

Four groups rank five candidates. Each cell contains the same 120 seeds. Both methods score exactly the same ballots. The two columns under “Credit” give mean planted-top credit, with 1/k credit for a planted winner among k winners. Distance counts pair reversals between the displayed witness and truth (0–10). Tie counts refer to multiple first choices.

| Group sizes | Prototypes | Credit, ballot / group | Paired gain ± SE | Ties, ballot / group | Mean distance, ballot / group |
|---|---|---:|---:|---:|---:|
| 4,4,4,4 | independent per voter | .896 / .896 | 0 ± 0 | 11 / 11 | .433 / .433 |
| 4,4,4,4 | shared within group | .606 / .606 | 0 ± 0 | 24 / 24 | 1.392 / 1.392 |
| 13,1,1,1 | independent per voter | .833 / .621 | −.213 ± .050 | 14 / 1 | .583 / 1.500 |
| 13,1,1,1 | shared within group | .446 / .629 | +.183 ± .055 | 1 / 18 | 2.350 / 1.542 |

**Supported within the stated simulation.** In the imbalanced, shared-prototype cell, group weighting gained top credit on 41 profiles, lost credit on 19, and tied on 60. When the large group contained independent assessments, its loss of influence cost .213 credit on average. At equal sizes the objectives differ by a constant scale. Their winners necessarily agree. The standard errors measure variation over simulated seeds. These results do not establish which group affiliation or weight is appropriate for a particular real panel. A latent consensus, identical assessor reliability and the chosen swap process are modeling assumptions.

The [fixed protocol](docs/protocol.md) specifies endpoint, noise model, seed interval and rejection criterion. [Raw trials](evidence/trials.csv) include planted truth, all winners, witness, distances, fractional credits and paired delta for every seed. The [summary](evidence/summary.json) contains cell means and counts. [Four replayable cases](evidence/counterexamples.json) retain both gains and losses under unequal sizes, selected by earliest seed of each sign.

## Reading tied outcomes

The literature reviewer exhaustively scored 120 orders for all 480 released profiles. In the unequal-size, shared-prototype condition, 63 of 120 group-weighted panels admit equally optimal orders at different distances from the planted order. The published witness is one reproducible member. Across those 120 profiles, the mean of the least and greatest distances ranges from 1.1583 to 1.8583 for equal group weights and from 2.3417 to 2.3583 for equal ballot weights. This secondary comparison survives every optimal tie resolution on these instances. It need not persist on other populations. [Independent enumeration](reviews/research_literature/independent.txt)

The CLI reports the number of optimal orders, counts by first candidate and, when supplied with truth, the full attainable distance range. At each optimal first choice it adds the number of optimal suffixes. Adding that head's inversions to the attainable suffix minimum and maximum gives the distance bounds. Every optimal order is counted once. Four candidates with one forward and one reverse ballot give 24 optimal orders, six per first candidate, spanning all six pair inversions.

## Exact solver and validation

For each ordered pair (a,b), C[a,b] counts the weighted number of ballots ranking b before a. For group weighting a ballot from group g has weight 1/|g|. Scaling by the least common multiple of group sizes makes every DP cost an integer. For subset S and proposed first candidate a, define H(S,a) = F(S minus a) + sum of C[a,b] over other b in S. The optimal suffix value F(S) is the minimum of H(S,a) over all heads, with F(empty) = 0. Every permutation starts with a head and pays all its head disagreements once. Induction over subset size establishes optimality. All minimizers at the full set are possible winning names. Backtracking the first minimizing head at each subset gives the displayed witness. Witness distance may vary across equally good orders.

Time is O(v n² + n² 2ⁿ) for v ballots and n candidates. The two DP tables occupy O(2ⁿ) memory in addition to the pair matrix, input and temporary steps. On the tested machine, three runs analyzing 16 ballots at 14 candidates took 0.304–0.310 seconds for both rules. Repeat with `python3 -B benchmark.py`. [Per-run timings](evidence/benchmark.csv)

The independent verifier encodes each ballot and trial permutation as a pair-direction bit vector, XORs them, counts differing bits and weights using fractions. It enumerates all permutations for each of 18 generated profiles at sizes 2 through 7, checking all head losses and the exact witness. It also checks tripling the ballots of each of three groups on every profile, a published tie, malformed inputs, sample CLI output and exact regeneration of the held-out data. [Source](verify.py)

## Comparisons and provenance

- Preferential Voting Tools defines Kemeny winners through the heads of optimal rankings and displays all optimal orders in a small example. Its published two-winner, loss-7 profile is a validation fixture here. This tool reports all winners, all forced-head losses and one witness, together with the paired group intervention. [Kemeny–Young methods and example](https://pref-voting.readthedocs.io/en/stable/other_methods.html)
- Corankco exposes both weights and repetition counts for rankings, and supports more general ranking structures. Here the group ID determines an exact reciprocal-size weight. Duplicating all ballots in one group preserves its complete weighted objective. Inputs in this experiment are strict and complete. [Dataset and consensus APIs](https://corankco.readthedocs.io/en/latest/corankco.html)
- ConsRank offers branch-and-bound and heuristic searches for median rankings and can allow ties within a ranking. Here exact subset optimization targets small strict orders and quantifies the effect of dependence on top-choice recovery. The demonstrated runtime envelope extends to fourteen candidates. [ConsRank reference manual](https://cran.r-project.org/web/packages/ConsRank/refman/ConsRank.html)

The source and simulated data are original. The MIT license covers the project. External packages are cited as methodological references. No package code, datasets, or assets are bundled from them. The published six-vote check credits Preferential Voting Tools in the verifier. See [iteration history](docs/iterations.md) and [project metadata](project.json) for ownership and review state.
