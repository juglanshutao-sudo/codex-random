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

The saved [actual reopen output](../examples/session.txt) records five verified proof nodes and a false/true assignment for the converse. The three unittest groups passed. The oracle covered 198 formulas with up to two connectives over two atoms, over the declared grammar; separate mutation checks covered wrong rule, premise count, principal formula, wrong goal, and malformed assignments. Exhaustive coverage here is bounded by formula size. Countermodels currently give variable values alone; a learner still has to evaluate intermediate expressions by hand.

## V3 · Explain a proof branch and diagnose a false argument

V1 was frozen at commit `8d8c019` for independent review. V3 adds the `explain` command. Given a proof address it reconstructs the focused sequent and its immediate premises, then gives the interpretation of that rule. Given a countermodel it evaluates each occurrence from the leaves through the selected expression. An address such as `1.1` selects the first child under the root. A malformed sibling blocks explanation of the rest of a proof. JSON export now uses same-directory temporary-file replacement.

```sh
python -B -m unittest -v
python -B loom.py explain examples/detachment.json --at 1.1.1
python -B loom.py explain examples/converse.json
```

Six test groups passed, including 1,000 seeded three-atom formulas checked against independent eight-world bit masks. Additional fixtures exercised all nine rules including identity. The [captured lessons](../examples/lessons.txt) show two explicit implication-left premises and the false top-level value of the converse. An end-to-end run in a fresh temporary directory solved to disk, reopened with an explicitly bound goal, explained a selected step, removed one premise from the saved JSON and reopened it again. The recorded statuses and first messages were:

```text
0 Verified proof · 5 nodes
0 Verified proof · 5 nodes
0 Verified proof · 5 nodes
2 error: 1.1.1: impL requires 2 premises
```

Resource limits apply to both versions. The static proof explanations are in English. Countermodel assignments provide one witness per refuted goal, and the bounded oracle checks do not constitute a metatheoretic proof of the implementation.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `06f8895454092867bd5727865f6c036fc39e8b77`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
