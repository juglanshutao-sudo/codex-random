# Pairseat · 展件偏好标尺

Choose the opening work for an exhibition by answering the same question about two candidates at a time. Pairseat keeps your reasons and corrections, fits a preference scale from your choices and proposes the next pair. Runs offline with Python 3.8+ and its standard SQLite module. Operating cost is $0.

## Try the completed session

```sh
python3 -B samples/replay.py
```

The replay walks through three guided choices among four works, a corrected vote, and the final ranking. The archived result has five active judgments. *Nighthawks* leads this particular ordering, with a score of 0.678 and a wide approximate interval of −0.996 to 2.353. Its position reflects the demonstration author's answer to the opening-wall question. Each vote, note, correction, candidate and fitted quantity is in [the completed audit](samples/completed-audit.json).

## Run your own session

From this directory, run the following commands. Keep your reference images or objects beside the terminal.

```sh
python3 pairseat.py --db my-wall.db init samples/catalog.csv --question "Which work would you open a wall on proximity and isolation with?"
python3 pairseat.py --db my-wall.db choose
python3 pairseat.py --db my-wall.db suggest
python3 pairseat.py --db my-wall.db vote park house --note "The crowded bank introduces the theme immediately."
python3 pairseat.py --db my-wall.db rank
python3 pairseat.py --db my-wall.db contrast diner park
python3 pairseat.py --db my-wall.db undo --note "Reconsider after checking the object file."
python3 pairseat.py --db my-wall.db export --out my-wall-audit.json
```

Repeat `choose` whenever you want another comparison. Press 1 or 2 to record the choice, or q to leave. You can attach a reason with `choose --note "…"`. Every command reopens the same database. `undo 7` revokes a specific active vote by its journal number. `export` also supports stdout. Both session initialization and named exports require a fresh path.

Supply a UTF-8 CSV with headers `id,label` or `id,label,detail`. Provide 2–100 distinct IDs with letters or digits first, followed by letters, digits, underscores, periods or hyphens. Enclose commas in quotes. The optional detail can hold an artist, short description or reference location. Set one criterion and use one observer per session.

## Read the results

- **Group** identifies works linked by a chain of active judgments. Ranks restart within each group because the evidence cannot order separate groups. A candidate with zero votes stays at the prior mean with prior SD 1.
- **Score** measures relative preference on a log-odds scale. A difference of 1 means fitted odds of about 2.72 to 1. Equal fitted scores share a rank. Approximate intervals describe marginal score uncertainty under the model. Pairwise differences use the covariance between scores.
- **Split judgments** show direct counts in both directions. A **majority cycle** traces a closed path of pairwise majorities, including cycles longer than three. `export` contains the count for every observed pair and the full event trail. A cycle can coexist with a fitted total order.
- **Next pair** prioritizes connecting evidence groups and then reducing uncertainty in the score vector. The `suggest` command prints the selection reason and the score-difference SD. The `choose` prompt keeps the estimated winner hidden when you judge a pair.

## Inspect a decision between two works

Run `contrast A B` for any two candidate IDs. It prints their active win counts, the fitted score difference, its approximate 95% interval and the approximate posterior probability that A is stronger than B on your criterion. This last quantity estimates uncertainty about the ordering. Win probability in a single future judgment answers a different question.

In the archived example *Nighthawks* leads *A Sunday on La Grande Jatte—1884* by 0.420 log-strength units. The interval runs from −1.661 to +2.500 and the approximate ordering probability is 65.4%. The record preserves the original rationale for vote #1. *Nighthawks* and *Untitled #92* have no direct vote. Their report shows one shortest chain through *La Grande Jatte*, with active votes #1 and #6. When the works belong to separate groups, the report asks for a linking judgment and leaves the difference unestimated.

Use `contrast A B --json` for the complete active journal entries on the displayed path. The terminal shows at most three entries per link. A path establishes how the candidates are connected. The model uses the judgments in their entire connected group, including any opposing votes. [Example reports](evidence/v3-workflow.txt)

[Method, workflow and sources](METHOD.md) · [Stage evidence](STAGES.md)

## Verify locally

```sh
python3 -B evidence/probe.py
python3 -B evidence/contrast_check.py
python3 -B -m unittest discover -s tests -v
python3 -B samples/replay.py
```
