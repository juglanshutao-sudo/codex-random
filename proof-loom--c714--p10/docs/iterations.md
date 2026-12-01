# Iteration record

## V0 · Can one search provide opposite kinds of evidence?

Built a precedence parser, deterministic backward rules and an atomic open-leaf witness. Ran the following on 2026-12-01.

```python
from prover import solve
for q in ['p | !p', '(p -> q) -> q', '(p | q) -> (q | p)']:
    print(q, solve(q))
```

Excluded middle closed by `orR → notR → id(p)`. The second query returned `{"p": false, "q": false}`. Disjunction commutation produced a binary `orL` node with separate `id(p)` and `id(q)` leaves. At this stage there was no independent check of any result.

## V1 · Portable certificates and independent replay

Added a separate checker with its own signed-sequent rule table, direct Boolean witness evaluation and an option binding a certificate to an expected goal. Added an offline command line, fixtures and a four-assignment oracle that independently computes formula truth via bit masks.

```sh
python -B loom.py solve '((p -> q) & p) -> q' --tree -o examples/detachment.json
python -B loom.py solve '((p -> q) & q) -> p' -o examples/converse.json
python -B loom.py check examples/detachment.json --tree
python -B loom.py check examples/converse.json
python -B -m unittest -v
```

The saved [actual reopen output](../examples/session.txt) records five verified proof nodes and a false/true assignment for the converse. The three unittest groups passed. The oracle covered 198 formulas with up to two connectives over two atoms, including all eight logical rule orientations implicitly in the search code; separate mutation checks covered wrong rule, premise count, principal formula, wrong goal, and malformed assignments. Exhaustive coverage here is bounded by formula size. Countermodels currently give variable values alone; a learner still has to evaluate intermediate expressions by hand.
